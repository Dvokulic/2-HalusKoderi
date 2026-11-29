"""The real diagnostic engine. Same API as engine/mock.py (PLAN.md section 5.2), so the
app only has to change one import line (`from engine import core as engine`) to switch over.

PLAN.md principle 2: the algorithm computes (engine/bayes.py), the LLM only talks
(free text -> evidence ids, phrasing). Red flags (engine/model_data.py's red_flags) are
always checked before any diagnosis guess.
"""

from __future__ import annotations

import copy
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from engine import bayes
from engine import hpo
from engine.free_text_keywords import load_keywords
from engine.llm import LLM
from engine.model_data import load_model

LANGS = ("sk", "en")
MAX_QUESTIONS = 20
CONFIDENCE_STOP = 0.8
MIN_ANSWERS_BEFORE_STOP = 5   # Patrik, eval/NOISY_RARE.md: one wrong early answer must not end the interview
SAFETY_SWEEP_MIN_P = 0.6      # red-flag evidences this plausible for a top-3 disease are asked before stopping (60 pts: 27 % -> 92 % of true red flags fired, top-1 unchanged, +4 questions)
DEFAULT_CHECKBACK_DAYS = 3
NO_MATCH_THRESHOLD = 0.3  # best disease's match (symptom fit alone) below this -> "nothing fits well" (principle 5)
RARE_WATCH_MATCH_THRESHOLD = 0.2  # match bar to enter rare_watch - keep in sync with engine/hpo.py's MATCH_THRESHOLD
MILD_SEVERITY_THRESHOLD = 2  # disease["severity"] (1=mild...5=most severe, DDXPlus-sourced) at or below this is "mild"

_llm = None


def _get_llm() -> LLM:
    global _llm
    if _llm is None:
        _llm = LLM()
    return _llm


def _t(item: dict, field: str, lang: str) -> str:
    return item.get(f"{field}_{lang}") or item.get(f"{field}_en", "")


def new_session(profile: dict, lang: str = "sk") -> dict:
    return {"profile": dict(profile or {}), "lang": lang if lang in LANGS else "sk",
            "answers": {}, "free_text": [], "updates": []}


def _triggered_red_flags(answers: dict, red_flags: list) -> list:
    triggered = []
    for rule in red_flags:
        ok = True
        for cond in rule["if_all"]:
            if "=" in cond:
                eid, value = cond.split("=", 1)
                current = answers.get(eid)
                if isinstance(current, list):
                    ok = ok and value in current  # multi evidence: value among the selected options
                else:
                    ok = ok and str(current) == value
            else:
                ok = ok and answers.get(cond) is True
            if not ok:
                break
        if ok:
            triggered.append(rule)
    return triggered


_TRIAGE_SEVERITY = {"112": 0, "emergency": 1, "doctor": 2, "home": 3}
_NOT_YET_TRIGGERED = max(_TRIAGE_SEVERITY.values()) + 1  # no filtering: every real rule qualifies


def _red_flag_followups(answers: dict, red_flags: list, min_severity_rank: int = _NOT_YET_TRIGGERED) -> set:
    """Still-unanswered evidence ids that would complete a red flag rule that's *genuinely* close
    to firing: 2+ conditions, at least one already true, and none contradicted. These jump the
    queue ahead of the normal info-gain ranking and the confidence stop rule (principle 1: red
    flags before anything else) - otherwise the interview can reach confidence >= 0.8 and stop one
    question short of ever checking a red flag that was one answer away from firing (Patrik,
    ziadosti/2335). The severity filter also stops a less urgent already-triggered rule (e.g.
    "emergency") from masking a more urgent one (e.g. "112") that's still one answer away - only
    *more* urgent pending rules get to interrupt an already-triggered one.

    A single-condition rule is deliberately excluded (requires "at least one already true" among
    *other* conditions, so with only one condition total there's nothing to require): otherwise
    every single-condition red flag evidence (stroke_face, seizure, fainted, ...) would count as
    "one answer away" from the very first question, before anything supports it - found by Patrik
    testing the real 22-red-flag data: ~14 of them forced a fixed screening checklist onto every
    patient first, cutting into the question budget before any real symptom was ever asked. A
    single-condition rule still fires immediately once its own evidence is answered True - that's
    `_triggered_red_flags`, unconditional, unaffected by this function."""
    followups = set()
    for rule in red_flags:
        conditions = rule["if_all"]
        if len(conditions) < 2 or _TRIAGE_SEVERITY.get(rule["then"], 9) >= min_severity_rank:
            continue
        unmet = []
        met_count = 0
        contradicted = False
        for cond in conditions:
            eid, _, value = cond.partition("=")
            if eid not in answers:
                unmet.append(eid)
                continue
            current = answers[eid]
            met = (value in current) if isinstance(current, list) else (
                str(current) == value if value else current is True)
            if met:
                met_count += 1
            else:
                contradicted = True
                break
        if not contradicted and unmet and met_count >= 1:
            followups.update(unmet)
    return followups


def _worst_triage(triggered: list) -> str | None:
    if not triggered:
        return None
    return min((r["then"] for r in triggered), key=lambda t: _TRIAGE_SEVERITY.get(t, 9))


def _is_non_serious(disease: dict) -> bool:
    """triage_default is the team's own conservative mapping ("when unsure, pick the more urgent
    option" - data/SOURCES.md); severity is DDXPlus's own published scale. Both are sourced, not guessed."""
    return disease.get("triage_default") == "home" and disease.get("severity", 5) <= MILD_SEVERITY_THRESHOLD


# Sibling order the info-gain ranking alone gets wrong (Patrik, ziadosti/0452): "does the pain radiate
# elsewhere?" (E_57) before "where is the pain?" (E_55) reads as nonsense to a patient. Any answer to the
# prerequisite - including "don't know" (None) - unlocks it, so this can never block the interview.
_ASK_AFTER = {"E_57": "E_55"}


def _askable(model, answers: dict) -> list:
    """Unanswered evidences whose DDXPlus parent (if any) is already answered "yes" -
    a child is only worth asking once its parent establishes it's relevant. An evidence answered
    "don't know" (None) is in `answers`, so it is never asked again."""
    return [
        e for e in model.evidences
        if e["id"] not in answers and (not e.get("parent") or answers.get(e["parent"]) is True)
        and (_ASK_AFTER.get(e["id"]) not in model.evidences_by_id or _ASK_AFTER[e["id"]] in answers)
    ]


def _is_informative(evidence: dict, value) -> bool:
    """True when an answer positively says the symptom is there: True, a categorical value other than
    DDXPlus's default ("0" / "NA" / "N"), or a multi selection with at least one non-default option."""
    if value is None or value is False:
        return False
    if value is True:
        return True
    default = evidence.get("default_value")
    if isinstance(value, list):
        return any(v != default for v in value)
    return value != default


def _imply_parents(answers: dict, model) -> dict:
    """A child answer that says the symptom is there implies its parent is "yes" - e.g. a pain location
    (E_55) means "you have pain" (E_53) is already answered, so it is never asked (Patrik, ziadosti/0452:
    "bolí ma penis" was followed by "do you have pain anywhere?"). Fills a missing or "don't know" parent
    only - never overrides an explicit answer."""
    changed = True
    while changed:  # a parent can itself have a parent
        changed = False
        for eid, value in list(answers.items()):
            evidence = model.evidences_by_id.get(eid)
            parent = evidence.get("parent") if evidence else None
            if parent and parent in model.evidences_by_id and answers.get(parent) is None \
                    and _is_informative(evidence, value):
                answers[parent] = True
                changed = True
    return answers


def next_question(state: dict) -> dict | None:
    model = load_model()
    answers = state["answers"]
    lang = state["lang"]

    def ask(evidence: dict) -> dict:
        return {"id": evidence["id"], "type": evidence.get("type", "binary"), "text": _t(evidence, "question", lang),
                "options": [{"value": o["value"], "label": _t(o, "label", lang)} for o in evidence.get("options", [])]}

    unanswered = _askable(model, answers)
    triggered = _triggered_red_flags(answers, model.red_flags)
    # If something already triggered, only a *more* urgent pending rule gets to interrupt it -
    # otherwise a red flag that's one answer away from firing jumps the queue ahead of the
    # confidence stop and the usual info-gain ranking (principle 1: red flags before anything
    # else; ziadosti/2335 - this also stops a less urgent triggered rule from masking a pending,
    # more urgent one, e.g. "emergency" firing before "112" gets its last evidence asked).
    min_severity_rank = _TRIAGE_SEVERITY.get(_worst_triage(triggered), 9) if triggered else _NOT_YET_TRIGGERED
    followup_ids = _red_flag_followups(answers, model.red_flags, min_severity_rank) & {e["id"] for e in unanswered}
    if followup_ids:
        return ask(next(e for e in unanswered if e["id"] == min(followup_ids)))  # bypasses MAX_QUESTIONS too, deliberately
    if triggered:
        return None  # already triggered and nothing more urgent is pending - stop here

    if not unanswered:
        return None
    # A question that was on screen when the patient typed something that did not answer it stays the
    # next one (free_text sets "pending"), instead of vanishing and coming back later (ziadosti/0452).
    pending = next((e for e in unanswered if e["id"] == state.get("pending")), None)
    if pending is not None:
        return ask(pending)
    base_scores = bayes.log_scores(answers, model.diseases, model.evidences_by_id, model.likelihoods)
    base_post = bayes.normalize(base_scores)
    confident = max(base_post.values(), default=0.0) >= CONFIDENCE_STOP and len(answers) >= MIN_ANSWERS_BEFORE_STOP
    if confident or len(answers) >= MAX_QUESTIONS:
        # Safety sweep before ending (Patrik, eval/NOISY_RARE.md): a clean interview used to stop before asking
        # most red-flag evidences (29 % of true red flags fired). Ask the few that are plausible for the
        # current top-3 diseases first - typically 0-3 extra questions, never the old 14-item checklist.
        sweep = _safety_sweep(base_post, model, unanswered, answers)
        return ask(sweep) if sweep else None
    best = max(
        unanswered,
        key=lambda e: (bayes.expected_info_gain(base_post, base_scores, model.diseases, model.likelihoods, e),
                        e["id"]),
    )
    return ask(best)


def _safety_sweep(posterior: dict, model, unanswered: list, answers: dict):
    """The unanswered binary red-flag evidence that is most plausible for the current top-3 diseases
    (P(evidence | disease) >= SAFETY_SWEEP_MIN_P for at least one of them), or None."""
    def still_possible(rule):  # no condition of the rule is already answered against it
        for cond in rule["if_all"]:
            eid, _, val = cond.partition("=")
            if eid not in answers or answers[eid] is None:
                continue
            got = answers[eid]
            if (not val and got is not True) or (val and (val not in got if isinstance(got, list) else str(got) != val)):
                return False
        return True
    flag_ids = {cond for rule in model.red_flags if still_possible(rule) for cond in rule["if_all"] if "=" not in cond}
    top3 = sorted(posterior, key=posterior.get, reverse=True)[:3]
    best, best_p = None, 0.0
    for e in unanswered:
        if e["id"] not in flag_ids or e.get("type", "binary") != "binary":
            continue
        p = max(model.likelihoods.get(d, {}).get(e["id"], 0.0) for d in top3)
        if p >= SAFETY_SWEEP_MIN_P and (p > best_p or (p == best_p and best and e["id"] < best["id"])):
            best, best_p = e, p
    return best


def answer(state: dict, evidence_id: str, value) -> dict:
    s = copy.deepcopy(state)
    s["answers"][evidence_id] = value
    _imply_parents(s["answers"], load_model())
    return s


_FREE_TEXT_FALLBACK = {
    # Only the tiny hand-made fallback model's own ids - once the real DDXPlus model (E_* ids) is
    # live, engine/free_text_keywords.py's much larger dictionary (Patrik, ziadosti/0045) covers it.
    "fever": (True, ["fever", "horúčk", "horucka"]),
    "cough": (True, ["cough", "kaš", "kas"]),
    "chest_pain": (True, ["chest pain", "bolest na hrudi", "bolesť na hrudi", "bolí na hrudi"]),
    "shortness_of_breath": (True, ["short of breath", "dýchavic", "dychavic", "ťažko dých", "tazko dych"]),
}

_CLAUSE_BREAK = re.compile(r"[,.;!?]|\b(?:but|ale|len|iba|only)\b")
_DEFAULT_NEGATIONS = ["no ", "not ", "don't ", "do not ", "never ", "without ",
                      "nemám ", "nemam ", "nie ", "bez ", "nikdy ", "ani "]


def _is_negated(low_text: str, match_index: int, negs: list) -> bool:
    """True when a negation word appears among the 3 words before this match, within the same
    clause (stops at , . ; ! ? or "but"/"ale"/"len"/"iba"/"only") - e.g. "Nemám horúčku, len
    kašlem" -> cough yes, fever not set."""
    clause = _CLAUSE_BREAK.split(low_text[:match_index])[-1]
    before = " ".join(clause.split()[-3:]) + " "
    return any(before.startswith(n) or f" {n}" in f" {before}" for n in negs)


def _match_keywords(text: str, data: dict, evidences_by_id: dict) -> dict:
    """Ported by hand from scripts/data_free_text_keywords.py's match() (Patrik keeps that script
    and this copy in sync - engine/ doesn't import scripts/)."""
    low = text.lower()
    negs = data["_meta"]["negations"]["en"] + data["_meta"]["negations"]["sk"]
    found = {}
    for key, item in data.items():
        if key == "_meta":
            continue
        eid = item["evidence_id"]
        if eid not in evidences_by_id:
            continue
        for kw in item["keywords_en"] + item["keywords_sk"]:
            i = low.find(kw)
            if i < 0 or _is_negated(low, i, negs):
                continue
            found[eid] = item["value"]
            break
    return found


def _free_text_fallback(text: str, model) -> dict:
    """Deterministic keyword mapping used while llm.mock is True, so the app still works
    without an API key (CLAUDE.md: "without LLM_API_KEY everything must still work")."""
    low = text.lower()
    found = {}
    for eid, (value, keywords) in _FREE_TEXT_FALLBACK.items():
        if eid in model.evidences_by_id and any(k in low for k in keywords):
            found[eid] = value
    keywords_data = load_keywords()
    if keywords_data:
        found.update(_match_keywords(text, keywords_data, model.evidences_by_id))
    return found


_TRUTHY = {"true", "yes", "áno", "ano", "1"}
_FALSY = {"false", "no", "nie", "0"}


def _coerce_value(evidence: dict, value):
    """Normalizes a raw LLM value against the evidence's declared type/options.
    Returns None when the value cannot be trusted, so the caller drops it instead of
    silently storing a wrong (e.g. inverted binary) answer."""
    etype = evidence.get("type", "binary")
    if etype == "binary":
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            low = value.strip().lower()
            if low in _TRUTHY:
                return True
            if low in _FALSY:
                return False
        return None
    options = {o["value"] for o in evidence.get("options", [])}
    if etype == "categorical":
        return value if value in options else None
    # multi
    values = [value] if isinstance(value, str) else (value if isinstance(value, list) else [])
    valid = [v for v in values if v in options]
    return valid or None


_catalog_cache: dict = {}


def _evidence_catalog(model) -> str:
    """Human-readable list of every evidence for the LLM parser: id, type, parent, the English question
    and option meanings. Before this the prompt carried only ids and bare option values (E_55, V_14...), so
    the model could not know what any of them meant (ziadosti/0452: "bolí ma penis" mapped to nothing and
    the generic "do you have pain?" was asked next). Identical option lists are written once."""
    key = id(model)
    if key not in _catalog_cache:
        lines, seen = [], {}
        for e in model.evidences:
            etype = e.get("type", "binary")
            head = f"{e['id']} [{etype}{', child of ' + e['parent'] if e.get('parent') else ''}] {e.get('question_en', '')}"
            options = e.get("options", [])
            if options:
                values = tuple(o["value"] for o in options)
                if values in seen:
                    head += f" | options: same as {seen[values]}"
                elif all(v.isdigit() for v in values):
                    head += f" | options: {values[0]}..{values[-1]} (scale)"
                    seen[values] = e["id"]
                else:
                    head += " | options: " + "; ".join(f"{o['value']}={o.get('label_en', '')}" for o in options)
                    seen[values] = e["id"]
            lines.append(head)
        _catalog_cache.clear()
        _catalog_cache[key] = "\n".join(lines)
    return _catalog_cache[key]


def _free_text_llm(text: str, model, active: dict | None = None) -> dict:
    system = (
        "You map a patient's free-text message (Slovak or English) to known medical evidence ids.\n"
        "Known evidences, one per line (id [type, parent] question | option value=meaning):\n"
        f"{_evidence_catalog(model)}\n"
        "Reply with JSON {\"updates\": [{\"evidence_id\": str, \"value\": bool|str|[str]}]}. "
        "Binary evidences take true/false, categorical one option value, multi a list of option values. "
        "Only use evidence ids and option values from the list above. Set false only when the patient "
        "explicitly denies something. When you set a child evidence, also set its parent to true (e.g. any "
        "pain mentioned -> the pain evidence true, plus its location when the body part is clear). "
        "If nothing matches, return an empty list."
    )
    if active is not None:
        system += (f"\nThe patient is currently answering this question: {active['id']} "
                   f"({active.get('question_en', '')}). If the message answers it, include that evidence too.")
    try:
        reply = _get_llm().json("parser", system, text)
    except (RuntimeError, ValueError):  # ValueError: invalid JSON twice from the LLM (0330 #2)
        return {}
    updates = reply.get("updates")
    out = {}
    for item in updates if isinstance(updates, list) else []:
        if not isinstance(item, dict):
            continue
        eid = item.get("evidence_id")
        evidence = model.evidences_by_id.get(eid)
        if evidence is None:
            continue
        value = _coerce_value(evidence, item.get("value"))
        if value is not None:
            out[eid] = value
    return out


_PAIN, _PAIN_LOCATION = "E_53", "E_55"  # DDXPlus: "do you have pain?" and its child "where?"


def _add_pain_location(text: str, found: dict, answers: dict, model) -> dict:
    """When the text says it hurts, also pick up WHERE from body-part words matching E_55's own option
    labels/aliases ("bolí ma penis" -> penis), word-boundary only, so the next question is not "where is
    the pain?" when it was just said. A side-less "knee" stays unset (left or right is not guessed)."""
    location = model.evidences_by_id.get(_PAIN_LOCATION)
    if location is None or _PAIN_LOCATION in found or _PAIN_LOCATION in answers:
        return found
    if found.get(_PAIN) is not True and answers.get(_PAIN) is not True:
        return found
    values = [v for v in _resolve_question_text_fallback(text, location, strict=True)
              if v != location.get("default_value")]
    if values:
        found[_PAIN_LOCATION] = values
    return found


def free_text(state: dict, text: str, *, answer_active: bool = True) -> dict:
    """Maps free text to evidences. Past the opening description it is usually a reply to the question on
    screen (the app's free-text box), so a plain "áno" / "nie" / "neviem" / option name also answers that
    active question - before this, such a reply changed nothing and the same question came back forever
    (ziadosti/0452). `answer_active=False` for check-back text, which answers no question."""
    model = load_model()
    llm = _get_llm()
    active = None
    if answer_active and (state["answers"] or state["free_text"]):
        question = next_question(state)
        active = model.evidences_by_id.get(question["id"]) if question else None
    s = copy.deepcopy(state)
    s["free_text"].append(text)
    found = _free_text_fallback(text, model) if llm.mock else _free_text_llm(text, model, active)
    found = _add_pain_location(text, found, s["answers"], model)
    if active is not None:
        resolved, value = _resolve_active(text, active, use_llm=False)
        if resolved:
            found[active["id"]] = value
    s["pending"] = active["id"] if active is not None and active["id"] not in found else None
    s["answers"].update(found)
    _imply_parents(s["answers"], model)
    return s


def _strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


_MIN_LABEL_LENGTH = 3  # a label shorter than this (e.g. "N" for "no travel") false-matches almost
                       # any text as a substring - too short to trust for free-text resolution
_LATERALITY = re.compile(r"^(.*?)\s*\((L|R)\)$", re.IGNORECASE)
_SK_LATERALITY = re.compile(r"^(.*?)\s*\((vpravo|vlavo)\)$")

_SK_ALIASES_PATH = Path(__file__).resolve().parent.parent / "data" / "curated" / "option_aliases_sk.json"


@lru_cache(maxsize=1)
def _sk_aliases_cached(_mtime: float) -> dict:
    if not _SK_ALIASES_PATH.exists():
        return {}
    with open(_SK_ALIASES_PATH, encoding="utf-8") as f:
        return json.load(f)


def _sk_aliases(value: str) -> list:
    """Patrik's curated Slovak gender/word-order aliases (data/curated/option_aliases_sk.json,
    ziadosti/0200) for options like "shoulder(R)" - "pravé rameno" has nothing in common with the
    English label, so no generic rule can derive it; optional, [] when the file doesn't exist."""
    mtime = _SK_ALIASES_PATH.stat().st_mtime if _SK_ALIASES_PATH.exists() else 0.0
    return _sk_aliases_cached(mtime).get(value, [])


def _label_variants(label: str) -> list:
    """Extra normalized forms worth searching for, beyond the literal label - a patient types
    natural word order ("left shoulder"), not clinical notation ("shoulder(L)")."""
    variants = [label]
    m = _LATERALITY.match(label)
    if m:
        base, side = m.group(1).strip(), m.group(2).upper()
        word = "left" if side == "L" else "right"
        variants.append(f"{word} {base}")
        variants.append(f"{base} {word}")
    return variants


# --- short replies: "áno", "jasné", "trochu", "nie", "vôbec", "neviem", "yes a bit", "not really" ---
_REPLY_UNKNOWN = re.compile(
    r"\b(?:dont know|do not know|not sure|no idea|unsure|idk|maybe|perhaps|possibly|hard to say|cant say|"
    r"cannot say|not certain|dont remember|neviem|nevim|netusim|nie som si ist\w*|nie som ist\w*|"
    r"tazko (?:sa )?povedat|mozno|neist\w*|nepamatam|neviem povedat)\b")
_REPLY_YES = {"ano", "jj", "hej", "jasne", "jasnacka", "mam", "mal", "mala", "trochu", "troska", "trosku",
              "mierne", "obcas", "niekedy", "urcite", "samozrejme", "presne", "isto", "iste", "velmi", "dost",
              "silno", "casto", "vzdy", "stale", "yes", "yeah", "yea", "yep", "yup", "ya", "sure", "sometimes",
              "slightly", "somewhat", "definitely", "absolutely", "ok", "okay", "correct", "true", "indeed",
              "little", "bit", "mild", "mildly", "often", "very", "much", "lot", "always", "do", "does", "did",
              "have", "has", "had", "am", "is", "was"}
_REPLY_NO = {"nie", "vobec", "nemam", "nemal", "nemala", "nikdy", "nic", "ziadne", "ziadny", "ziadna",
             "ziadnu", "nijak", "neni", "nebolo", "nebol", "nebola", "no", "nope", "nah", "never", "not",
             "none", "nothing", "dont", "doesnt", "didnt", "havent", "hasnt", "isnt", "wasnt"}
_REPLY_FILLER = {"a", "i", "ja", "je", "to", "it", "its", "really", "so", "well", "hm", "hmm", "uh", "um", "eh",
                 "myslim", "think", "guess", "asi", "skor", "rather", "uz", "este", "of", "course", "kind",
                 "sort", "at", "all", "just", "tak", "that", "this", "mi", "ma", "sa", "si", "som", "teda",
                 "proste", "pravdepodobne", "probably", "actually", "vlastne", "celkom", "quite", "fairly",
                 "pretty", "ani", "aj"}
_REPLY_CLAUSES = re.compile(r"[,.;!?]|\b(?:but|ale|len|iba)\b|\s-\s")
_MAX_REPLY_WORDS = 6


def _parse_reply(text: str) -> str | None:
    """"yes" / "no" / "unknown" for a short SK/EN reply, None when the text is not one (e.g. a symptom
    description) - only the first clause that isn't pure filler counts ("nie, ale bolí ma hlava" -> no)."""
    low = _strip_accents(text.lower()).replace("'", "").replace("’", "")
    for clause in _REPLY_CLAUSES.split(low):
        tokens = re.findall(r"[a-z0-9]+", clause)
        if not tokens:
            continue
        if _REPLY_UNKNOWN.search(clause):
            return "unknown"
        if len(tokens) > _MAX_REPLY_WORDS or any(t not in _REPLY_YES | _REPLY_NO | _REPLY_FILLER for t in tokens):
            return None
        yes, no = set(tokens) & _REPLY_YES, set(tokens) & _REPLY_NO
        if no - {"no"}:
            return "no"
        if no:
            return "yes" if yes else "no"  # Slovak "no jasné" / "no áno" means yes
        if yes:
            return "yes"
    return None


_SCALE_WORDS = {"nula": 0, "zero": 0, "jeden": 1, "jedna": 1, "jednotka": 1, "one": 1, "dva": 2, "dve": 2,
                "two": 2, "tri": 3, "three": 3, "styri": 4, "four": 4, "pat": 5, "five": 5, "sest": 6, "six": 6,
                "sedem": 7, "seven": 7, "osem": 8, "eight": 8, "devat": 9, "nine": 9, "desat": 10, "ten": 10}


def _parse_scale(text: str, question: dict) -> list:
    """A 0-10 scale answer ("7", "asi 7/10", "sedem", "7 out of 10") -> ["7"]; [] if none or several."""
    low = _strip_accents(text.lower())
    low = re.sub(r"\s*(?:/|\bz\b|\bzo\b|\bout of\b|\bof\b)\s*10\b", " ", low)
    found = {int(n) for n in re.findall(r"(?<![\d.,])(\d{1,2})(?![\d.,]\d)", low)}
    found |= {_SCALE_WORDS[t] for t in re.findall(r"[a-z]+", low) if t in _SCALE_WORDS}
    valid = {o["value"] for o in question.get("options", [])}
    values = {str(n) for n in found} & valid
    return list(values) if len(values) == 1 and len(found) == 1 else []


# --- option labels: stem/word-order tolerant matching ("pravom kolene" -> knee(R)) ---
_SIDE_WORDS = {
    "r": {"right", "r", "prava", "pravy", "prave", "pravom", "pravej", "pravu", "pravou", "pravych", "pravym",
          "praveho", "pravemu", "vpravo", "napravo"},
    "l": {"left", "l", "lava", "lavy", "lave", "lavom", "lavej", "lavu", "lavou", "lavych", "lavym",
          "laveho", "lavemu", "vlavo", "nalavo"},
}
_LABEL_STOPWORDS = {"the", "of", "a", "an", "ako"}


def _tokens(text: str) -> list:
    return [(m.group(0), m.start()) for m in re.finditer(r"[a-z0-9]+", text)]


def _canon(tokens) -> frozenset:
    """Token set used to compare how specific two matched labels are; side words collapse to <r>/<l>."""
    out = set()
    for t in tokens:
        if t in _LABEL_STOPWORDS:
            continue
        side = next((s for s, words in _SIDE_WORDS.items() if t in words), None)
        out.add(f"<{side}>" if side else t)
    return frozenset(out)


def _option_alternatives(option: dict) -> list:
    """[(required label tokens, side or None)] - the label without its side marker, plus a synonym in
    parentheses ("ritný otvor (konečník)") or after a dash ("sedacia oblasť – zadok") as its own
    alternative. A numeric parenthesis ("prst na nohe (1.)") stays required, never dropped."""
    alternatives = []
    for field in ("label_en", "label_sk"):
        label = _strip_accents((option.get(field) or "").lower()).strip()
        if not label:
            continue
        side = None
        for pattern in (_LATERALITY, _SK_LATERALITY):
            m = pattern.match(label)
            if m:
                label, marker = m.group(1).strip(), m.group(2).lower()
                side = "r" if marker in ("r", "vpravo") else "l"
                break
        parens = re.findall(r"\(([^)]*)\)", label)
        main = re.sub(r"\([^)]*\)", " ", label)
        pieces = [f"{main} {' '.join(parens)}"]
        main_words = [t for t, _ in _tokens(main) if t not in _LABEL_STOPWORDS]
        for paren in parens:
            if not re.fullmatch(r"[\s\d.]*", paren):
                pieces.append(paren)
                if len(main_words) >= 2:
                    pieces.append(main)
        segments = re.split(r"\s[–-]\s", main)
        if len(segments) > 1:
            pieces.extend(segments)
        for piece in pieces:
            required = tuple(t for t, _ in _tokens(piece) if t not in _LABEL_STOPWORDS)
            if sum(len(t) for t in required) >= _MIN_LABEL_LENGTH and (required, side) not in alternatives:
                alternatives.append((required, side))
    return alternatives


def _find_token(label_token: str, text_tokens: list) -> int:
    """Index of the first text token matching this label token: exact for short tokens, otherwise the same
    stem with a Slovak/English ending ("koleno" ~ "kolene", "čeľusť" ~ "čeľuste"), -1 if none."""
    if len(label_token) < 5:
        return next((i for i, (t, _) in enumerate(text_tokens) if t == label_token), -1)
    prefix = label_token[:4] if len(label_token) == 5 else label_token[:-2]
    for i, (t, _) in enumerate(text_tokens):
        if t == label_token or (t.startswith(prefix) and len(prefix) < len(t) <= len(label_token) + 4):
            return i
    return -1


def _token_hit(alternative, text_tokens: list, low: str):
    """Matched canonical token set for one label alternative, or None (missing word, wrong/missing side,
    or negated)."""
    required, side = alternative
    positions = [_find_token(t, text_tokens) for t in required]
    if not positions or min(positions) < 0:
        return None
    if side is not None:
        lo, hi = min(positions), max(positions)
        nearby = {t for t, _ in text_tokens[max(0, lo - 2):hi + 3]}
        if not nearby & _SIDE_WORDS[side] or nearby & _SIDE_WORDS["l" if side == "r" else "r"]:
            return None
    if _is_negated(low, text_tokens[min(positions)][1], _DEFAULT_NEGATIONS):
        return None
    return _canon(required) | ({f"<{side}>"} if side else frozenset())


def _resolve_question_text_fallback(text: str, question: dict, strict: bool = False) -> list:
    """Deterministic (works without an LLM): which of THIS question's own options are mentioned
    in the text, matched by label (accent/case-insensitive substring, plus left/right word-order
    variants and Patrik's Slovak aliases, plus stem/word-order tolerant token matching for Slovak
    endings like "v pravom kolene") - never the full free-text vocabulary (Martin, ziadosti/0135).
    Drops a hit whose matched words are a subset of another hit's (e.g. the real DDXPlus "ankle(R)"
    vs. "posterior aspect of the ankle(R)") - keeps only the most specific match instead of silently
    accepting both. `strict` (used on the opening description) only accepts whole-word label hits.
    A 0-10 scale question is answered by one number ("asi 7", "sedem")."""
    options = question.get("options", [])
    if options and all(o["value"].isdigit() for o in options):
        return _parse_scale(text, question)
    low = _strip_accents(text.lower())
    text_tokens = _tokens(low)
    hits = {}  # value -> most specific matched token set
    for option in options:
        candidates = []
        for field in ("label_en", "label_sk"):
            label = option.get(field)
            if label:
                candidates.extend(_label_variants(label))
        candidates.extend(_sk_aliases(option["value"]))
        matched = []
        for candidate in candidates:
            normalized = _strip_accents(candidate.lower())
            if len(normalized) < _MIN_LABEL_LENGTH:
                continue
            m = (re.search(rf"(?<![a-z0-9]){re.escape(normalized)}(?![a-z0-9])", low) if strict
                 else re.search(re.escape(normalized), low))
            if m and not _is_negated(low, m.start(), _DEFAULT_NEGATIONS):
                matched.append(_canon(t for t, _ in _tokens(normalized)))
                break
        for alternative in _option_alternatives(option):
            hit = _token_hit(alternative, text_tokens, low)
            if hit is not None:
                matched.append(hit)
        if matched:
            hits[option["value"]] = max(matched, key=len)
    return [value for value, words in hits.items()
            if not any(words < other for v, other in hits.items() if v != value)]


def _yes_no_options(question: dict) -> dict:
    """DDXPlus categorical "N"/"Y" questions (e.g. "Do your lesions peel off?") -> {"no": V_x, "yes": V_y}."""
    by_label = {(o.get("label_en") or "").strip().upper(): o["value"] for o in question.get("options", [])}
    return {"no": by_label["N"], "yes": by_label["Y"]} if set(by_label) == {"N", "Y"} else {}


def _resolve_question_text_llm(text: str, question: dict) -> list:
    options = [o["value"] for o in question.get("options", [])]
    meanings = "; ".join(f"{o['value']} = {o.get('label_en', o['value'])}" for o in question.get("options", []))
    system = (
        "The patient was asked this question and typed a free-text answer (Slovak or English). Map it to "
        "zero, one, or more of the allowed option values below - never invent a value outside this list, and "
        f"return an empty list if you're not sure. Question: {question.get('question_en')!r}. "
        f"Allowed values (value = meaning): {meanings}. Reply with JSON {{\"values\": [str, ...]}}."
    )
    try:
        reply = _get_llm().json("parser", system, text)
    except (RuntimeError, ValueError):  # ValueError: invalid JSON twice from the LLM (0330 #2)
        return []
    values = reply.get("values")
    valid = set(options)
    return [v for v in values if isinstance(v, str) and v in valid] if isinstance(values, list) else []


def _resolve_active(text: str, question: dict, use_llm: bool) -> tuple:
    """(resolved, value) for a typed reply to `question` (the raw evidence). "Don't know" resolves to None
    for every type - it always moves the interview forward, like the "Neviem" button."""
    reply = _parse_reply(text)
    if reply == "unknown":
        return True, None
    etype = question.get("type", "binary")
    if etype == "binary":
        if reply in ("yes", "no"):
            return True, reply == "yes"
        if use_llm:
            yes_no = {"question_en": question.get("question_en"),
                      "options": [{"value": "yes", "label_en": "yes"}, {"value": "no", "label_en": "no"}]}
            values = set(_resolve_question_text_llm(text, yes_no))
            if len(values) == 1:
                return True, values.pop() == "yes"
        return False, None
    yes_no = _yes_no_options(question)
    if yes_no and reply in yes_no:
        return True, (yes_no[reply] if etype == "categorical" else [yes_no[reply]])
    default = question.get("default_value")
    if etype == "multi" and reply == "no" and default in {o["value"] for o in question.get("options", [])}:
        return True, [default]  # "does the pain radiate anywhere?" - "nie" -> "nowhere"
    matched = _resolve_question_text_fallback(text, question)
    if (not matched or (etype == "categorical" and len(matched) != 1)) and use_llm:
        matched = _resolve_question_text_llm(text, question)
    if not matched or (etype == "categorical" and len(matched) != 1):
        return False, None
    return True, (matched[0] if etype == "categorical" else matched)


def answer_active_question_text(state: dict, text: str) -> dict:
    """For the current question, resolves typed SK/EN text against ONLY that question's own values
    (Martin, ziadosti/0135) - e.g. "it hurts in my jaw and left arm" against a long pain-location list,
    "áno trochu" / "not really" for a yes/no question, "asi 7" for a 0-10 scale. Returns
    {"state": ..., "resolved": bool} - deliberately NOT a bare state like the other PLAN.md 5.2
    functions, because the caller needs to tell "answered" apart from "ask the patient to clarify"
    (resolved=False leaves `state` unchanged: never guesses, never silently marks a symptom absent,
    never advances to a different question). For a categorical question, 2+ candidate options is
    exactly as unresolved as zero - ambiguous, not a guess. A typed "neviem" / "don't know" resolves to
    value None (same as the "don't know" button), so it always moves forward (ziadosti/0452). Red-flag
    precedence is untouched; this only ever runs instead of a structured click, through engine.answer()."""
    question = next_question(state)
    if question is None:
        return {"state": state, "resolved": False}
    # next_question() returns the already-localized public shape (one "label" per option, picked
    # for the session's lang) - resolution needs the raw evidence definition, with both
    # label_en/label_sk, so a reply in either language can match.
    model = load_model()
    raw_question = model.evidences_by_id[question["id"]]
    resolved, value = _resolve_active(text, raw_question, use_llm=not _get_llm().mock)
    if not resolved:
        return {"state": state, "resolved": False}
    return {"state": answer(state, question["id"], value), "resolved": True}


def update(state: dict, change) -> dict:
    """Check-back ("something changed") text, or doctor findings {"evidence_id", "value"}."""
    s = copy.deepcopy(state)
    s["updates"].append(change)
    if isinstance(change, dict) and "evidence_id" in change:
        model = load_model()
        if change["evidence_id"] in model.evidences_by_id:
            s["answers"][change["evidence_id"]] = change["value"]
            _imply_parents(s["answers"], model)
    else:
        text = change.get("text") if isinstance(change, dict) else change
        if text:
            s = free_text(s, text, answer_active=False)  # check-back text answers no on-screen question
    return s


_GENERIC_RULE_OUT = {"sk": "ďalšie vyšetrenie u lekára", "en": "further evaluation by a doctor"}


def has_red_flag(state: dict) -> bool:
    """Lightweight check (PLAN.md 5.2): same rule matching as result()'s red_flag, skipping the
    differential and the HPO layer entirely. For callers that only need to know whether to stop
    immediately (e.g. the app's own fast path), without paying for the full computation."""
    model = load_model()
    return bool(_triggered_red_flags(state["answers"], model.red_flags))


def result(state: dict) -> dict:
    model = load_model()
    lang = state["lang"]
    answers = state["answers"]
    diseases, evidences_by_id, likelihoods = model.diseases, model.evidences_by_id, model.likelihoods

    triggered = _triggered_red_flags(answers, model.red_flags)
    red_flag_source = None
    red_flag_msg = None
    if triggered:
        worst = _worst_triage(triggered)
        rule = next(r for r in triggered if r["then"] == worst)
        red_flag_msg = _t(rule, "message", lang)
        red_flag_source = rule.get("source_url")

    probability_scores = bayes.log_scores(answers, diseases, evidences_by_id, likelihoods, use_prior=True)
    probability = bayes.normalize(probability_scores)
    match = bayes.posterior(answers, diseases, evidences_by_id, likelihoods, use_prior=False)
    ranked = sorted(diseases, key=lambda d: probability[d["id"]], reverse=True)
    top_ids = {d["id"] for d in ranked[:3]}

    def entry(disease: dict) -> dict:
        did = disease["id"]
        why = bayes.why_contributions(did, answers, diseases, evidences_by_id, likelihoods)
        return {"id": did, "name": _t(disease, "name", lang), "probability": round(probability[did], 4),
                "match": round(match[did], 4), "why": why, "source_url": disease["source_url"]}

    top = [entry(d) for d in ranked[:3]]
    rare_candidates = [d for d in ranked if d["id"] not in top_ids and match[d["id"]] >= RARE_WATCH_MATCH_THRESHOLD]
    rare_candidates.sort(key=lambda d: match[d["id"]], reverse=True)
    rare_watch = [
        {**entry(d), "rule_out_by": d.get(f"rule_out_{lang}") or d.get("rule_out_en") or _GENERIC_RULE_OUT[lang],
         "source": "ddxplus", "ai_summary": None}
        for d in rare_candidates[:2]
    ]
    # Layer 2 (PLAN.md section 10): diseases beyond the 49, from Patrik's HPO data. Only ever adds
    # entries - never touches triage/confidence/no_confident_match/likely_nothing_serious, all of
    # which stay driven by the DDXPlus/fallback core alone.
    rare_watch += hpo.hpo_rare_watch(answers, lang, include_ai_summary=not red_flag_msg)  # 0330 #5: no LLM call on red flag

    top_disease = ranked[0]
    triage = _worst_triage(triggered) or top_disease.get("triage_default", "home")

    unanswered = _askable(model, answers)
    gains = [(e, bayes.expected_info_gain(probability, probability_scores, diseases, likelihoods, e))
             for e in unanswered]
    gains.sort(key=lambda pair: pair[1], reverse=True)
    top_gains = gains[:3]

    checkback_days = max(1, min(7, top_disease.get("checkback_days", DEFAULT_CHECKBACK_DAYS)))
    advice = top_disease.get(f"advice_{lang}") or top_disease.get("advice_en", [])
    confidence = round(probability[top_disease["id"]], 4)
    confidence_pct = min(99, round(confidence * 100))  # CLAUDE.md: never say "100 %"
    confidence_level = "high" if confidence >= CONFIDENCE_STOP else ("medium" if confidence >= 0.4 else "low")
    # "nothing fits well" uses match (symptom fit alone), not probability - principle 5: this never hides
    # the differential, it's just an honest flag alongside the (still fully populated) top/advice/summary.
    no_confident_match = max(match.values(), default=0.0) < NO_MATCH_THRESHOLD
    # "Probably nothing serious" only when EVERY disease currently shown (top + rare watch) is itself
    # mild/home-triage - a single serious contender anywhere in the differential blocks this, by design.
    likely_nothing_serious = (
        not red_flag_msg and triage == "home"
        and all(_is_non_serious(d) for d in ranked[:3])
        and all(_is_non_serious(d) for d in rare_candidates[:2])
        and not any(w["source"] == "hpo" for w in rare_watch)  # HPO diseases have no severity/triage
    )                                                            # to check - an untested rare disease
                                                                   # showing up at all blocks the flag

    reassurance = {
        "sk": "Vyzerá to na nič vážne, malo by to odznieť samo. ",
        "en": "This looks mild and should settle on its own. ",
    }
    # 0330 #3: no "check back within N days" under emergency/112, and correct singular/plural.
    days_sk = "1 dňa" if checkback_days == 1 else f"{checkback_days} dní"
    days_en = "1 day" if checkback_days == 1 else f"{checkback_days} days"
    if triage in ("112", "emergency"):
        summary_templates = {
            "sk": f"Možnou príčinou je {_t(top_disease, 'name', 'sk')} ({confidence_pct} % istota), ale rozhoduje "
                  f"naliehavosť: {'volajte 112' if triage == '112' else 'choďte hneď na pohotovosť'}.",
            "en": f"A possible cause is {_t(top_disease, 'name', 'en')} ({confidence_pct}% confidence), but urgency "
                  f"comes first: {'call 112' if triage == '112' else 'go to the emergency department now'}.",
        }
    else:
        summary_templates = {
            "sk": f"{reassurance['sk'] if likely_nothing_serious else ''}"
                  f"Najpravdepodobnejšie ide o {_t(top_disease, 'name', 'sk')} ({confidence_pct} % istota). "
                  f"Ak sa stav do {days_sk} nezlepší alebo sa zhorší, ozvite sa.",
            "en": f"{reassurance['en'] if likely_nothing_serious else ''}"
                  f"Most likely this is {_t(top_disease, 'name', 'en')} ({confidence_pct}% confidence). "
                  f"If you are not better within {days_en} or you get worse, check back.",
        }

    return {
        "triage": triage,
        "red_flag": red_flag_msg,
        "red_flag_source_url": red_flag_source,  # 0330 #4: the fired rule's own source
        "top": top,
        "rare_watch": rare_watch,
        "confidence": confidence,
        "confidence_level": confidence_level,
        "likely_nothing_serious": likely_nothing_serious,
        "missing": [e["id"] for e, _ in top_gains],
        "refine_by": [{"id": e["id"], "question": _t(e, "question", lang), "expected_gain": round(gain, 3)}
                      for e, gain in top_gains],
        "checkback_days": checkback_days,
        "advice": list(advice),
        "summary": summary_templates[lang],
        "no_confident_match": no_confident_match,
        # Patrik, ziadosti/0357 (Tomas) + 0342/0353 (Martin): additive fields. The app shows `self_care` to the
        # patient only for home/doctor triage without a red flag; `treatment_references` is clinician-only.
        "self_care": _self_care(top_disease, lang),
        "treatment_references": _treatment_references(top_disease["id"], state.get("profile") or {}, lang,
                                                      triage, bool(red_flag_msg)),
    }


# Advice items that are about medicines or escalation are not "non-drug self-care": they stay in `advice` only.
_NOT_SELF_CARE = ("112", "emergency", "pohotovos", "urgent", "seek ", "doctor", "lekár", "lekar", "remedy", "medicine", "inhaler",
                  "antihistamin", "liek", "prípravok", "pripravok", "inhalátor", "inhalator", "adrenalin",
                  "auto-injector", "pharmacist", "lekárnik")


def _self_care(disease: dict, lang: str) -> list:
    """Sourced, non-drug comfort measures from the disease's curated advice (data/curated/diseases_curated.json)."""
    items = disease.get(f"advice_{lang}") or disease.get("advice_en", [])
    source = disease.get("source_url")
    if not source:
        return []
    return [{"kind": "non_drug", "text": text, "source_url": source}
            for text in items if not any(word in text.lower() for word in _NOT_SELF_CARE)]


_OTC_PATH = Path(__file__).resolve().parent.parent / "data" / "curated" / "otc_refs.json"


@lru_cache(maxsize=2)
def _load_otc(_mtime: float) -> dict:
    try:
        return json.loads(_OTC_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _treatment_references(disease_id: str, profile: dict, lang: str, triage: str, red_flag: bool) -> dict:
    """Clinician-only, non-prescription symptom-relief references (data/curated/otc_refs.json, Patrik).
    Never clears an option from the profile alone: missing weight / unknown pregnancy stay "unknown", and any
    pregnancy other than a reported "no" asks for a clinician check. No doses - the leaflet link is the dose source."""
    mtime = _OTC_PATH.stat().st_mtime if _OTC_PATH.exists() else 0.0
    data = _load_otc(mtime)
    condition = (data.get("conditions") or {}).get(disease_id)
    meta = data.get("_meta") or {}
    base = {"status": "no_reviewed_entry", "items": [],
            "not_covered": meta.get(f"not_covered_{lang}") or meta.get("not_covered_en"),
            "disclaimer": meta.get(f"disclaimer_{lang}") or meta.get("disclaimer_en"),
            "urgent_first": bool(red_flag) or triage in ("112", "emergency")}
    if not condition:
        return base
    pregnancy = profile.get("pregnancy_status") or "unknown"
    weight = profile.get("weight_kg")
    checks = [{"field": "pregnancy_status", "value": pregnancy,
               "status": "ok_reported_no" if pregnancy == "no" else "needs_clinician_check"},
              {"field": "weight_kg", "value": weight,
               "status": "not_used_by_source" if weight else "unknown"},
              {"field": "age", "value": profile.get("age"),
               "status": "needs_clinician_check" if profile.get("age") is None else "see_for_whom"}]
    items = []
    for key in condition.get("substances", []):
        sub = (data.get("substances") or {}).get(key)
        if not sub:
            continue
        items.append({"inn": sub.get("inn", key), "atc": sub.get("atc"),
                      "name": sub.get(f"name_{lang}") or sub.get("name_en"),
                      "use": sub.get(f"use_{lang}") or sub.get("use_en"),
                      "for_whom": sub.get(f"for_whom_{lang}") or sub.get("for_whom_en"),
                      "not_for": sub.get("not_for", []), "cautions": sub.get("cautions", []),
                      "side_effects": sub.get("side_effects"), "dispensing": sub.get("dispensing", "unknown"),
                      "leaflet_url": sub.get("leaflet_url"), "source_url": sub.get("source_url"),
                      "dosing": sub.get(f"dosing_{lang}") or sub.get("dosing_en"),
                      "dispensing_note": sub.get(f"dispensing_note_{lang}") or sub.get("dispensing_note_en"),
                      "leaflet_note": sub.get(f"leaflet_note_{lang}") or sub.get("leaflet_note_en"),
                      "profile_checks": checks})
    return {**base, "status": "reviewed" if items else "no_reviewed_entry", "items": items,
            "purpose": condition.get(f"purpose_{lang}") or condition.get("purpose_en"),
            "source_url": condition.get("source_url"),
            "registry": (meta.get("sukl_snapshot") or {})}

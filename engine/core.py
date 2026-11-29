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


def _askable(model, answers: dict) -> list:
    """Unanswered evidences whose DDXPlus parent (if any) is already answered "yes" -
    a child is only worth asking once its parent establishes it's relevant."""
    return [
        e for e in model.evidences
        if e["id"] not in answers and (not e.get("parent") or answers.get(e["parent"]) is True)
    ]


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
    base_scores = bayes.log_scores(answers, model.diseases, model.evidences_by_id, model.likelihoods)
    base_post = bayes.normalize(base_scores)
    if (max(base_post.values(), default=0.0) >= CONFIDENCE_STOP) or (len(answers) >= MAX_QUESTIONS):
        return None
    best = max(
        unanswered,
        key=lambda e: (bayes.expected_info_gain(base_post, base_scores, model.diseases, model.likelihoods, e),
                        e["id"]),
    )
    return ask(best)


def answer(state: dict, evidence_id: str, value) -> dict:
    s = copy.deepcopy(state)
    s["answers"][evidence_id] = value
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


def _free_text_llm(text: str, model) -> dict:
    known = [{"id": e["id"], "type": e.get("type", "binary"),
              "options": [o["value"] for o in e.get("options", [])]} for e in model.evidences]
    system = (
        "You map a patient's free-text message to known medical evidence ids. "
        "Known evidences (id, type, allowed option values for categorical/multi): "
        f"{known}. Reply with JSON {{\"updates\": [{{\"evidence_id\": str, \"value\": bool|str|[str]}}]}}. "
        "Only use evidence ids from the list above. If nothing matches, return an empty list."
    )
    try:
        reply = _get_llm().json("parser", system, text)
    except RuntimeError:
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


def free_text(state: dict, text: str) -> dict:
    s = copy.deepcopy(state)
    s["free_text"].append(text)
    model = load_model()
    llm = _get_llm()
    found = _free_text_fallback(text, model) if llm.mock else _free_text_llm(text, model)
    s["answers"].update(found)
    return s


def _strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


_MIN_LABEL_LENGTH = 3  # a label shorter than this (e.g. "N" for "no travel") false-matches almost
                       # any text as a substring - too short to trust for free-text resolution
_LATERALITY = re.compile(r"^(.*?)\s*\((L|R)\)$", re.IGNORECASE)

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


def _resolve_question_text_fallback(text: str, question: dict) -> list:
    """Deterministic (works without an LLM): which of THIS question's own options are mentioned
    in the text, matched by label (accent/case-insensitive substring, plus left/right word-order
    variants and Patrik's Slovak aliases) - never the full free-text vocabulary (Martin,
    ziadosti/0135). Drops a hit whose matched label is itself a substring of another hit's matched
    label (e.g. the real DDXPlus "ankle(R)" vs. "posterior aspect of the ankle(R)") - keeps only
    the most specific match instead of silently accepting both."""
    low = _strip_accents(text.lower())
    hits = []  # (value, matched_label)
    for option in question.get("options", []):
        candidates = []
        for field in ("label_en", "label_sk"):
            label = option.get(field)
            if label:
                candidates.extend(_label_variants(label))
        candidates.extend(_sk_aliases(option["value"]))
        for candidate in candidates:
            normalized = _strip_accents(candidate.lower())
            if len(normalized) < _MIN_LABEL_LENGTH:
                continue
            i = low.find(normalized)
            if i >= 0 and not _is_negated(low, i, _DEFAULT_NEGATIONS):
                hits.append((option["value"], normalized))
                break
    labels = [label for _, label in hits]
    return [value for value, label in hits if not any(label != other and label in other for other in labels)]


def _resolve_question_text_llm(text: str, question: dict) -> list:
    options = [o["value"] for o in question.get("options", [])]
    system = (
        "The patient was asked this question and typed a free-text answer. Map it to zero, one, "
        "or more of the allowed option values below - never invent a value outside this list, and "
        f"return an empty list if you're not sure. Question: {question.get('question_en')!r}. "
        f"Allowed values: {options}. Reply with JSON {{\"values\": [str, ...]}}."
    )
    try:
        reply = _get_llm().json("parser", system, text)
    except RuntimeError:
        return []
    values = reply.get("values")
    valid = set(options)
    return [v for v in values if isinstance(v, str) and v in valid] if isinstance(values, list) else []


def answer_active_question_text(state: dict, text: str) -> dict:
    """For the current categorical/multi question, resolves typed SK/EN text against ONLY that
    question's own option values (Martin, ziadosti/0135) - e.g. "it hurts in my jaw and left arm"
    against a long pain-location list. Returns {"state": ..., "resolved": bool} - deliberately NOT
    a bare state like the other PLAN.md 5.2 functions, because the caller needs to tell "answered"
    apart from "ask the patient to clarify" (resolved=False leaves `state` unchanged: never
    guesses, never silently marks a symptom absent, never advances to a different question).
    For a categorical question, 2+ candidate options is exactly as unresolved as zero - ambiguous,
    not a guess. "Don't know" (value=None) and red-flag precedence are untouched; this only ever
    runs instead of a structured click, through the same validated engine.answer()."""
    question = next_question(state)
    if question is None or question["type"] not in ("categorical", "multi"):
        return {"state": state, "resolved": False}
    # next_question() returns the already-localized public shape (one "label" per option, picked
    # for the session's lang) - resolution needs the raw evidence definition, with both
    # label_en/label_sk, so a reply in either language can match.
    model = load_model()
    raw_question = model.evidences_by_id[question["id"]]

    llm = _get_llm()
    matched = (_resolve_question_text_fallback(text, raw_question) if llm.mock
               else _resolve_question_text_llm(text, raw_question))
    if not matched or (question["type"] == "categorical" and len(matched) != 1):
        return {"state": state, "resolved": False}

    value = matched[0] if question["type"] == "categorical" else matched
    return {"state": answer(state, question["id"], value), "resolved": True}


def update(state: dict, change) -> dict:
    """Check-back ("something changed") text, or doctor findings {"evidence_id", "value"}."""
    s = copy.deepcopy(state)
    s["updates"].append(change)
    if isinstance(change, dict) and "evidence_id" in change:
        model = load_model()
        if change["evidence_id"] in model.evidences_by_id:
            s["answers"][change["evidence_id"]] = change["value"]
    else:
        text = change.get("text") if isinstance(change, dict) else change
        if text:
            s = free_text(s, text)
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
    red_flag_msg = None
    if triggered:
        worst = _worst_triage(triggered)
        rule = next(r for r in triggered if r["then"] == worst)
        red_flag_msg = _t(rule, "message", lang)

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
    rare_watch += hpo.hpo_rare_watch(answers, lang)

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
    summary_templates = {
        "sk": f"{reassurance['sk'] if likely_nothing_serious else ''}"
              f"Najpravdepodobnejšie ide o {_t(top_disease, 'name', 'sk')} ({confidence_pct} % istota). "
              f"Ak sa stav do {checkback_days} dní nezlepší alebo sa zhorší, ozvite sa.",
        "en": f"{reassurance['en'] if likely_nothing_serious else ''}"
              f"Most likely this is {_t(top_disease, 'name', 'en')} ({confidence_pct}% confidence). "
              f"If you are not better within {checkback_days} days or you get worse, check back.",
    }

    return {
        "triage": triage,
        "red_flag": red_flag_msg,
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

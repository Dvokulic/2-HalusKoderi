"""Picks and verifies the 5 demo patients for the pitch (Patrik, role data). PLAN.md section 6, task 4.

Every demo patient is a real synthetic patient from the DDXPlus TEST sample (data/test_patients.jsonl),
played through the real engine (engine/core.py) exactly like the app does: the engine picks each question,
the patient answers from their DDXPlus evidences. Only patients whose live result matches the scenario are
kept, so the pitch never shows a hand-made, unverified result.

Writes data/demo_patients.json: per scenario the profile, an opening line (EN + SK), the full interview
script (question -> answer, both languages) and the engine result it produced (triage, top 3, rare watch,
red flag). Scenario "rare" also has a doctor_finding: one fact the patient forgot, which the doctor adds
(engine.update) and the rare disease rises to the top.

Run (after data/model/*.json and data/test_patients.jsonl exist):  python scripts/data_demo_patients.py
Re-run whenever the engine or the model tables change; it fails loudly if a scenario can't be matched.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine import bayes  # noqa: E402
from engine import core  # noqa: E402
from engine.model_data import load_model  # noqa: E402

OUT = ROOT / "data" / "demo_patients.json"
MAX_CANDIDATES = 8
MAX_QUESTIONS = 25

SCENARIOS = [
    {"id": "common_home", "pathology": "influenza", "want": {"triage": ["home"], "top1": True, "red_flag": False},
     "title_en": "Common case: stay home", "title_sk": "Bežný prípad: liečba doma",
     "opening_en": "Since yesterday I've had a fever, I ache all over and I feel completely drained.",
     "opening_sk": "Od včera mám horúčku, všetko ma bolí a som úplne bez síl."},
    {"id": "needs_doctor", "pathology": "pneumonia", "want": {"triage": ["doctor"], "top1": True, "red_flag": False},
     "title_en": "Needs a doctor", "title_sk": "Treba ísť k lekárovi",
     "opening_en": "I've had a cough for a few days and now I have a fever and it hurts when I breathe in.",
     "opening_sk": "Už pár dní kašlem, teraz mám aj horúčku a bolí ma pri nádychu."},
    {"id": "red_flag_112", "pathology": "unstable_angina", "want": {"triage": ["112"], "red_flag": True},
     "free_text_opening": True, "requires": ["E_14", "E_66"],
     "fallback_pathologies": ["possible_nstemi_stemi", "anaphylaxis", "spontaneous_pneumothorax", "pulmonary_embolism",
                              "epiglottitis", "guillain_barre_syndrome"],
     "title_en": "Red flag: call 112", "title_sk": "Varovný príznak: volajte 112",
     "opening_en": "I have a pressure in my chest, even now while I'm sitting.",
     "opening_sk": "Tlačí ma na hrudi, aj teraz, keď sedím."},
    {"id": "rare_direct", "pathology": "myasthenia_gravis", "want": {"top1": True},
     "fallback_pathologies": ["sarcoidosis", "sle", "chagas", "tuberculosis", "whooping_cough"],
     "title_en": "Rare disease found directly", "title_sk": "Zriedkavú chorobu nájde engine rovno",
     "opening_en": "", "opening_sk": ""},
    {"id": "rare", "pathology": "myasthenia_gravis", "fallback_pathologies": ["sle", "sarcoidosis", "chagas"],
     "title_en": "Rare disease the engine keeps on the table", "title_sk": "Zriedkavá choroba, na ktorú engine nezabudne",
     "opening_en": "I keep getting tired and my heart sometimes races. It's probably just stress at work.",
     "opening_sk": "Stále som unavený/á a srdce mi občas búši. Asi je to len stres v práci."},
    {"id": "wrong_self_diagnosis", "pathology": "pulmonary_embolism", "wrong": "panic_attack",
     "want": {"triage": ["112", "emergency"]},
     "title_en": "Patient insists on the wrong self-diagnosis", "title_sk": "Pacient trvá na zlej samodiagnóze",
     "opening_en": "It's just my anxiety again, I'm sure. I only want something to calm down.",
     "opening_sk": "To je zas len moja úzkosť, som si istý/á. Chcem len niečo na upokojenie.",
     "self_diagnosis_en": "panic attack", "self_diagnosis_sk": "panický záchvat"},
]


# Opening line per disease actually picked (a scenario may fall back to another disease).
OPENINGS = {
    "unstable_angina": ("I have chest pain even now while I'm sitting, and I'm short of breath.",
                        "Bolí ma na hrudi aj teraz, keď sedím, a mám dýchavicu."),
    "possible_nstemi_stemi": ("My chest feels heavy and tight and I'm sweating.",
                              "Hrudník mám ťažký a stiahnutý a potím sa."),
    "anaphylaxis": ("I ate something at a party and now my throat feels tight.",
                    "Na oslave som niečo zjedol/zjedla a teraz mám stiahnuté hrdlo."),
    "spontaneous_pneumothorax": ("A sudden sharp pain on one side of my chest, and I can't catch my breath.",
                                 "Náhla ostrá bolesť na jednej strane hrudníka a nemôžem sa nadýchnuť."),
    "pulmonary_embolism": ("It's just my anxiety again, I'm sure. I only want something to calm down.",
                           "To je zas len moja úzkosť, som si istý/á. Chcem len niečo na upokojenie."),
    "epiglottitis": ("My throat hurts so much I can't swallow, and my voice sounds muffled.",
                     "Hrdlo ma bolí tak, že nemôžem prehĺtať, a hlas mám pridusený."),
    "guillain_barre_syndrome": ("My legs have been getting weaker for a few days and my feet tingle.",
                                "Nohy mi pár dní slabnú a mravčia mi chodidlá."),
    "chagas": ("I keep getting tired and my heart sometimes races. It's probably just stress at work.",
               "Stále som unavený/á a srdce mi občas búši. Asi je to len stres v práci."),
    "myasthenia_gravis": ("My arms and legs feel weak, worse in the evening. I'm probably just overworked.",
                          "Ruky a nohy mám slabé, večer je to horšie. Asi som len prepracovaný/á."),
    "sarcoidosis": ("I've had a dry cough for weeks and I get out of breath easily. Probably a cold that won't go away.",
                    "Už týždne mám suchý kašeľ a ľahko sa zadýcham. Asi nachladnutie, ktoré nechce prejsť."),
    "sle": ("My joints ache and I'm exhausted all the time. Probably just getting older.",
            "Bolia ma kĺby a som stále vyčerpaný/á. Asi len starnem."),
}


def known_of(patient: dict) -> set:
    return set(patient["evidences"]) | {patient["initial_evidence"]}


def reply(evidence: dict, known: set, withheld: set):
    eid, etype = evidence["id"], evidence.get("type", "binary")
    options = [o["value"] for o in evidence.get("options", [])]
    if eid in withheld:  # the patient forgot it: answers as if it weren't there
        known = {k for k in known if k != eid and not k.startswith(eid + "=")}
    if etype == "binary":
        return eid in known
    if etype == "multi":
        return [o for o in options if f"{eid}={o}" in known]
    return next((o for o in options if f"{eid}={o}" in known), options[0] if options else None)


def label(evidence: dict, value, lang: str) -> str:
    yes_no = {"sk": ("áno", "nie"), "en": ("yes", "no")}[lang]
    if isinstance(value, bool):
        return yes_no[0] if value else yes_no[1]
    opts = {o["value"]: o[f"label_{lang}"] for o in evidence.get("options", [])}
    if isinstance(value, list):
        return ", ".join(opts.get(v, v) for v in value) or yes_no[1]
    return opts.get(value, str(value))


def play(patient: dict, withheld: set = frozenset(), opening: str | None = None):
    model = load_model()
    known = known_of(patient)
    s = core.new_session({"age": patient["age"], "sex": patient["sex"]}, "en")
    script = []
    if opening:  # the patient types the opening line; the engine maps it to evidences (LLM or keyword fallback)
        s = core.free_text(s, opening)
        wrong = [e for e, v in s["answers"].items() if v is True and e not in known]
        if wrong:
            raise ValueError(f"opening maps to evidences this patient doesn't have: {wrong}")
        script.append({"free_text": opening, "mapped_to": sorted(s["answers"])})
    for _ in range(MAX_QUESTIONS):
        q = core.next_question(s)
        if q is None:
            break
        ev = model.evidences_by_id[q["id"]]
        value = reply(ev, known, withheld)
        s = core.answer(s, q["id"], value)
        script.append({"evidence_id": q["id"], "question_en": ev["question_en"], "question_sk": ev["question_sk"],
                       "value": value, "answer_en": label(ev, value, "en"), "answer_sk": label(ev, value, "sk")})
    return s, script


def summary(state: dict) -> dict:
    r = core.result(state)
    rf = core._triggered_red_flags(state["answers"], load_model().red_flags)
    return {"triage": r["triage"], "red_flag_ids": [x["id"] for x in rf],
            "top": [{"id": t["id"], "probability": t["probability"], "match": t["match"]} for t in r["top"]],
            "rare_watch": [{"id": t["id"], "probability": t["probability"], "match": t["match"]} for t in r["rare_watch"]],
            "checkback_days": r["checkback_days"]}


def prefilter(patients: list, sc: dict) -> list:
    """Cheap ranking before the slow interview: true disease first on the full evidence set."""
    model = load_model()
    out = []
    for p in patients:
        if p["pathology"] != sc["pathology"]:
            continue
        if any(r not in known_of(p) for r in sc.get("requires", [])):
            continue
        answers = {}
        for k in known_of(p):
            eid, _, val = k.partition("=")
            ev = model.evidences_by_id[eid]
            answers[eid] = True if not val else (answers.get(eid, []) + [val] if ev["type"] == "multi" else val)
        post = bayes.posterior(answers, model.diseases, model.evidences_by_id, model.likelihoods)
        out.append((post[sc["pathology"]], p))
    out.sort(key=lambda x: -x[0])
    return [p for _, p in out[:MAX_CANDIDATES]]


# Signs a doctor can see or feel on examination even if the patient never mentioned them.
EXAM_SIGNS = {"E_172": "ptosis", "E_154": "pallor", "E_9": "swollen lymph nodes", "E_129": "skin lesions",
              "E_151": "swelling", "E_74": "red eyes", "E_206": "mouth ulcers"}


def forgotten_candidates(p: dict, did: str) -> list:
    """Facts a patient easily forgets but a doctor asks about: travel first, then the medical-history
    (antecedent) evidences that point most strongly to this disease."""
    model = load_model()
    L = model.likelihoods
    out = []
    for k in p["evidences"]:
        eid, _, val = k.partition("=")
        ev = model.evidences_by_id[eid]
        if eid == "E_204" and val and val != ev["options"][0]["value"]:
            out.append((1e9, eid, val))
            continue
        if eid in EXAM_SIGNS and not val:
            out.append((1e12, eid, None))  # best story: the doctor SEES it on examination
            continue
        elif ev.get("is_antecedent") and ev["type"] == "binary":
            avg = sum(d["prior"] * L[d["id"]].get(eid, 0.5) for d in model.diseases)
            out.append((L[did].get(eid, 0.5) / max(avg, 1e-6), eid, None))
    out.sort(reverse=True)
    return [(eid, val) for _, eid, val in out[:3]]


def try_rare(p: dict, did: str):
    model = load_model()
    for eid, val in forgotten_candidates(p, did):
        s, script = play(p, withheld={eid})
        before = summary(s)
        if before["top"][0]["id"] == did or before["red_flag_ids"]:
            continue
        value = val if val is not None else True
        after = summary(core.update(s, {"evidence_id": eid, "value": value}))
        if after["top"][0]["id"] != did:
            continue
        ev = model.evidences_by_id[eid]
        return {"result": before, "result_after_finding": after,
                "doctor_finding": {"evidence_id": eid, "value": value,
                                   "question_en": ev["question_en"], "question_sk": ev["question_sk"],
                                   "answer_en": label(ev, value, "en"), "answer_sk": label(ev, value, "sk")},
                "script": script, "patient": p,
                "rare_in_watch_before": did in [x["id"] for x in before["rare_watch"]]}
    return None


def matches(sc: dict, res: dict) -> bool:
    w = sc.get("want", {})
    top1 = res["top"][0]["id"]
    if "triage" in w and res["triage"] not in w["triage"]:
        return False
    if w.get("top1") and top1 != sc["pathology"]:
        return False
    if "red_flag" in w and bool(res["red_flag_ids"]) != w["red_flag"]:
        return False
    if sc.get("wrong") and top1 == sc["wrong"]:
        return False
    if sc["id"] == "wrong_self_diagnosis" and sc["pathology"] not in [t["id"] for t in res["top"]] and not res["red_flag_ids"]:
        return False
    return True


def main() -> int:
    model = load_model()
    if model.source != "data":
        print("data/model/*.json missing - build the model first (data/SOURCES.md)")
        return 1
    patients = [json.loads(line) for line in (ROOT / "data" / "test_patients.jsonl").read_text(encoding="utf-8").splitlines()]
    demos, failed = [], []
    for sc in SCENARIOS:
        chosen = None
        tries = [sc] + [{**sc, "pathology": alt} for alt in sc.get("fallback_pathologies", [])]
        candidates = [p for t in tries for p in prefilter(patients, t)]
        for p in candidates:
            if sc["id"] == "rare":
                chosen = try_rare(p, p["pathology"])
                if chosen:
                    break
                continue
            opening = OPENINGS.get(p["pathology"], (sc["opening_en"],))[0] if sc.get("free_text_opening") else None
            try:
                s, script = play(p, opening=opening)
            except ValueError:
                continue
            res = summary(s)
            if matches(sc, res):
                chosen = {"result": res, "script": script, "patient": p}
                break
        if not chosen:
            failed.append(sc["id"])
            print(f"!! no matching test patient for scenario {sc['id']}")
            continue
        p = chosen.pop("patient")
        demo = {k: sc[k] for k in sc if k not in ("want", "wrong", "fallback_pathologies", "pathology", "requires")}
        if p["pathology"] in OPENINGS:
            demo["opening_en"], demo["opening_sk"] = OPENINGS[p["pathology"]]
        demo.update({"profile": {"age": p["age"], "sex": p["sex"]}, "true_pathology": p["pathology"],
                     "evidences": p["evidences"], "initial_evidence": p["initial_evidence"],
                     "source": "DDXPlus test set (synthetic), verified against engine/core.py", "sk_reviewed": False})
        demo.update(chosen)
        demos.append(demo)
        r = chosen["result"]
        print(f"{sc['id']}: age {p['age']} {p['sex']}, {len(chosen['script'])} questions, triage {r['triage']}, "
              f"top {[t['id'] for t in r['top']]}, red flags {r['red_flag_ids']}"
              + (f" -> after finding top {chosen['result_after_finding']['top'][0]['id']}, "
                 f"rare watch before: {chosen['rare_in_watch_before']}" if sc["id"] == "rare" else ""))
    OUT.write_text(json.dumps(demos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(demos)} demo patients")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

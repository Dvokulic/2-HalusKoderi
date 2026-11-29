"""Validates data/model/*.json and data/test_patients.jsonl against PLAN.md section 5.1 (Patrik, role data).

Run: python scripts/data_validate.py   -> prints problems, exit code 1 if any.
Also imported by tests/test_data_model.py.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL = ROOT / "data" / "model"
FILES = ("diseases", "evidences", "likelihoods", "red_flags")


def model_files_exist() -> bool:
    return all((MODEL / f"{name}.json").exists() for name in FILES)


def load(name: str):
    return json.loads((MODEL / f"{name}.json").read_text(encoding="utf-8"))


def validate() -> list[str]:
    problems: list[str] = []
    bad = problems.append
    diseases, evidences, likelihoods, red_flags = (load(n) for n in FILES)

    ev = {e["id"]: e for e in evidences}
    if len(ev) != len(evidences):
        bad("evidences: duplicate ids")
    for e in evidences:
        for k in ("id", "question_en", "question_sk", "type", "options", "parent", "sk_reviewed"):
            if k not in e:
                bad(f"evidence {e.get('id')}: missing {k}")
        if not e.get("question_en") or not e.get("question_sk"):
            bad(f"evidence {e['id']}: empty question text")
        if e.get("type") not in ("binary", "categorical", "multi"):
            bad(f"evidence {e['id']}: bad type {e.get('type')}")
        if e.get("type") != "binary" and not e.get("options"):
            bad(f"evidence {e['id']}: {e.get('type')} without options")
        for o in e.get("options", []):
            if not (isinstance(o.get("value"), str) and o.get("label_en") and o.get("label_sk")):
                bad(f"evidence {e['id']}: bad option {o}")
        if e.get("parent") is not None and e["parent"] not in ev:
            bad(f"evidence {e['id']}: unknown parent {e['parent']}")

    keys = set()
    for e in evidences:
        if e["type"] == "binary":
            keys.add(e["id"])
        else:
            keys.update(f"{e['id']}={o['value']}" for o in e["options"])

    ids = {d["id"] for d in diseases}
    if len(ids) != len(diseases):
        bad("diseases: duplicate ids")
    prior_sum = sum(d.get("prior", 0) for d in diseases)
    if abs(prior_sum - 1) > 0.01:
        bad(f"diseases: priors sum to {prior_sum:.4f}, expected 1")
    for d in diseases:
        for k in ("id", "name_en", "name_sk", "prior", "severity", "triage_default", "checkback_days",
                  "advice_en", "advice_sk", "source_url", "sk_reviewed"):
            if k not in d:
                bad(f"disease {d.get('id')}: missing {k}")
        if d.get("triage_default") not in ("home", "doctor", "emergency"):
            bad(f"disease {d['id']}: bad triage_default")
        if not (isinstance(d.get("checkback_days"), int) and 1 <= d["checkback_days"] <= 7):
            bad(f"disease {d['id']}: checkback_days must be 1..7")
        if d.get("severity") not in (1, 2, 3, 4, 5):
            bad(f"disease {d['id']}: severity must be 1..5")
        if not str(d.get("source_url", "")).startswith("https://"):
            bad(f"disease {d['id']}: source_url missing")
        if not d.get("advice_en") or len(d.get("advice_en", [])) != len(d.get("advice_sk", [])):
            bad(f"disease {d['id']}: advice_en/advice_sk empty or different length")
        if not 0 < d.get("prior", 0) < 1:
            bad(f"disease {d['id']}: prior must be in (0, 1)")
        text = " ".join(d.get("advice_en", []) + d.get("advice_sk", []))
        if "100 %" in text or "100%" in text:
            bad(f"disease {d['id']}: never say 100 %")

    if set(likelihoods) != ids:
        bad("likelihoods: disease ids differ from diseases.json")
    for did, table in likelihoods.items():
        unknown = set(table) - keys
        if unknown:
            bad(f"likelihoods {did}: unknown keys {sorted(unknown)[:5]}")
        for k, p in table.items():
            if not 0 < p < 1:
                bad(f"likelihoods {did}.{k} = {p}, must be in (0, 1)")

    for e in evidences:
        if e["type"] != "categorical":
            continue
        for did, table in likelihoods.items():
            row = [table.get(f"{e['id']}={o['value']}") for o in e["options"]]
            if None in row or abs(sum(row) - 1) > 0.001:
                bad(f"likelihoods {did}.{e['id']}: categorical row must be complete and sum to 1")
                break

    rf_ids = set()
    for r in red_flags:
        rf_ids.add(r.get("id"))
        if r.get("then") not in ("112", "emergency"):
            bad(f"red flag {r.get('id')}: then must be 112 or emergency")
        if not r.get("if_all"):
            bad(f"red flag {r.get('id')}: empty if_all")
        for cond in r.get("if_all", []):
            if "=" in cond:
                eid, _ = cond.split("=", 1)
                if cond not in keys or ev[eid]["type"] not in ("categorical", "multi"):
                    bad(f"red flag {r.get('id')}: '{cond}' must be a categorical/multi evidence=value")
            elif cond not in ev or ev[cond]["type"] != "binary":
                bad(f"red flag {r.get('id')}: '{cond}' must be a binary evidence id")
        if not (r.get("message_en") and r.get("message_sk") and str(r.get("source_url", "")).startswith("https://")):
            bad(f"red flag {r.get('id')}: needs message_en, message_sk and source_url")
    if len(rf_ids) != len(red_flags):
        bad("red_flags: duplicate ids")

    tp = ROOT / "data" / "test_patients.jsonl"
    if tp.exists():
        for i, line in enumerate(tp.read_text(encoding="utf-8").splitlines(), 1):
            p = json.loads(line)
            for k in ("age", "sex", "evidences", "initial_evidence", "pathology", "differential"):
                if k not in p:
                    bad(f"test_patients line {i}: missing {k}")
            if p.get("pathology") not in ids:
                bad(f"test_patients line {i}: unknown pathology {p.get('pathology')}")
            if p.get("initial_evidence") not in ev:
                bad(f"test_patients line {i}: unknown initial_evidence")
    return problems


def main() -> int:
    if not model_files_exist():
        print("data/model/*.json not built yet (see data/SOURCES.md)")
        return 1
    problems = validate()
    for p in problems[:50]:
        print("-", p)
    d, e, r = (len(load(n)) for n in ("diseases", "evidences", "red_flags"))
    print(f"{d} diseases, {e} evidences, {r} red flags: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

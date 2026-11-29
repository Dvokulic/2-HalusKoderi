"""Builds the model tables from the English DDXPlus release (Patrik, role data). PLAN.md section 5.1.

Inputs (git-ignored, download from https://figshare.com/articles/dataset/DDXPlus_Dataset_English_/22687585):
  data/ddxplus/raw/release_conditions.json, release_evidences.json,
  release_train_patients.zip, release_test_patients.zip
Curated inputs (committed):
  data/curated/diseases_curated.json  (scripts/data_curated_diseases.py)
  data/curated/translations_sk.json   (Slovak questions/options, LLM draft, sk_reviewed=false)
Outputs:
  data/model/diseases.json, evidences.json, likelihoods.json
  data/test_patients.jsonl  (2 000 random test-set patients, seed 42, never used for tuning)
Red flags are written separately by scripts/data_red_flags.py.

Likelihoods (keys identical for all diseases are dropped, they cancel out): P(evidence | disease) counted over the TRAIN patients of that disease, Laplace-smoothed
and clipped to [FLOOR, 1 - FLOOR] so one wrong answer can never rule a disease out completely.
Binary: P(present). Categorical: P(value) for every option (missing -> the evidence's default value).
Multi: P(option selected) per option.
Priors: pathology frequencies in the train set.

Run: python scripts/data_build_model.py [--floor 0.01] [--test-size 2000]
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import random
import re
import unicodedata
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "ddxplus" / "raw"
CURATED = ROOT / "data" / "curated"
MODEL = ROOT / "data" / "model"

TYPE_MAP = {"B": "binary", "C": "categorical", "M": "multi"}
SEP = "_@_"


def slug(name: str) -> str:
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", ascii_name.lower()).strip("_")


def parse_list(cell: str) -> list[str]:
    """"['E_53', 'E_54_@_V_112']" -> ['E_53', 'E_54_@_V_112'] (fast, no eval)."""
    cell = cell.strip()[1:-1]
    return [x.strip().strip("'\"") for x in cell.split(",") if x.strip()] if cell else []


def parse_differential(cell: str) -> list:
    pairs = re.findall(r"\[\s*['\"](.+?)['\"]\s*,\s*([0-9.eE+-]+)\s*\]", cell)
    return [[name, float(p)] for name, p in pairs]


def read_patients(zip_path: Path):
    with zipfile.ZipFile(zip_path) as z:
        with z.open(z.namelist()[0]) as f:
            yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"))


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def split_token(tok: str):
    if SEP in tok:
        eid, val = tok.split(SEP, 1)
        return eid, val
    return tok, None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--floor", type=float, default=0.01)
    ap.add_argument("--test-size", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    conditions = json.loads((RAW / "release_conditions.json").read_text(encoding="utf-8"))
    raw_ev = json.loads((RAW / "release_evidences.json").read_text(encoding="utf-8"))
    curated = json.loads((CURATED / "diseases_curated.json").read_text(encoding="utf-8"))
    sk = json.loads((CURATED / "translations_sk.json").read_text(encoding="utf-8"))
    name_to_id = {name: slug(name) for name in conditions}

    # ---- evidences.json ----
    evidences = []
    for e in raw_ev.values():
        etype = TYPE_MAP[e["data_type"]]
        options = []
        if etype != "binary":
            for v in e["possible-values"]:
                vs = str(v)
                meaning = e["value_meaning"].get(vs)
                options.append({"value": vs,
                                "label_en": meaning["en"] if meaning else vs,
                                "label_sk": sk["values"].get(vs, vs) if meaning else vs})
        # default option first: the eval treats an unlisted categorical answer as options[0]
        options.sort(key=lambda o: o["value"] != str(e["default_value"]))
        # parent = DDXPlus code_question (5 point to ids missing from the release -> no parent)
        parent = e["code_question"] if e["code_question"] != e["name"] and e["code_question"] in raw_ev else None
        evidences.append({"id": e["name"], "question_en": e["question_en"],
                          "question_sk": sk["evidences"][e["name"]], "type": etype, "options": options,
                          "parent": parent, "is_antecedent": bool(e["is_antecedent"]),
                          "default_value": None if etype == "binary" else str(e["default_value"]),
                          "sk_reviewed": False})
    evidences.sort(key=lambda x: int(x["id"].split("_")[1]))
    ev_by_id = {e["id"]: e for e in evidences}

    # ---- count train patients ----
    n_by_disease = Counter()
    counts = defaultdict(Counter)  # disease_id -> Counter of keys ("E_1" or "E_1=V_2")
    for row in read_patients(RAW / "release_train_patients.zip"):
        did = name_to_id[row["PATHOLOGY"]]
        n_by_disease[did] += 1
        seen_val = {}
        c = counts[did]
        for tok in parse_list(row["EVIDENCES"]):
            eid, val = split_token(tok)
            if val is None:
                c[eid] += 1
            else:
                seen_val.setdefault(eid, set()).add(val)
        for e in evidences:
            if e["type"] == "binary":
                continue
            if e["type"] == "categorical":
                vals = seen_val.get(e["id"]) or {e["default_value"]}
                vals = {sorted(vals)[0]} if len(vals) > 1 else vals
            else:  # multi: only the options the patient actually reported
                vals = seen_val.get(e["id"], set())
            for v in vals:
                c[f"{e['id']}={v}"] += 1
    total = sum(n_by_disease.values())
    print(f"train patients: {total}")

    # ---- likelihoods.json ----
    lo, hi = args.floor, 1 - args.floor
    clip = lambda p: round(min(max(p, lo), hi), 4)
    likelihoods = {}
    for name, did in sorted(name_to_id.items(), key=lambda x: x[1]):
        n, c = n_by_disease[did], counts[did]
        table = {}
        for e in evidences:
            eid = e["id"]
            if e["type"] == "binary":
                table[eid] = clip((c[eid] + 1) / (n + 2))
            elif e["type"] == "categorical":
                k = len(e["options"])
                row = {o["value"]: clip((c[f"{eid}={o['value']}"] + 1) / (n + k)) for o in e["options"]}
                total_row = sum(row.values())  # clipping breaks sum = 1; renormalize so P(value | disease) is a distribution
                for v, p in row.items():
                    table[f"{eid}={v}"] = round(p / total_row, 5)
            else:
                for o in e["options"]:
                    table[f"{eid}={o['value']}"] = clip((c[f"{eid}={o['value']}"] + 1) / (n + 2))
        likelihoods[did] = table

    # Drop keys that are identical for every disease (e.g. pain locations no disease ever reports): the engine's
    # default for a missing key is the same for all diseases, so they cancel out of the posterior anyway.
    # Halves the table and the engine's work, no change to any probability.
    first = next(iter(likelihoods.values()))
    categorical = {e["id"] for e in evidences if e["type"] == "categorical"}
    # categorical rows are kept whole: the engine's default for a missing categorical key (1/k) would break sum = 1
    constant = [k for k in first if len({t[k] for t in likelihoods.values()}) == 1
                and k.split("=")[0] not in categorical]
    for t in likelihoods.values():
        for k in constant:
            del t[k]
    print(f"dropped {len(constant)} likelihood keys that are identical for all diseases")

    # ---- diseases.json ----
    diseases = []
    for name, cond in conditions.items():
        did = name_to_id[name]
        cur = curated[name]
        item = {"id": did, "name_en": cond["cond-name-eng"], "name_sk": cur["name_sk"],
                "prior": round(n_by_disease[did] / total, 6),
                # DDXPlus severity is 1 = most severe .. 5 = least; ours is 1 = mild .. 5 = most severe
                "severity": 6 - int(cond["severity"]),
                "triage_default": cur["triage_default"], "checkback_days": cur["checkback_days"],
                "advice_en": cur["advice_en"], "advice_sk": cur["advice_sk"],
                "source_url": cur["source_url"], "icd10": cond.get("icd10-id"), "ddxplus_name": name,
                "sk_reviewed": False}
        if "rule_out_en" in cur:
            item["rule_out_en"], item["rule_out_sk"] = cur["rule_out_en"], cur["rule_out_sk"]
        diseases.append(item)
    diseases.sort(key=lambda d: d["id"])

    # ---- test_patients.jsonl ----
    test_rows = list(read_patients(RAW / "release_test_patients.zip"))
    rng = random.Random(args.seed)
    sample = rng.sample(test_rows, min(args.test_size, len(test_rows)))
    lines = []
    for row in sample:
        # evidences in the likelihoods.json key convention: "E_91" or "E_54=V_112" (what eval/simulate.py reads)
        toks = [eid if val is None else f"{eid}={val}" for eid, val in map(split_token, parse_list(row["EVIDENCES"]))]
        init_eid, _ = split_token(row["INITIAL_EVIDENCE"])
        lines.append(json.dumps({
            "age": int(row["AGE"]), "sex": row["SEX"], "evidences": toks,
            "initial_evidence": init_eid, "pathology": name_to_id[row["PATHOLOGY"]],
            "differential": [[name_to_id[n], round(p, 4)] for n, p in parse_differential(row["DIFFERENTIAL_DIAGNOSIS"])],
        }, ensure_ascii=False))

    write_json(MODEL / "diseases.json", diseases)
    write_json(MODEL / "evidences.json", evidences)
    (MODEL / "likelihoods.json").write_text(
        json.dumps(likelihoods, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    (ROOT / "data" / "test_patients.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"diseases {len(diseases)}, evidences {len(evidences)}, "
          f"likelihood keys/disease {len(next(iter(likelihoods.values())))}, test patients {len(lines)}")


if __name__ == "__main__":
    main()

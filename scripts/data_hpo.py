"""HPO rare-disease layer (Patrik, role data). Request ziadosti/2323-david-pre-patrik-hpo-rare-disease-layer.md.

Adds coverage beyond the 49 DDXPlus diseases; it never replaces the DDXPlus core.
Inputs (git-ignored, data/ddxplus/raw/hpo/):
  hp.json, phenotype.hpoa   https://github.com/obophenotype/human-phenotype-ontology/releases (v2026-09-01)
  en_product9_prev.xml      https://www.orphadata.com/data/xml/en_product9_prev.xml (Orphanet prevalence, CC BY 4.0)
Outputs (data/hpo/):
  diseases.json      [{id, name_en, name_sk, sk_reviewed, prevalence_class, prevalence_estimate, source_url}]
  phenotypes.json    [{id, label_en, synonyms_en, parent}]   (terms used by the annotations + their ancestors)
  associations.json  {disease_id: {hp_id: frequency_weight}}
  ddxplus_to_hpo.json {ddxplus_evidence_id: hp_id}            (shared symptoms only)
  meta.json          versions, frequency mapping, licenses

Only ORPHANET-sourced annotations are used (Orphanet data is CC BY 4.0; OMIM-derived annotations have extra
reuse conditions). HPO labels and ids are copied unchanged (HPO license: content must not be altered).
Run: python scripts/data_hpo.py
"""

from __future__ import annotations

import csv
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "ddxplus" / "raw" / "hpo"
OUT = ROOT / "data" / "hpo"
HPO_VERSION = "2026-09-01"

# HPO frequency terms -> weight P(phenotype | disease). Midpoint of each HPO range, clipped like DDXPlus to [0.01, 0.99].
FREQ_TERMS = {
    "HP:0040280": 0.99,   # Obligate (100 %)
    "HP:0040281": 0.895,  # Very frequent (80-99 %)
    "HP:0040282": 0.545,  # Frequent (30-79 %)
    "HP:0040283": 0.17,   # Occasional (5-29 %)
    "HP:0040284": 0.025,  # Very rare (1-4 %)
}
EXCLUDED = "HP:0040285"   # Excluded (0 %) -> row skipped
UNKNOWN_FREQ = 0.5        # annotation without a frequency
FLOOR = 0.01

# Orphanet point-prevalence classes -> rough midpoint, so the engine has a number if it wants a prior.
PREVALENCE_ESTIMATE = {
    "<1 / 1 000 000": 5e-7,
    "1-9 / 1 000 000": 5e-6,
    "1-9 / 100 000": 5e-5,
    "1-5 / 10 000": 3e-4,
    "6-9 / 10 000": 7.5e-4,
    ">1 / 1000": 1.5e-3,
}

# DDXPlus evidence -> HPO term, by exact HPO label (resolved to an id from hp.json below, so no id is typed by hand).
DDXPLUS_TO_HPO_LABEL = {
    "E_91": "Fever", "E_201": "Cough", "E_66": "Dyspnea", "E_14": "Chest pain", "E_159": "Syncope",
    "E_154": "Pallor", "E_155": "Palpitations", "E_210": "Hematemesis", "E_140": "Melena", "E_51": "Diarrhea",
    "E_89": "Fatigue", "E_114": "Irritability", "E_82": "Presyncope", "E_148": "Nausea", "E_94": "Chills",
    "E_220": "Pleuritic chest pain", "E_161": "Decreased appetite", "E_179": "Hematochezia", "E_162": "Weight loss",
    "E_173": "Heartburn", "E_93": "Paresthesia", "E_30": "Abdominal distention", "E_181": "Rhinorrhea",
    "E_43": "Seizure", "E_156": "Facial palsy", "E_144": "Myalgia", "E_217": "Orthopnea",
    "E_64": "Exertional dyspnea", "E_96": "Weight gain", "E_50": "Hyperhidrosis", "E_97": "Sore throat",
    "E_9": "Lymphadenopathy", "E_65": "Dysphagia", "E_205": "Trismus", "E_63": "Dysarthria",
    "E_212": "Hoarse voice", "E_206": "Oral ulcer", "E_52": "Diplopia", "E_172": "Ptosis",
    "E_90": "Fatigable weakness", "E_211": "Vomiting", "E_214": "Wheezing", "E_45": "Hemoptysis",
    "E_194": "Stridor", "E_39": "Confusion", "E_103": "Anosmia", "E_23": "Sleep apnea", "E_192": "Torticollis",
    "E_145": "Menorrhagia", "E_77": "Productive cough", "E_164": "Arrhythmia", "E_190": "Drooling",
    "E_67": "Paroxysmal nocturnal dyspnea", "E_151": "Edema", "E_178": "Abnormal bleeding",
    "E_84": "Limb muscle weakness", "E_74": "Conjunctival injection", "E_92": "Flushing",
    "E_127": "Epiphora",
}


def hp_id(uri: str) -> str:
    return uri.rsplit("/", 1)[-1].replace("_", ":")


def load_hpo():
    graph = json.loads((RAW / "hp.json").read_text(encoding="utf-8"))["graphs"][0]
    terms = {}
    for n in graph["nodes"]:
        if "HP_" not in n["id"] or n.get("meta", {}).get("deprecated"):
            continue
        meta = n.get("meta", {})
        terms[hp_id(n["id"])] = {"label_en": n.get("lbl", ""),
                                 "synonyms_en": sorted({s["val"] for s in meta.get("synonyms", [])})}
    parents = {}
    for e in graph["edges"]:
        if e["pred"] == "is_a" and "HP_" in e["sub"] and "HP_" in e["obj"]:
            parents.setdefault(hp_id(e["sub"]), []).append(hp_id(e["obj"]))
    return terms, parents


def frequency_weight(freq: str) -> float | None:
    freq = (freq or "").strip()
    if not freq:
        return UNKNOWN_FREQ
    if freq == EXCLUDED:
        return None
    if freq in FREQ_TERMS:
        return FREQ_TERMS[freq]
    m = re.fullmatch(r"(\d+)/(\d+)", freq)
    if m and int(m.group(2)) > 0:
        p = int(m.group(1)) / int(m.group(2))
    else:
        m = re.fullmatch(r"([\d.]+)%", freq)
        if not m:
            return UNKNOWN_FREQ
        p = float(m.group(1)) / 100
    if p == 0:
        return None
    return round(min(max(p, FLOOR), 0.99), 3)


def load_prevalence() -> dict:
    out = {}
    root = ET.parse(RAW / "en_product9_prev.xml").getroot()
    for d in root.iter("Disorder"):
        code = d.findtext("OrphaCode")
        best = None
        for p in d.iter("Prevalence"):
            cls = p.find("PrevalenceClass")
            name = cls.findtext("Name") if cls is not None else None
            if not name:
                continue
            ptype = p.findtext("PrevalenceType/Name") or ""
            geo = p.findtext("PrevalenceGeographic/Name") or ""
            rank = (ptype == "Point prevalence", geo == "Worldwide")
            if best is None or rank > best[0]:
                best = (rank, name)
        if code and best:
            out[f"ORPHA:{code}"] = best[1]
    return out


def main() -> None:
    terms, parents = load_hpo()
    prevalence = load_prevalence()

    names, assoc = {}, {}
    with open(RAW / "phenotype.hpoa", encoding="utf-8") as f:
        lines = (line for line in f if not line.startswith("#"))
        for row in csv.DictReader(lines, delimiter="\t"):
            did = row["database_id"]
            if not did.startswith("ORPHA:") or row["aspect"] != "P" or row["qualifier"] == "NOT":
                continue
            hid = row["hpo_id"]
            if hid not in terms:
                continue
            w = frequency_weight(row["frequency"])
            if w is None:
                continue
            names[did] = row["disease_name"]
            table = assoc.setdefault(did, {})
            table[hid] = max(w, table.get(hid, 0.0))  # several references: keep the highest stated frequency

    sk_path = ROOT / "data" / "curated" / "hpo_names_sk.json"  # Slovak names, AI-drafted (sk_reviewed False)
    names_sk = json.loads(sk_path.read_text(encoding="utf-8")) if sk_path.exists() else {}
    diseases = []
    for did in sorted(assoc, key=lambda x: int(x.split(":")[1])):
        cls = prevalence.get(did, "Unknown")
        diseases.append({"id": did, "name_en": names[did], "name_sk": names_sk.get(did, names[did]),
                         "sk_reviewed": False, "prevalence_class": cls,
                         "prevalence_estimate": PREVALENCE_ESTIMATE.get(cls),
                         "source_url": f"https://www.orpha.net/en/disease/detail/{did.split(':')[1]}"})

    by_label = {t["label_en"]: tid for tid, t in terms.items()}
    mapping, unresolved = {}, []
    for eid, label in DDXPLUS_TO_HPO_LABEL.items():
        if label in by_label:
            mapping[eid] = by_label[label]
        else:
            syn = [tid for tid, t in terms.items() if label in t["synonyms_en"]]
            if len(syn) == 1:
                mapping[eid] = syn[0]
            else:
                unresolved.append(f"{eid}:{label}")

    used = {h for t in assoc.values() for h in t} | set(mapping.values())
    keep, stack = set(), list(used)
    while stack:  # the terms plus all their ancestors, so `parent` always points inside the file
        t = stack.pop()
        if t in keep:
            continue
        keep.add(t)
        stack.extend(parents.get(t, []))
    phenotypes = [{"id": t, "label_en": terms[t]["label_en"], "synonyms_en": terms[t]["synonyms_en"],
                   "parent": (parents.get(t) or [None])[0]} for t in sorted(keep) if t in terms]

    OUT.mkdir(parents=True, exist_ok=True)
    dump = lambda name, data, compact=False: (OUT / name).write_text(
        (json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True) if compact
         else json.dumps(data, ensure_ascii=False, indent=2)) + "\n", encoding="utf-8")
    dump("diseases.json", diseases)
    dump("phenotypes.json", phenotypes, compact=True)
    dump("associations.json", assoc, compact=True)
    dump("ddxplus_to_hpo.json", dict(sorted(mapping.items(), key=lambda kv: int(kv[0].split("_")[1]))))
    dump("meta.json", {
        "hpo_version": HPO_VERSION,
        "acknowledgement": f"This service/product is using the Human Phenotype Ontology (version {HPO_VERSION}). "
                           "http://www.human-phenotype-ontology.org",
        "annotations": "phenotype.hpoa, ORPHANET rows only, aspect P, NOT rows and 'Excluded' frequencies dropped",
        "frequency_weights": {**FREQ_TERMS, "n/m or x%": "that fraction, clipped to [0.01, 0.99]",
                              "missing": UNKNOWN_FREQ},
        "prevalence_estimate": PREVALENCE_ESTIMATE,
        "licenses": "HPO: https://human-phenotype-ontology.github.io/license.html · Orphanet: CC BY 4.0",
    })
    n_assoc = sum(len(t) for t in assoc.values())
    print(f"hpo diseases {len(diseases)}, associations {n_assoc}, phenotypes {len(phenotypes)}, "
          f"ddxplus->hpo {len(mapping)}, unresolved {unresolved}")
    known = sum(1 for d in diseases if d["prevalence_estimate"] is not None)
    print(f"prevalence class known for {known} of {len(diseases)} diseases")


if __name__ == "__main__":
    main()

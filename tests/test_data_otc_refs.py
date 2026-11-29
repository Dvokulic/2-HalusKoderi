"""Checks data/curated/otc_refs.json (scripts/data_otc_refs.py): scope, sources, no doses, no brand names."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "data" / "curated" / "otc_refs.json").read_text(encoding="utf-8"))
DISEASE_IDS = {d["id"] for d in json.loads((ROOT / "data" / "model" / "diseases.json").read_text(encoding="utf-8"))}

ALLOWED_CONDITIONS = {"influenza", "urti", "viral_pharyngitis", "acute_rhinosinusitis", "allergic_sinusitis",
                      "bronchitis", "acute_laryngitis"}
ALLOWED_ATC = {"paracetamol": "N02BE01", "ibuprofen": "M01AE01", "xylometazoline": "R01AA07",
               "oxymetazoline": "R01AA05", "cetirizine": "R06AE07", "loratadine": "R06AX13"}
BRANDS = {"panadol", "paralen", "medipyrin", "paracut", "nurofen", "brufen", "ibalgin", "dolirief", "stada",
          "sandoz", "dr.max", "otrivin", "olynth", "orinox", "nasivin", "afrin", "zyrtec", "zodac", "claritine",
          "erolin", "ratiopharm", "livsane", "calpol"}
DOSE = re.compile(r"\d\s*(mg|g|ml|µg|mcg)\b", re.I)


def _user_texts():
    """Every user-facing string (everything except the registry verification sub-object)."""
    out = []

    def walk(x, key=""):
        if key == "registry":
            return
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, k)
        elif isinstance(x, list):
            for v in x:
                walk(v, key)
        elif isinstance(x, str) and not x.startswith("http"):
            out.append(x)

    walk(DATA)
    return out


def test_meta_disclaimers_both_languages():
    m = DATA["_meta"]
    for k in ("disclaimer_en", "disclaimer_sk", "not_covered_en", "not_covered_sk"):
        assert m[k].strip()
    assert "112" in m["disclaimer_en"] and "112" in m["disclaimer_sk"]
    assert m["sukl_snapshot"]["url"].startswith("https://") and m["sukl_snapshot"]["date"]


def test_conditions_exist_and_in_scope():
    assert set(DATA["conditions"]) <= ALLOWED_CONDITIONS
    for cid, c in DATA["conditions"].items():
        assert cid in DISEASE_IDS, cid
        assert c["source_url"].startswith("https://")
        assert c["purpose_en"] and c["purpose_sk"]
        for s in c["substances"]:
            assert s in DATA["substances"], (cid, s)
            assert c["substance_sources"][s].startswith("https://"), (cid, s)
        for n in c["non_drug"]:
            assert n["en"] and n["sk"] and n["source_url"].startswith("https://")


def test_substances_non_prescription_with_sources():
    assert set(DATA["substances"]) <= set(ALLOWED_ATC)
    for sid, s in DATA["substances"].items():
        assert s["atc"] == ALLOWED_ATC[sid] == s["registry"]["atc"], sid
        assert s["dispensing"] == "non_prescription" and s["dispensing_raw"] == "F"
        assert s["registry"]["dispensing_raw"] == "F" and s["registry"]["sukl_code"]
        assert s["registry"]["f_packages"] >= 1
        assert s["source_url"].startswith("https://")
        assert s["for_whom_en"] and s["for_whom_sk"] and s["for_whom_source_url"].startswith("https://")
        assert s["sk_reviewed"] is False
        assert 1 <= len(s["cautions"]) <= 3, sid
        for key in ("cautions", "not_for"):
            assert s[key], (sid, key)
            for c in s[key]:
                assert c["en"] and c["sk"] and c["source_url"].startswith("https://"), (sid, key)
        se = s["side_effects"]
        assert se["common"] and se["stop_and_seek_help"] and se["source_url"].startswith("https://")
        for c in se["common"] + se["stop_and_seek_help"]:
            assert c["en"] and c["sk"]
        assert s["leaflet_url"] is None or s["leaflet_url"].startswith("https://")
        if s["leaflet_url"] is None:
            assert s["leaflet_note_en"] and s["leaflet_note_sk"]
        assert "leaflet" in s["dosing_en"].lower() and "leták" in s["dosing_sk"].lower()


def test_no_doses_in_user_texts():
    for t in _user_texts():
        assert not DOSE.search(t), t


def test_no_brand_names_in_user_texts():
    for sid, s in DATA["substances"].items():
        assert s["name_en"].lower().startswith(sid), s["name_en"]
        assert s["name_sk"].lower()[:5] == sid[:5], s["name_sk"]
    for t in _user_texts():
        low = t.lower()
        assert not any(b in low for b in BRANDS), t


def test_no_general_otc_claim():
    for s in DATA["substances"].values():
        assert "at least one registered package" in s["dispensing_note_en"]
        assert "aspoň v jednom" in s["dispensing_note_sk"]

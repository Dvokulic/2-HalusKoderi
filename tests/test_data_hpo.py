"""Consistency of Patrik's HPO rare-disease layer (data/hpo/, scripts/data_hpo.py). Skipped until built."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

HPO = ROOT / "data" / "hpo"


@pytest.mark.skipif(not (HPO / "associations.json").exists(), reason="data/hpo not built yet")
def test_hpo_layer_is_consistent():
    import json
    load = lambda n: json.loads((HPO / n).read_text(encoding="utf-8"))
    diseases, phenotypes, assoc, mapping = (load(n) for n in
                                            ("diseases.json", "phenotypes.json", "associations.json", "ddxplus_to_hpo.json"))
    hp_ids = {p["id"] for p in phenotypes}
    assert {d["id"] for d in diseases} == set(assoc)
    assert all(d["source_url"].startswith("https://") for d in diseases)
    assert all(h in hp_ids and 0 < w < 1 for table in assoc.values() for h, w in table.items())
    assert all(p["parent"] is None or p["parent"] in hp_ids for p in phenotypes)
    assert set(mapping.values()) <= hp_ids


@pytest.mark.skipif(not (HPO / "summaries.json").exists(), reason="data/hpo/summaries.json not built yet")
def test_hpo_summaries_are_cited_and_belong_to_known_diseases():
    import json
    summaries = json.loads((HPO / "summaries.json").read_text(encoding="utf-8"))
    meta = summaries.pop("_meta")
    assert "CC BY 4.0" in meta["license"]
    ids = {d["id"] for d in json.loads((HPO / "diseases.json").read_text(encoding="utf-8"))}
    assert set(summaries) <= ids
    for s in summaries.values():
        assert s["definition_en"] and "<i>" not in s["definition_en"]
        assert s["source_url"].startswith("https://www.orpha.net/")

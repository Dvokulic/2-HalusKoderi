"""Contract checks for Patrik's data/model/*.json (PLAN.md section 5.1). Skipped until the files exist."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("data_validate", ROOT / "scripts" / "data_validate.py")
data_validate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(data_validate)

pytestmark = pytest.mark.skipif(not data_validate.model_files_exist(), reason="data/model/*.json not built yet")


def test_model_files_match_the_plan_contract():
    assert data_validate.validate() == []


def test_every_disease_has_bilingual_name_and_safe_checkback():
    for d in data_validate.load("diseases"):
        assert d["name_en"] and d["name_sk"]
        assert 1 <= d["checkback_days"] <= 7


def test_red_flags_cover_core_emergencies():
    ids = {r["id"] for r in data_validate.load("red_flags")}
    assert {"chest_pain_breathless", "stroke_face", "allergy_breathless"} <= ids


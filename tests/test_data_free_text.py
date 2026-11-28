"""Patrik's free-text keyword dictionary (data/curated/free_text_keywords.json) + its reference matcher."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PATH = ROOT / "data" / "curated" / "free_text_keywords.json"
_spec = importlib.util.spec_from_file_location("kw", ROOT / "scripts" / "data_free_text_keywords.py")
kw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kw)

pytestmark = pytest.mark.skipif(not PATH.exists(), reason="free_text_keywords.json not built yet")


@pytest.fixture(scope="module")
def data():
    return json.loads(PATH.read_text(encoding="utf-8"))


@pytest.mark.parametrize("text, expected", [
    ("Od včera mám horúčku, všetko ma bolí a som úplne bez síl.", {"E_91", "E_89", "E_144"}),
    ("Bolí ma na hrudi aj teraz, keď sedím, a mám dýchavicu.", {"E_14", "E_66"}),
    ("I have a fever and a bad cough, and it hurts when I breathe in.", {"E_91", "E_201", "E_220"}),
    ("Mam horucku a kaslem uz tri dni", {"E_91", "E_201"}),
    ("Ruky a nohy mám slabé, večer je to horšie.", {"E_84"}),
    ("Bola som v Bolívii a teraz mi búši srdce.", {"E_204", "E_155"}),
    ("Zvraciam a mám hnačku", {"E_211", "E_51"}),
])
def test_symptoms_are_found(data, text, expected):
    assert expected <= set(kw.match(text, data))


@pytest.mark.parametrize("text", [
    "Boli sme doma, mám sa dobre.",
    "I had a car crash last year, all fine now.",
    "Pijem cez slamku, teploty vonku sú nízke.",
])
def test_ordinary_sentences_trigger_nothing(data, text):
    assert kw.match(text, data) == {}


def test_negation_only_applies_to_its_own_clause(data):
    found = kw.match("Nemám horúčku, len kašlem.", data)
    assert "E_91" not in found and found.get("E_201") is True


def test_every_entry_is_valid(data):
    assert kw.validate(data) == []

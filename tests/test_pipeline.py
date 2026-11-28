"""Testy bežia v MOCK režime (bez API kľúča):  python -m pytest"""

import json
import os
from pathlib import Path

import pytest

from konzilium.llm import LLM, parse_json
from konzilium.pipeline import _uvod, baseline, konzilium, pripady


@pytest.fixture
def mock_llm(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "")
    return LLM()


def test_pripady_su_platne():
    ps = pripady()
    assert len(ps) >= 3
    for p in ps:
        assert {"id", "nazov", "symptomy", "zdroje", "pravda"} <= p.keys()
        assert p["pravda"]["kluc_slova"], p["id"]
        ids = [z["id"] for z in p["zdroje"]]
        assert len(ids) == len(set(ids)), f"duplicitné id zdroja v {p['id']}"


def test_pravda_sa_neposiela_agentom():
    for p in pripady():
        assert p["pravda"]["pricina"] not in _uvod(p)
        for z in p["zdroje"]:
            assert z["obsah"] not in _uvod(p), "obsah zdroja nemá byť v úvode"


def test_konzilium_mock(mock_llm):
    udalosti = []
    r = konzilium(pripady()[0], mock_llm, lambda k, d: udalosti.append(k))
    assert r["verdikt"]["pricina"]
    assert udalosti[0] == "diagnostik" and udalosti[-1] == "rozhodca"
    assert "skeptik" in udalosti


def test_baseline_mock(mock_llm):
    assert baseline(pripady()[0], mock_llm)["pricina"]


@pytest.mark.parametrize("text", [
    '{"a": 1}',
    'Tu je odpoveď:\n```json\n{"a": 1}\n```',
    '<think>{"b":2} premýšľam</think>{"a": 1}',
    '{"a": "zátvorka } v texte"} a niečo za tým',
])
def test_parse_json(text):
    assert parse_json(text)["a"] in (1, "zátvorka } v texte")

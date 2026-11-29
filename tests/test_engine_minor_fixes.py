from engine import hpo, model_data
from engine.model_data import ModelData


class _LLM:
    def __init__(self, fail_first):
        self.mock = False
        self.calls = 0
        self.fail_first = fail_first

    def chat(self, *_a, **_k):
        self.calls += 1
        if self.fail_first and self.calls == 1:
            raise RuntimeError("down")
        return "AI summary."


def test_ai_summary_failure_is_not_cached(monkeypatch):
    llm = _LLM(fail_first=True)
    monkeypatch.setattr(hpo, "_get_llm", lambda: llm)
    hpo._ai_summary.cache_clear()
    args = ("D1", "Def one. More.", "en", "https://x")
    assert hpo._ai_summary(*args)["text"] == "Def one."
    assert hpo._ai_summary(*args)["text"] == "AI summary."
    assert hpo._ai_summary(*args)["text"] == "AI summary."
    assert llm.calls == 2  # retried after failure, then cached
    hpo._ai_summary.cache_clear()


def test_hpo_rare_watch_can_skip_ai_summary(monkeypatch):
    from tests.test_hpo import _tiny_hpo
    monkeypatch.setattr(hpo, "load_hpo", lambda: _tiny_hpo(with_summary=True))
    result = hpo.hpo_rare_watch({"E_91": True, "E_55": True}, "en", include_ai_summary=False)
    assert result and result[0]["ai_summary"] is None


def test_model_data_lookups_are_cached_and_frozen_equality_holds():
    m = ModelData([{"id": "d"}], [{"id": "e"}], {}, [], source="x")
    assert m.evidences_by_id is m.evidences_by_id
    assert m.diseases_by_id is m.diseases_by_id
    assert m.diseases_by_id == {"d": {"id": "d"}}
    assert m == ModelData([{"id": "d"}], [{"id": "e"}], {}, [], source="x")
    assert model_data.FALLBACK.evidences_by_id

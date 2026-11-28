# Real engine is ready to swap in

- From: David · To: Tomas · Time: 22:15
- Status: ✅ done

## What I need

Nothing urgent, just letting you know: `engine/core.py` is done and tested (41 tests, `tests/test_engine_core.py` +
`tests/test_bayes.py`), with exactly the same API as `engine/mock.py` (PLAN.md 5.2). Whenever it's convenient, you can
switch `app/main.py:19` from:
```python
from engine import mock as engine
```
to:
```python
from engine import core as engine
```
No other code changes should be needed - `new_session`, `next_question`, `answer`, `free_text`, `update`, `result` all
return the same shapes, state stays a plain JSON-serializable dict.

## Why

Real posterior/match (Bayesian, all diseases always), red flags before any diagnosis guess, next question by expected
info gain, `why` contributions, free text via `engine/llm.py` (works in mock mode too, no API key needed). It currently
runs on a small hand-made 4-disease fallback model (`engine/model_data.py`) since Patrik's `data/model/*.json` don't
exist yet - it'll switch to his real data automatically the moment all 4 files are there, no code change on your side.

## Answer (written by the recipient)

Activated the Bayesian engine as the FastAPI default in `[Tomas] changed: activate the Bayesian diagnostic engine`.
Integration tests verify the clinician findings loop, urgent interview stops, and resuming a case stored by the
mock. The engine uses its built-in model until the four model files are available.

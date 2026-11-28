---
name: eval-a-perun
description: Hooking the game up to the models on Perun (OpenAI-compatible API), the hra/server.py backend, running python -m hra.eval and hra.autopilot, the leaderboard and stats, numbers for the pitch and Devpost. Use for API issues, timeouts, invalid JSON, backend changes, or measuring accuracy. Role A (David).
---

# Perun, backend and numbers

## Setup
1. Platform details (start.telit-hackathon2026.com, or #ai-help on Slack): base URL (usually ends in `/v1`), API key, model names.
2. `.env` (never commit, the repo is public): `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`.
3. Verify:
   ```python
   from hra.llm import LLM; l = LLM(); print(l.mock, l.chat("test", "Reply OK.", "ping"))
   ```
4. List of models: `from openai import OpenAI; [m.id for m in OpenAI(base_url=..., api_key=...).models.list()]`.
   Pick the 2-3 best ones and set `MODEL_SUPER`, `MODEL_TIM`... as needed.
5. Check in the game: a free-text question at the clinic and a consultation in the meeting room must both
   answer via the model, not the mock (`/api/info` -> `"mock": false`).

## Numbers for the pitch
- `python -m hra.autopilot`: AI rival and optimum for all patients (needed after every new patient).
- `python -m hra.eval --behy 3`: AI rival accuracy (average of 3 runs), steps vs. optimum, false leads
  + player stats. Saved to `vysledky/eval-*.json`.
- Player stats: `vysledky/hraci.jsonl` (written by the server). Key numbers: % of players who fell for the
  false lead, players with team vs. without team, AI rival.
- For other players: `uvicorn hra.server:app --host 0.0.0.0 --port 8000`, address is `http://<IP>:8000` (or via Tailscale).

## Robustness
- On a model error, `hra/ai.py` falls back to a mock answer, so the game must never crash. Check this.
- Invalid JSON: `llm.json` retries once. If it fails often, extend `parse_json` and add a test.

## Devpost (David's responsibility)
- Submission name: `2 - HalušKóderi`. GitHub link: https://github.com/Dvokulic/2-HalusKoderi
- Description: problem -> game -> AI team of doctors -> rival -> eval numbers, screenshots, later a video.

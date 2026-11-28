# Plan: HalušKóderi Hospital (TELIT Hackathon 2026, Challenge #2 Dr. House)

**What we're building:** a point-and-click game where you're a doctor looking for the hidden cause of a
patient's problem (human, server, switchboard...) with a team of AI doctors, against a rival AI hospital.
Full game design: **[`HRA.md`](HRA.md)**. Who does what: **[`TIM.md`](TIM.md)**.

## Architecture
```
data/pacienti/*.json   patients: chart, questions (some lies), exams (€, min), optimal approach,
                       rival's path, truth (the AI patient, team and rival NEVER see it)
hra/llm.py             OpenAI-compatible API (Perun) + mock mode without a key
hra/pripady.py         loads patients, builds the public view for the player, prices and times
hra/ai.py              AI patient (free-text questions), team of doctors (3 consultation levels), diagnosis judge
hra/autopilot.py       AI rival (solves blind, step by step) + AI optimal approach (+ verification)
hra/skore.py           scoring
hra/server.py          FastAPI backend + leaderboard + stats
hra/eval.py            AI rival accuracy across all patients (35% of judging)
web/                   the game: index.html, hra.js, styl.css
tests/                 pytest (runs in mock mode)
```

## Running it
```
pip install -r requirements.txt
uvicorn hra.server:app --reload --port 8000      -> http://localhost:8000
python -m hra.autopilot                          -> recomputes the rival and optimum (needs .env with Perun)
python -m hra.eval                               -> numbers for the pitch
python -m pytest
```
For others at the hackathon: `uvicorn hra.server:app --host 0.0.0.0 --port 8000` -> `http://<your-IP>:8000`.

## Timeline
- [x] 14:30 playable game skeleton (3 patients, mock mode)
- [x] **15:30** Perun in `.env`, AI patient and team answer via the model
- [x] **16:30** `python -m hra.autopilot` recomputes the rival and optimum for all patients, first numbers from `hra.eval`
- [x] **17:00 first Devpost submission**: `2 - HalušKóderi`, description, repo link, screenshots
- [ ] evening: +4 patients from the brief + real-world electrical cases, character art, QR code, others playing
- [ ] night: tune prompts based on the eval, no-team mode, worsening patient condition
- [ ] morning: pitch (3 min) = a judge plays one patient live + humans-vs-AI numbers
- [ ] **Sunday 12:00 final submission**

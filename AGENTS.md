# Rules for AI agents in this repository

Project: **HalušKóderi – Akinator-style virtual doctor** for Challenge #2 "Dr. House" (hackathon, deadline Sunday 12:00).
The old game was removed at 21:30 (it stays in git history; don't bring it back).
Before working, read **`PLAN.md`** (what we build, contracts, timeline) and **`TIM.md`** (who does what, in Slovak and English).

**Language rule:** code, comments, commit messages and docs are in **English**.
**The app is bilingual (Slovak + English):** every user-facing text has `_sk` and `_en` variants, UI strings go through
`web/shared/i18n.js`, the engine returns texts in the session's `lang` (PLAN.md section 2.1). Default language: Slovak.

## Skills
`engine` (David), `data-ddxplus` (Patrik), `app-backend` (Tomáš), `doctor-ui` (Martin), `odovzdanie` (everyone).
Codex has them in `.agents/skills/`, Claude in `.claude/skills/`. If a task fits a skill, follow it.
Skills are edited only in `.agents/skills/`. Then run `python scripts/sync_skills.py`.

## Stack
- Python 3.11+, FastAPI, SQLite (stdlib `sqlite3`), dependencies in `requirements.txt`. Frontend: plain HTML, CSS and JS in `web/`, no build step.
- LLM: OpenAI-compatible API on Perun via `engine/llm.py` only. Never call the API directly anywhere else.
- Without `LLM_API_KEY`, `llm.mock == True` and everything must still work.
- Until the real engine exists, the app uses `engine/mock.py` (same API as PLAN.md 5.2).

## Commands
- App: `uvicorn app.main:app --reload --port 8000` -> http://localhost:8000 (once Tomáš creates it)
- Tests: `python -m pytest` (must pass before every commit)
- Eval: `python -m eval.run` (once David creates it)

## Medical safety (non-negotiable)
- Red flags are checked before any diagnosis guess → "call 112 / emergency".
- Probabilities, next question and triage are computed by the algorithm from data, never invented by the LLM.
  The LLM only maps free text to known evidence ids and phrases questions/summaries.
- Every medical claim shown to users has a `source_url`. Never say "100 %". Show the disclaimer:
  "Educational prototype, not a medical device. A doctor decides." / "Edukačný prototyp, nie zdravotnícka pomôcka. Rozhoduje lekár."
- Only fake test accounts and synthetic patients. No real health data. The repo is PUBLIC.

## You do git, not the human (automatically)
- **At the start of every task**, run `git pull --rebase` yourself.
- **After finishing every task or chunk of work (at most every ~20-30 minutes)**, on your own, follow the `odovzdanie`
  skill: tests -> commit -> `git pull --rebase` -> tests -> `git push`.
- **Commit messages in English:** `[Name] type: what changed` (type: added / fixed / changed / art / text / docs),
  e.g. `[Tomas] added: login and register endpoints with hashed passwords`. Never "update", "fix", "wip", or numbers.
- On a conflict follow the `odovzdanie` skill. Never `--force`, never `reset --hard`.
- If `git push` fails due to network or permissions, tell the human in one sentence.

## Requests between team members
Need a change in someone else's file? Don't make it yourself. Follow `ziadosti/README.md`:
- At the start of a task, after `git pull --rebase`, check `ziadosti/*-pre-<my-name>-*.md` with status 🆕 or 🔄
  (ignore `ziadosti/archive/` – those are from the old game), tell the human what the others need, and ask whether to do it now.
- Create a request for the file's owner instead of editing it (`ziadosti/<HHMM>-<from>-pre-<to>-<short-name>.md`).
- After handling a request: Status ✅ and the Answer (what, and in which commit).

## Rules
- Everyone works directly on `main`. Change only the files of your role per `TIM.md` / PLAN.md section 4.
- Contracts in PLAN.md section 5 (data files, engine API, HTTP API): change them only with a request + update PLAN.md in the same commit.
- No secrets in code or in git (keys belong in `.env`). Never print `.env` contents.
- Don't commit the full DDXPlus data (`data/ddxplus/raw/` is ignored), databases (`*.db`) or `.env`.
- Small, understandable changes. Don't refactor unrelated code.

# Rules for AI agents in this repository

Project: **HalušKóderi Hospital**, a point-and-click game for Challenge #2 "Dr. House" (hackathon, deadline Sunday 12:00).
Before working, read `TIM.md` (who does what, interfaces), `HRA-2D.md` (the 2D game we're building), `HRA.md` (mechanics and scoring), and `PLAN.md` (architecture).

**As of 2026-11-28 ~16:45, everything new is in ENGLISH** (team decision, for international judging):
commit messages, code, comments, docs, AND player-facing text and AI character prompts (see the
point further down in "Rules"). Old Slovak files/commits are not translated retroactively all at
once, they're just gradually replaced as work continues on each file.

## Skills
`ladenie-agenta` and `eval-a-perun` (A David: AI, backend, Perun, numbers), `novy-pripad` (B Patrik: patients and text), `demo-ui` (C Tomas: game engine), `grafika-mapa` (D Martin: art and map), `odovzdanie` (everyone).
Codex has them in `.agents/skills/`, Claude in `.claude/skills/`. If a task fits a skill, follow it.
Skills are edited only in `.agents/skills/`. Then run `python scripts/sync_skills.py`.

## Stack
- Python 3.11+, FastAPI, dependencies in `requirements.txt`. Frontend: plain HTML, CSS and JS in `web/`, no build step.
- LLM: OpenAI-compatible API on Perun via `hra/llm.py`. Never call the API directly anywhere else.
- Without `LLM_API_KEY`, `llm.mock == True` and the game must still work (fallback logic in `hra/ai.py`).

## Commands
- Game: `uvicorn hra.server:app --reload --port 8000` -> http://localhost:8000
- Tests: `python -m pytest` (must pass before every commit)
- Rival and optimum: `python -m hra.autopilot` · accuracy: `python -m hra.eval`

## You do git, not the human (automatically)
The team doesn't want to do git by hand. So:
- **At the start of every task**, run `git pull --rebase` yourself, to get everyone else's latest changes.
- **After finishing every task or chunk of work (at most every ~20-30 minutes)**, on your own, without asking, follow
  the `odovzdanie` skill's steps: tests -> commit -> `git pull --rebase` -> tests -> `git push`.
- **The commit message must make sense, in English:** `[Name] type: what changed` (type: added / fixed / changed / art / text / docs),
  e.g. `[Tomas] added: WASD movement and wall collisions`. Never "update", "fix", "wip", or plain numbers. Details are in the `odovzdanie` skill.
- On a conflict, follow the `odovzdanie` skill: resolve it in your own file, keep both changes in someone else's file,
  or ask the human. Never `--force`, never `reset --hard`.
- If `git push` fails due to network or permissions, tell the human in one sentence (e.g. "click Sync Changes" or "allow network access").

## Requests between team members
Need a change in someone else's file? Don't make it yourself. Follow `ziadosti/README.md`:
- At the start of a task, after `git pull --rebase`, check `ziadosti/*-pre-<my-name>-*.md` with status 🆕 or 🔄,
  tell the human what the others need from them, and ask whether to do it now.
- Don't change someone else's file. Create a request for its owner (`ziadosti/<HHMM>-<from>-pre-<to>-<short-name>.md`) and tell the human.
- After handling a request addressed to you: change its Status to ✅ and write the Answer (what, and in which commit).
- Commit messages: `[Name] request: for Tomas - ...` or `[Name] request: done - ...` (the request text itself is in English, new ziadosti/*.md files in English).

## Rules
- Everyone works directly on `main` (no branches). Change only the files for your role per `TIM.md`. Don't change someone else's files without an explicit request.
- Tests must pass before every commit (`python -m pytest`). Use the `odovzdanie` skill to save work.
- `p["pravda"]` must NEVER reach the AI patient's, team's, or rival's prompt, nor the player's public view (tests check this). Exception: `navrhni_optimum` (the case author) and the diagnosis judge.
- A change to the patient format or the API = update `TIM.md` (Interfaces) in the same commit and tell the team.
- Player-facing text and prompts are in English (changed 2026-11-28 ~16:45, originally Slovak).
- No secrets in code or in git (keys belong in `.env`). The repo is PUBLIC.
- Small, understandable changes. Don't refactor unrelated code.

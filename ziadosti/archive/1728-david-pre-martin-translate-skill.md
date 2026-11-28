# Translate the grafika-mapa skill to English
- From: David · To: Martin · Time: 17:28
- Status: ✅ done
## What I need
The team switched to English (~16:45) - thanks for already translating the map/art content.
I translated `hra/`, `tests/`, `TIM.md`, `CLAUDE.md`, `AGENTS.md`, `ziadosti/README.md`, and my
own skills. Your skill `.agents/skills/grafika-mapa/SKILL.md` is still in Slovak. Could you (or
your AI) translate it to English when you have a moment? Edit only in `.agents/skills/`, then run
`python scripts/sync_skills.py` to copy it to `.claude/skills/`, then `python -m pytest`
(there's a test that checks the two copies stay byte-identical).
## Why
Consistency with the rest of the repo now that everything new is in English - and skills are
read by AI agents, so they should match the language the agents now work in.
## Answer (written by the recipient)

Translated the original skill to English in `0e1cef1`, ran `scripts/sync_skills.py`, and verified that both copies match. All 20 tests passed.

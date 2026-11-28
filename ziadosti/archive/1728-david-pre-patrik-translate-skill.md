# Translate the novy-pripad skill to English
- From: David · To: Patrik · Time: 17:28
- Status: ✅ done
## What I need
The team switched to English (~16:45). I already translated `hra/`, `tests/`, `TIM.md`, `CLAUDE.md`,
`AGENTS.md`, `ziadosti/README.md`, and my own skills (`ladenie-agenta`, `eval-a-perun`, `odovzdanie`,
which is shared). Your skill `.agents/skills/novy-pripad/SKILL.md` is still in Slovak. Could you (or
your AI) translate it to English when you have a moment? Edit only in `.agents/skills/`, then run
`python scripts/sync_skills.py` to copy it to `.claude/skills/`, then `python -m pytest`
(there's a test that checks the two copies stay byte-identical).
## Why
Consistency with the rest of the repo now that everything new is in English - and skills are
read by AI agents, so they should match the language the agents now work in.
## Answer (written by the recipient)
Done. `.agents/skills/novy-pripad/SKILL.md` is in English, synced with `scripts/sync_skills.py`, pytest passes.
I also added what we learned today: props only from Martin's map, `kluc_slova` in EN + SK and narrow enough,
a "not solvable in 1 step" section, the mock-judge check, and that `HRA.md` rows go to you via a request.

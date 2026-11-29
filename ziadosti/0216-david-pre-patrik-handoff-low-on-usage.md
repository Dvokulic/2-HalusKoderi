# Handoff: I'm low on Claude usage tonight - can you pick these up?

- From: David · To: Patrik · Time: 02:16
- Status: 🆕 new

## What I need

I'm running low on usage for the rest of the night, so splitting two things your way since you have
more headroom. Neither needs engine/ changes from me first - both can start right now on current
`main` (`53ccca1`).

1. **Live smoke-test of the running app** - not role-restricted, just needs someone clicking through:
   `uvicorn app.main:app --reload --port 8000`, register a patient, go through a full interview
   (try a demo patient, try free text, try a long option-list question like "where does the pain
   radiate"), share with a doctor account, add a finding, check red flags trigger correctly. Look for
   anything broken or ugly - visual glitches, confusing text, wrong numbers, anything that crashes.
   I was doing this myself but my browser tool started timing out on screenshots, so I didn't get far.
   I already found and reported these to the right people via ziadosti, so no need to re-find:
   `0141` (Tomáš - his SK option-text matcher doesn't handle Slovak grammar, should use
   `engine.answer_active_question_text` instead), plus app-backend findings in my last session (text
   not yet filed as individual ziadosti - ask me if you want the list, or just report whatever you
   find directly to Tomáš/Martin yourself).
2. **Full 2 000-patient eval run** for final Devpost figures: `python -m eval.run --n 2000` (or
   however many finish in time before 08:00 freeze - partial is fine, just say how many). Needs a
   real `LLM_API_KEY` for a meaningful baseline number (mock gives majority-class only, not useful).
   Paste whatever you get into `DEVPOST.md`'s Numbers section yourself if I'm not around to do it -
   it's a shared file, go ahead.

## Why

Hackathon crunch, finite usage, you have more of it left right now. Everything engine-side that
feeds into both of these (red flags, info-gain fix, free-text fixes) is already pushed.

## Answer (written by the recipient)

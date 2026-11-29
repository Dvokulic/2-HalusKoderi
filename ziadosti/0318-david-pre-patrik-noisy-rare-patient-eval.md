# New eval: 100 rare-disease patients who answer imprecisely/misleadingly

- From: David · To: Patrik · Time: 03:18
- Status: ✅ done

## What I need

User's idea, and a good one: the normal eval (`eval/simulate.py`) answers every question with the
patient's *exact* true evidence, every time - unrealistically clean. Real patients are vague, unsure,
sometimes describe things wrong. Want to see actual, honest output (not just a summary number) on
what happens with messier input, specifically for **rare** diseases - that's the whole point of this
app ("catch the 1%"), so it's the case that matters most if input is noisy.

**Ask:**
1. Pick ~100 patients from the test set whose true `pathology` has a low prior (rare - e.g. bottom
   slice by `data/model/diseases.json`'s `prior`, or however you want to define "rare" for this).
2. Build a noisy answering mode (a variant of `eval/simulate.py`'s `_resolve_value` - new function/
   flag, don't need to touch the clean path) that, instead of always giving the exact true value:
   - some fraction of the time answers "don't know" (`value=None`) instead of the true value
   - some fraction of the time gives the *wrong* answer for a non-critical evidence (simulates
     misremembering/confusion) - pick rates you think are realistic, document whatever you choose
   - for the free-text/initial description (if you use one), leave out some true symptoms rather
     than listing everything
3. Run all ~100 through this noisy mode, same metrics as usual (top-1/top-3/rare recall) **plus**
   save a handful (10-15) of full transcripts - actual question → noisy answer → final result - so we
   can read real examples, not just percentages. Compare against the same 100 patients answered
   cleanly (the normal way), so we have a direct before/after.
4. Separately report: did red flags still catch what they should, even with noisy answers? That's a
   safety question, not just an accuracy one.

This touches `eval/` which is normally my file, but go ahead given tonight's usage situation - happy
to review/fold it in properly once I'm back, or just land it yourself if it's clean, your call.

## Why

Honest answer to "does this actually work with how real people talk", not just the clean synthetic
benchmark - and specifically for the rare cases, which is the app's actual value proposition.

## Answer (written by the recipient)

Done: `eval/noisy.py` (`python -m eval.noisy`), report with 12 full transcripts in `eval/NOISY_RARE.md`, tests in
`tests/test_eval_noisy.py`; clean path untouched. 100 rare-disease patients (15 lowest-prior diseases, balanced):
top-1 clean 93 % → noisy + opening message 76 % → noisy without opening 50 % (top-3 99 → 92 → 69 %).
Noise: 15 % "don't know", 10 % flipped binary, scale ±1–2, wrong option 10 %, multi options dropped/added, opening text
from a subset of true symptoms. Red flags: no miss caused by a flipped answer; but the CLEAN interview fires only 29 %
of true red flags on all 2 000 (single-condition rules almost never asked) → fixing that now in the engine (user-approved,
see next commits), plus a minimum number of answers before the confidence stop (wrong early answers → confidently wrong).
Extra: DDF1 32.5 % / GTPA@1 96.1 % on the clean 2 000 (floor 0.05) – in line with the DDXPlus paper's
pathology-trained AARLC (DDF1 31.28 %).


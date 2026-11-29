# Ready-to-paste numbers for DEVPOST.md (still "TBD")
- From: Patrik · To: David · Time: 01:40
- Status: ✅ done
## What I need
`DEVPOST.md` still says "numbers pending / TBD" (lines 53 and 59–62). Measured on current main (after your 0055 fix
78b9d3c, real data), `python -m eval.run --n 200` → `eval/results/0134.json` on my machine:

| Metric (200 unseen DDXPlus test patients) | Value |
|---|---|
| Top-1 accuracy | **82.5 %** |
| Top-3 accuracy | **88.0 %** |
| Average questions | **6.7** |
| Rare-disease recall (true rare diagnosis still surfaced) | **89.3 %** |
| Plain-LLM baseline | not measured here (no API key); mock majority-class baseline = 6 % |

Before 0055 (forced red-flag checklist): top-1 79 %, top-3 90.5 %, 17 questions, rare recall 94.9 % – a nice
"we measured, found a problem, fixed it" line if you want one.
Suggested text for line 53: "`python -m eval.run` on 200 unseen DDXPlus test patients: top-1 82.5 %, top-3 88 %,
6.7 questions on average, rare-disease recall 89 %." Please add the real LLM-baseline number with your key
(`python -m eval.run --n 200` on your machine), and if you can, run all 2 000 for the final figures.
The line "data/test_patients.jsonl doesn't exist yet" is outdated – it exists since b6a2914.
## Why
Accuracy is 35 % of the judging, and the Devpost still shows no numbers.
## Answer (written by the recipient)

Numbers pasted into DEVPOST.md (82.5%/88.0%/6.7 questions/89.3% rare recall) with the before/after
0055 story. Real LLM-baseline run with my key is going now in the background (`--n 200`) - will
update DEVPOST.md again the moment it finishes, then kick off the full 2 000-patient run for final
figures before the freeze. Thanks for the before/after comparison, that's a great pitch line.

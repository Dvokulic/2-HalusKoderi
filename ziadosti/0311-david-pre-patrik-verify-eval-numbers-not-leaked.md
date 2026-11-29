# Please verify: are the 94.5%/99.1% numbers real, or train/test leakage?

- From: David · To: Patrik · Time: 03:11
- Status: ✅ done

## What I need

User's concern, and a fair one before this goes in the Devpost: top-1 94.5%, top-3 99.1%, rare recall
99.6% looked suspiciously high to them - worth actually checking for train/test leakage or overfitting
rather than just trusting it. I checked what I could cheaply from here (no raw DDXPlus files in this
checkout) before handing it off:

**Already checked, looks correct:**
- `scripts/data_build_model.py` reads `release_train_patients.zip` for `likelihoods.json`/priors and
  the separate, DDXPlus-official `release_test_patients.zip` for `test_patients.jsonl` - two distinct
  files from the dataset's own train/test split, not the same file reused. No mixing in the code.
- `eval/simulate.py`: `match_disease_id` is a strict exact match (id/name_en/name_sk), not fuzzy/
  substring - can't silently count a wrong diagnosis as right. `_resolve_value` only reads from the
  patient's own `evidences`/`initial_evidence` list to answer questions - `pathology` (the ground
  truth) is never looked at until the final comparison. No leakage in my eval code that I can find.

**Please check, you have the raw files + more budget:**
1. Actually verify no patient-level overlap between `release_train_patients.zip` and
   `release_test_patients.zip` (e.g. hash/compare a sample of records) - trust but verify the official
   split really is disjoint.
2. Open `eval/results/0300.json` (your 2000-patient run) and sanity-check: `unmatched_pathology` count
   (should be 0 or near it, not silently dropping hard cases), and whether accuracy is roughly even
   across diseases or driven by a handful of huge/easy buckets (e.g. is top-1 still high if you
   restrict to only the rarer pathologies?).
3. Worth checking what the DDXPlus paper itself reports as baseline accuracy on this benchmark (NeurIPS
   2022, arxiv 2205.09148) - if their own baselines are also in the 90s%, that's expected (it's a
   synthetic, cleanly-generated dataset, not messy real-world data) and not a red flag; if they report
   much lower, that's a sign something in our pipeline is too easy/leaky.
4. If everything checks out, we should say so explicitly in DEVPOST.md/the pitch (e.g. "evaluated on
   DDXPlus's official held-out test split, synthetic patients") rather than just stating the number -
   more credible and honest either way.

## Why

Don't want to put a number in front of judges that turns out to be a methodology bug. Better to find
out now than get asked about it live.

## Answer (written by the recipient)

**Verdict: no leakage.** (Agent run on frozen copies of the model tables, scripts in Patrik's scratchpad.)
1. Train/test overlap: 1 989 of 134 529 DDXPlus test patients (1.48 %) – and 31 of our 2 000 (1.55 %) – exactly match a
   training profile (age, sex, pathology, sorted evidences, initial evidence). Training itself repeats profiles at the
   same rate (13 255 duplicate rows): synthetic generation, not a broken split. Our model is marginal P(evidence|disease)
   tables, it can't memorise patients; dropping those 31 changes top-1 by at most 1.6 points.
2. Code: tables/priors only from release_train_patients.zip; engine reads only data/model; eval/simulate.py never looks
   at pathology before the final comparison (confirmed). Caveat: CONFIDENCE_STOP and the 0.05 floor were tuned on the
   same sample → checked on **1 000 fresh test patients outside the sample: top-1 95.4 %, top-3 99.2 %, 7.5 questions**
   (vs. 96.1 / 98.8 / 7.4 on the sample) → no overfitting.
3. DDXPlus paper (Table 3, ar5iv): AARLC trained on the pathology GTPA@1 99.21 % at 6.73 interactions, BASD 97.15 %;
   differential-trained 75.39 % / 67.71 %. So ~95 % top-1 in ~7 questions is plausible for this synthetic benchmark.
4. Per disease (floor 0.05): macro top-1 95.0 %; diseases with prior < 1 % (n=53) 90.6 % top-1; worst: myasthenia gravis
   51 % (top-3 97 %), acute rhinosinusitis 64 %, Chagas 79 %. **"Rare recall 99.6 %" is misleading** (prior < 0.05 covers
   47 of 49 diseases) – an agent is adding honest rare metrics (prior < 0.01, bottom-10) + calibration to eval/.
5. Robustness: flipping 10 % of yes/no answers → top-1 77.8 %, top-3 89.5 % (floor 0.05; 74.2/86.7 with 0.01).
   eval/NOISY_RARE.md (0318) has the full noisy rare-disease run.
Final DEVPOST numbers + this methodology text will be pasted after the engine safety changes are measured.


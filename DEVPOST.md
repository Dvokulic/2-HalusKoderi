# HalušKóderi — Devpost draft (owner: David, update before 11:00 freeze)

Submission name: `2 - HalušKóderi` · Challenge #2 "Dr. House" · TELIT Hackathon 2026

Status markers below: ✅ done and verifiable in the repo today · 🔲 pending (needs Patrik's real
DDXPlus data, or a teammate's still-in-progress piece) · placeholders are flagged, never invented
numbers.

## Tagline (1 sentence)
A virtual doctor that interviews patients like Akinator, always weighs common *and* rare diseases
together, and explains every number it shows.

## Problem (≈20s)
Doctors are overloaded, patients are embarrassed to ask "dumb" questions, and rare diseases get
missed because both humans and most AI tools anchor on the common case. We wanted an assistant that
never drops the 1% case from the table, triages honestly, and always shows its work.

## What it does
1. Patient registers, chats one question at a time (yes/no/options/free text) - Akinator-style.
2. Behind the chat, a Bayesian engine keeps a live posterior over **every** known disease, common
   and rare, picks the next question by expected information gain, and checks red flags before any
   diagnosis guess (chest pain + shortness of breath → "call 112", no guessing).
3. Result: triage (home/doctor/emergency/112), top differential with **probability** (includes
   prevalence) and **match** (symptom fit alone, ignoring prevalence - this is how a rare disease
   stays visible even at low probability), a "Why?" breakdown per evidence, check-back timing, advice
   with sources.
4. Patient can say "something changed" any time; a doctor can open a shared case by code, see the
   same differential plus a rare-disease watch list, add findings (lab results, exam), and watch the
   model recompute live.
5. Disclaimer always shown: "Educational prototype, not a medical device. A doctor decides."

## Live demo script (≈90s)
Patient chat (common case, triage=home) → "something changed" → share code → doctor adds one finding
→ a rare disease that was quietly sitting in the "rare watch" list climbs into the top differential,
with its own "Why?" and source. Demo patients and the full app flow exist now - 🔲 still need to
record the actual video/rehearse the pitch.

## How it works (≈30s, technical judges)
- **The algorithm computes, the LLM only talks.** Posterior, `match`, next question and triage are
  pure math over DDXPlus-derived tables (`engine/bayes.py`); the LLM (hosted on Perun, via
  `engine/llm.py` only) does two things: map free text to known evidence ids (JSON-constrained, never
  invents an id), and phrase questions/summaries - never a medical claim that isn't already in the
  computed result.
- Every number has a source (`source_url`) and the UI never says "100%".
- Bilingual throughout (Slovak default + English), same engine, same data, just a different `lang`.
- Works end-to-end even with `LLM_API_KEY` unset (deterministic fallbacks) and even before Patrik's
  DDXPlus tables exist (a small hand-made fallback model), so the team was never blocked waiting on
  either.

## Judging criteria → what we show
| Criterion | What we point at |
|---|---|
| Accuracy (35%) | ✅ 2 000 held-out DDXPlus test patients: top-1 96.6%, top-3 99.0%, rare (<1 %) 96.2%, plain LLM 70.5%; noisy patients 74% / 91% (see Numbers). |
| Bias & hypotheses (25%) | ✅ live differential recomputes on every answer; rare diseases are always in the posterior, never added as an afterthought; the patient's own guess never anchors the model (it isn't even an input). |
| Explainability (20%) | ✅ "Why?" per evidence (log-likelihood contribution vs. the population average) on every disease shown, plus `source_url`; doctor report shows the same breakdown. |
| Prototype (20%) | ✅ accounts, history, check-back, share-by-code, doctor findings loop all implemented (`app/`, `web/patient/`, `web/doctor/`). |

## Numbers
**Methodology.** We evaluate on patients drawn from DDXPlus's official held-out **test** split (synthetic patients);
our model is built only from the training split. Only 1.5 % of test profiles coincide with a training profile by
chance – the same rate at which training profiles repeat among themselves – and our model is a set of marginal
P(symptom | disease) tables, so it cannot memorise patients. A simulated patient answers the engine's questions from its
recorded DDXPlus symptoms; the true diagnosis is only used for the final comparison. Details: `ziadosti/0311-*`.

`python -m eval.run --n 2000` on **2 000 test patients** (`main` at 06:10, `eval/results/0611.json`):
- Top-1 / top-3 accuracy: **96.6% / 99.0%** (on 1 000 further unseen test patients: 95.4% / 99.2%)
- Rare diseases (prior < 1 %, n=53): **96.2%** top-1 · the 10 rarest diseases present (n=172): **90.1%** top-1 / **97.1%** top-3
- Calibration: expected calibration error **0.05**; when the engine says >= 90 % it is right **99.9 %** of the time (n=1 497)
- Average questions: **10.7** (includes a safety sweep that asks plausible red-flag questions before stopping)
- Red flags: of test patients whose symptoms satisfy a red-flag rule, the interview fires it for **93 %** (was 29 %
  before the safety sweep, `eval/NOISY_RARE.md`)
- vs. plain-LLM baseline (same disease list, no math, no red flags), first 200 patients: **70.5%** top-1 vs. our **96.5%**
- In line with the DDXPlus paper's own pathology-trained agents (AARLC 99.2 % / BASD 97.2 % top-1, Table 3); the
  stricter differential metric DDF1 is ~33 % for us vs. 31.3 % for AARLC trained the same way.

**Honest limits (noisy patients, `eval/NOISY_RARE.md`).** These numbers assume perfectly answered questions on clean
synthetic data. On 100 rare-disease patients who answer imprecisely (15 % "don't know", 10 % wrong yes/no, shifted
scales, a partial opening message): top-1 **74 %**, top-3 **91 %**, red flag still fired for **82 %** – and without the
opening "what brings you here?" message top-1 drops to 51 %, which is why the app starts with free text.

Found-and-fixed story (good pitch material), always on the same first 200 patients:
- a red-flag follow-up rule was mis-triggering on every patient (ziadosti/0055): **17 questions**, top-1 **79%**
- after that fix: **6.7 questions**, top-1 **82.5%**
- after fixing question choice for 100-option questions ("where is the pain?"), normalising the categorical tables and
  a softer 5 % probability floor (one answer can no longer decide alone): top-1 **96 %**
- a noisy-patient test then showed red flags were rarely asked → safety sweep: red flags fired 29 % → 93 %, accuracy kept

## Tech stack
Python 3.11, FastAPI, SQLite (stdlib `sqlite3`), plain HTML/CSS/JS (no build step), LLM via an
OpenAI-compatible endpoint on Perun (DeepSeek/GPT-OSS family, swappable per role).

## Data & attribution
DDXPlus (Mila, NeurIPS 2022, CC-BY) - 49 pathologies, 223 evidences with hierarchy, ~1.3M synthetic
patients with differential diagnosis, used for the likelihood tables and the held-out eval sample
(2 000 test patients). Plus HPO/Orphanet (section 10 layer, 4 355 rare diseases) for coverage beyond
the 49. ✅ Full attribution in `data/SOURCES.md`.

## Team
Dávid (engine + eval + Devpost) · Patrik (DDXPlus data + medical content) · Tomáš (FastAPI app +
patient chat) · Martin (doctor page + design).

## What's left before the 11:00 freeze (internal tracker, trim before submitting)
- ✅ Patrik: `data/model/*.json` + `data/test_patients.jsonl` + HPO layer + demo patients
- ✅ Tomas: real engine live, symptoms-first opening, short-text answers for long option lists
- 🔲 Martin: screenshots + landing page for this draft
- ✅ David: real-LLM baseline number
- ✅ Patrik: full 2 000-patient final figures
- 🔲 David/team: record the demo video

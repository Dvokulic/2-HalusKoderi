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
with its own "Why?" and source. 🔲 record once `app/`+`web/` are feature-complete and Patrik's demo
patients exist (PLAN.md section 6, Patrik task 4).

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
| Accuracy (35%) | `python -m eval.run`: top-1/top-3 accuracy, avg. questions, rare-disease recall, vs. a plain-LLM baseline that gets only the disease list. 🔲 **numbers pending** - `data/test_patients.jsonl` (Patrik, DDXPlus test sample) doesn't exist yet; today's pipeline only has a 4-patient synthetic self-test, explicitly excluded from this table. |
| Bias & hypotheses (25%) | ✅ live differential recomputes on every answer; rare diseases are always in the posterior, never added as an afterthought; the patient's own guess never anchors the model (it isn't even an input). |
| Explainability (20%) | ✅ "Why?" per evidence (log-likelihood contribution vs. the population average) on every disease shown, plus `source_url`; doctor report shows the same breakdown. |
| Prototype (20%) | ✅ accounts, history, check-back, share-by-code, doctor findings loop all implemented (`app/`, `web/patient/`, `web/doctor/`). |

## Numbers (fill in once real data lands - never estimate these)
- Top-1 / top-3 accuracy on unseen DDXPlus patients: **TBD**
- Average questions to a confident triage: **TBD**
- Rare-disease recall (true rare diagnosis still surfaced): **TBD**
- vs. plain-LLM baseline (same disease list, no math): **TBD**

## Tech stack
Python 3.11, FastAPI, SQLite (stdlib `sqlite3`), plain HTML/CSS/JS (no build step), LLM via an
OpenAI-compatible endpoint on Perun (DeepSeek/GPT-OSS family, swappable per role).

## Data & attribution
DDXPlus (Mila, NeurIPS 2022, CC-BY) - 49 pathologies, evidences with hierarchy, ~1.3M synthetic
patients with differential diagnosis, used for the likelihood tables and the held-out eval sample.
🔲 full `data/SOURCES.md` attribution - Patrik.

## Team
Dávid (engine + eval + Devpost) · Patrik (DDXPlus data + medical content) · Tomáš (FastAPI app +
patient chat) · Martin (doctor page + design).

## What's left before the 11:00 freeze (internal tracker, trim before submitting)
- 🔲 Patrik: `data/model/*.json` (diseases, evidences, likelihoods, red flags) + `data/test_patients.jsonl` + 5 demo patients
- 🔲 Tomas: swap `app/main.py` to `engine.core` once ready (request sent, `ziadosti/2215-...`)
- 🔲 Martin: screenshots + landing page for this draft
- 🔲 David: re-run `python -m eval.run` the moment real data exists, fill in the Numbers section, record the demo video

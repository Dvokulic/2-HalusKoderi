# 🩺 HalušKóderi: Akinator-style virtual doctor (new plan, from 21:30)

> 🇸🇰 **Slovenské zhrnutie a rozdelenie úloh je v [`TIM.md`](TIM.md).** This file is the technical plan.

> Replaces the whole game. **Step 0 is done:** the old game is removed (it stays in git history), the LLM wrapper is in
> `engine/llm.py`, `engine/mock.py` returns fake questions/results so everyone can start now.
> We keep the team workflow (AGENTS.md, skills, `ziadosti/`, commit rules). Code, commits and docs are in English.
> **The app itself is bilingual: Slovak + English** (see section 2.1).

## 1. What we build (one paragraph)
A **virtual doctor** that interviews the patient like Akinator: it asks the question that narrows the
possibilities the most, keeps every answer, and estimates what the patient has. **Common and rare diseases
are always computed together** in one model, and rare ones rise only when their symptoms really fit (our goal: catch the 1 %).
It checks **red flags first** (→ call 112 / emergency), then gives a **triage** (stay home / see a doctor / emergency),
**when to check back** (based on how the disease normally develops, **max 7 days**, or **immediately if anything changes**),
and a **summary**. The patient has an **account with history**, and can **share a report with their doctor**.
The doctor sees the full differential with sources, **adds findings** (lab results, exam) and the model recomputes.
**Every number is computed by the algorithm from real data, never invented by the LLM.**

## 2. Principles (non-negotiable)
1. **Red flags before anything else.** Life-threatening combinations → "Call 112 / go to the emergency department". No guessing.
2. **The algorithm computes, the LLM only talks.** Probabilities, the next question and triage come from math over the data.
   The LLM (Perun) only: (a) maps free-text answers to known evidence ids, (b) phrases questions and summaries in plain language.
3. **Two numbers per disease:** `probability` (includes how common it is) and `match` (how well the symptoms fit, ignoring prevalence).
   High `match` + low `probability` = the rare case others miss → always visible on the doctor page.
4. **Everything has a "Why?":** which answers moved the number and by how much, plus the data source.
5. **Honest uncertainty, never an empty hand-off.** Low confidence is **never** a reason to stop at "see a doctor" with
   nothing else. `result()` always returns: the top 3 closest matches (DDXPlus + HPO, section 10) with `probability`/`match`,
   a plain `confidence_level` ("high"/"medium"/"low"), `why` per evidence (what fits, what doesn't, with its source), and
   `refine_by` - the question(s)/exam(s) that would sharpen it most (highest expected information gain). Advice/summary are
   always for the current most-likely option, with its source. While confidence is low, the engine keeps asking the
   question with the highest expected information gain among the leading candidates (existing stop rule: confidence ≥ 0.8
   or 20 questions) - it does not short-circuit into a doctor referral just because it isn't sure yet. Symmetrically,
   `likely_nothing_serious` is only ever true when **every** disease currently shown (top + rare watch) is itself
   mild/home-triage (DDXPlus `severity` + the team's own conservative `triage_default`, both sourced, never guessed) -
   a single serious contender anywhere in the differential blocks it. The named disease is still always shown.
6. **A doctor/emergency referral only comes from:** a red flag (→ 112), the leading disease's own clinical `triage_default`
   (its real-world severity, independent of how confident we are), or no improvement within `checkback_days` on a check-back.
   **Low confidence by itself never raises the triage level** - that would hide the differential behind a non-answer.
7. **Disclaimer everywhere:** "Educational prototype, not a medical device. A doctor decides." Only fake test accounts, no real health data.

### 2.1 Two languages: Slovak + English
- Every user-facing text exists in both languages. `lang` is `"sk"` or `"en"`, default `"sk"`, switch in the UI header.
- **Data:** every text field has `_en` and `_sk` variants (`name_en`/`name_sk`, `question_en`/`question_sk`, `advice_en`/`advice_sk`, `message_en`/`message_sk`).
  DDXPlus is English; Patrik generates Slovak with the LLM and marks each item `"sk_reviewed": true/false`. Medical terms must be checked.
- **Engine:** the session stores `lang`; `next_question` / `result` return texts in that language. The LLM writes summaries in that language
  and parses free text in either language.
- **UI strings:** one shared dictionary `web/shared/i18n.js` (`t("key")`) owned by Martin, used by both apps.
- **API:** the user profile has `lang`; any endpoint accepts `?lang=sk|en` to override.
- The doctor page shows clinical terms in the chosen language plus the English DDXPlus term in brackets.

## 3. Data (public, attribution required)
| Source | Use | License (verify) |
|---|---|---|
| **DDXPlus** (Mila, NeurIPS 2022), English release from the official GitHub `mila-iqia/ddxplus` | 49 pathologies, evidences (questions) with hierarchy, ~1.3 M synthetic patients with differential diagnosis → likelihood tables + **evaluation** | CC-BY |
| **HPO** (Human Phenotype Ontology, Monarch Initiative, `hp.json` + `phenotype.hpoa`) - layer 2, section 10 | thousands of diseases with phenotype-frequency annotations, for `rare_watch` beyond the 49 | verify (Patrik writes it to `data/SOURCES.md`) |
| Orphanet / MedlinePlus pages - layer 3, section 10 | pre-fetched, cited source text for the AI summary of an HPO-only disease | verify per page |
| MedlinePlus (NLM) | patient advice, typical course of the disease (for check-back timing), with links | public domain (verify per page) |

Do **not** commit the full DDXPlus CSVs (large). Commit: conditions + evidences JSON, computed model tables, a test sample (~2 000 patients).

## 4. Folder ownership
| Folder | Owner |
|---|---|
| `engine/` (model, questions, explanations, triage, check-back logic, LLM parsing), `eval/`, `tests/engine*` | **David** |
| `data/` (DDXPlus import, model tables, red flags, advice, check-back days, sources), `data/hpo/` (section 10), `scripts/data_*` | **Patrik** |
| `app/` (FastAPI, SQLite, accounts, sessions, history, sharing, API), `web/patient/` (patient chat UI), `tests/app*` | **Tomáš** |
| `web/doctor/` (doctor page), `web/shared/` (styles, logo, virtual-doctor avatar), landing page, screenshots | **Martin** |
| Shared: `README.md`, `PLAN.md`, `TIM.md`, `AGENTS.md`, `CLAUDE.md`, `requirements.txt` | David |

## 5. Contracts (so nobody waits). Changes need a request in `ziadosti/`
### 5.1 Data files (Patrik → David)
```
data/model/diseases.json     [{id, name_en, name_sk, prior, severity(1-5), triage_default: "home|doctor|emergency",
                               checkback_days: int (<=7), advice_en: [str], advice_sk: [str], source_url, sk_reviewed}]
data/model/evidences.json    [{id, question_en, question_sk, type: "binary|categorical|multi",
                               options: [{value, label_en, label_sk}], parent: id|null, sk_reviewed}]
data/model/likelihoods.json  {disease_id: {evidence_id(or evidence_id=value): P(evidence|disease)}}
data/model/red_flags.json    [{if_all: [evidence ids], then: "112|emergency", message_en, message_sk, source_url}]
data/test_patients.jsonl     DDXPlus test sample: {age, sex, evidences:[..], initial_evidence, pathology, differential}
```
(`likelihoods.json` is computed by a script from DDXPlus train data with smoothing. Patrik provides raw data, David the script, or the other way round, agree on it.)

### 5.2 Engine API (David → Tomáš), pure Python, JSON-serializable state
```python
engine.new_session(profile: {age, sex, weight_kg?, pregnancy_status?: "yes"|"no"|"unknown"}, lang: "sk"|"en" = "sk") -> state
  # missing weight_kg / pregnancy_status = unknown (never treated as "no")
engine.next_question(state) -> {id, text, type, options} | None   # None = done
engine.answer(state, evidence_id, value) -> state
engine.free_text(state, text) -> state                           # LLM maps text -> evidences
engine.result(state) -> {
  "triage": "112|emergency|doctor|home", "red_flag": str|None,
  "top": [{id, name, probability, match, why: [{evidence, effect}], source_url}],
  "rare_watch": [{id, name, probability, match, why, rule_out_by,
                   source: "ddxplus"|"hpo", ai_summary: {text, source_url}|None}],   # source/ai_summary: section 10, additive
  "confidence": float, "confidence_level": "high"|"medium"|"low",                    # new - principle 5
  "missing": [question ids that would help most],                                    # unchanged, kept for compatibility
  "refine_by": [{id, question, expected_gain}],                                       # new - same ranking as "missing", richer shape
  "checkback_days": int, "advice": [str], "summary": str,
  "no_confident_match": bool,                                                         # new - true when nothing fits well; top/advice/summary are still filled in, never empty
  "likely_nothing_serious": bool,                                                     # new - true only when every shown disease (top+rare_watch) is itself mild/home-triage; never hides which disease it names
  "self_care": [{kind: "non_drug", text, source_url}],        # Patrik 0357 - patient-visible only for home/doctor, no red flag
  "treatment_references": {status: "reviewed"|"no_reviewed_entry", items: [{inn, atc, name, use, for_whom, not_for,
      cautions, side_effects, dispensing, leaflet_url, source_url, profile_checks}], purpose, disclaimer, not_covered,
      urgent_first, registry} }                                # CLINICIAN-ONLY (0342/0353): OTC symptom relief, no doses
engine.update(state, change_text | findings) -> state            # check-back or doctor findings
engine.has_red_flag(state) -> bool  # same rules as result()'s red_flag, skips the differential/HPO -
                                     # for a cheap "should I stop right now" check (Tomáš, ziadosti/0054)
engine.answer_active_question_text(state, text) -> {"state": state, "resolved": bool}
  # Martin, ziadosti/0135: for a long categorical/multi option list (e.g. "where does the pain
  # radiate?"), resolves typed SK/EN text against ONLY that question's own options - never the
  # full free-text vocabulary. resolved=False means `state` is unchanged (ambiguous/unmapped -
  # ask the patient to clarify; a categorical match on 2+ options counts as ambiguous, not a
  # guess). Note the return shape: unlike the other functions above, not a bare state - the
  # caller needs to distinguish "answered" from "please clarify, don't advance".
```
`confidence_level` thresholds: ≥0.8 high (matches the stop rule), 0.4-0.8 medium, <0.4 low - tune later if the numbers say otherwise.
All three new fields are additive; existing consumers that only read `triage`/`top`/`missing`/etc. keep working unchanged.
Until the real engine exists, `engine/mock.py` returns fixed questions and a fixed result, so the UI can start now.

### 5.3 HTTP API (Tomáš → Martin)
```
POST /api/register {email, password, role: patient|doctor, lang}   POST /api/login   GET /api/me   PATCH /api/me {lang}
(every endpoint also accepts ?lang=sk|en)
POST /api/sessions {age?, sex?, description?, request_id?} -> {session_id, question, progress}
  # description: trimmed free text, 1-2 000 chars - seeds engine.free_text() before the first
  # next_question(), recorded once as an "answer" timeline entry. request_id: a UUID scoped to
  # the patient - a retry with the same request_id returns the existing session instead of a new
  # one. The patient portal always sends description; older/other callers may omit it.
POST /api/sessions/{id}/answer {evidence_id, value} | {text} -> {question|null, progress}
GET  /api/sessions/{id}/result
POST /api/sessions/{id}/change {text}   # "something changed" / check-back
GET  /api/history                       # all sessions + timeline
POST /api/sessions/{id}/share           -> {code, expires_at}   # reuses the active code; else issues a new one, 24 h TTL
GET  /api/sessions/{id}/share           -> {code, expires_at} | null   # the active share only (JSON null when none/expired)
DELETE /api/sessions/{id}/share         -> 204                  # revokes the code (and clears clinician visits)
  # expires_at = Unix seconds, UTC. Codes from older local DBs have no expiry (migrated to 0 = expired): reissue them.
GET  /api/doctor/case/{code}            # doctor report: session_id, profile, timeline, answers, + engine result
GET  /api/doctor/history                -> [{session_id, code, last_opened_at}]   # clinician-only: this clinician's
  # recently opened cases with a still-active share, most recently opened first; last_opened_at = ISO 8601 UTC.
  # Reopen via GET /api/doctor/case/{code} (updates last_opened_at, same share-code checks); Cache-Control: no-store
POST /api/doctor/case/{code}/findings {evidence_id|text, value} -> new result
  # structured findings are validated (unknown evidence ID or a value not matching the evidence options -> 422)
```

## 6. Tasks and first prompts

### David (Claude): the brain + measurement + Devpost
1. ~~Step 0~~ ✅ done (old game removed, `engine/llm.py`, `engine/mock.py`, docs and skills rewritten).
2. Bayesian engine: posterior over all diseases, `match` score, question = max expected information gain, stop rule
   (confidence ≥ 0.8 or 20 questions), red flags first, `why` = per-evidence log-likelihood contributions.
3. LLM free-text → evidence ids (constrained to the known list, JSON), friendly question phrasing, final summary.
4. Eval: N unseen DDXPlus test patients answered automatically → top-1 / top-3 accuracy, avg questions,
   rare-disease recall, **vs. plain LLM baseline** (deepseek with the disease list). Save to `eval/results/`.
5. Devpost text + 3-minute pitch.
6. `confidence_level`, `refine_by`, `no_confident_match` in `result()` (section 5.2, principle 5) - never an empty hand-off.
7. Stretch, after 1-6 are solid: HPO layer 2/3 (section 10) - `engine/hpo_data.py` loader + reusing `engine/bayes.py` on it,
   once Patrik's `data/hpo/*` exists (same fallback-while-waiting pattern as `engine/model_data.py`).
> **Prompt:** Read PLAN.md and TIM.md. I am David (engine). Build `engine/` per sections 2, 2.1 and 5.2 (keep the API of `engine/mock.py`):
> Bayesian posterior over DDXPlus diseases with priors, `match` without priors, next question by expected information gain,
> red flags first, `why` contributions, JSON state. LLM only via `engine/llm.py` for free text → evidence ids. Tests first
> on a tiny hand-made model, then on Patrik's data. Then `eval/` per section 6.

### Patrik (Claude): data and medical content
1. Download the **English** DDXPlus release, extract conditions + evidences, build a test sample, write attribution to `data/SOURCES.md`.
   Add Slovak versions of all names/questions/options (LLM draft, check medical terms, `sk_reviewed`).
2. Build `data/model/*` per 5.1 (with David, agree who computes likelihoods).
3. `red_flags.json` with sources (chest pain + shortness of breath, stroke signs, anaphylaxis signs…), `triage_default`,
   `checkback_days` (≤7) and short `advice` per disease from MedlinePlus with `source_url`.
4. Prepare 5 demo patients for the pitch (one common, one "needs doctor", one red flag, **one rare** that our engine catches).
5. Stretch, after 1-4: `data/hpo/*` from HPO (section 10) + the DDXPlus-evidence-to-HP-id mapping table, license check in
   `data/SOURCES.md`. Then (optional, lower priority) a small pre-fetched Orphanet/MedlinePlus source corpus for layer 3.
> **Prompt:** Read PLAN.md and TIM.md. I am Patrik (data). Download the English DDXPlus release (official GitHub mila-iqia/ddxplus),
> don't commit the full CSVs. Produce `data/model/*.json` (with `_en` and `_sk` texts, section 2.1) and `data/test_patients.jsonl` exactly per section 5.1, plus
> `data/SOURCES.md` with licenses. Then red flags, triage, check-back days and advice with MedlinePlus source links.

### Tomáš (Codex): backend app + patient app
1. `app/`: FastAPI, SQLite (stdlib `sqlite3`), register/login (hashed passwords, session cookie), roles patient/doctor,
   sessions + answers + results history, share codes, API per 5.3, using `engine` (mock until David's is ready).
2. `web/patient/`: login, Akinator chat (one question at a time, Yes / No / Don't know + options + free text),
   progress, result screen (triage, most likely, "needs ruling out", check back in X days, "Why?"),
   **"Something changed"** button, history list, "Share with my doctor" (code + QR).
3. New in `result()` (additive, section 5.2/10, request coming): `confidence_level`, `refine_by`, `no_confident_match`,
   and `rare_watch[].source`/`ai_summary`. Pass them through even before you build UI for them - nothing to break today.
> **Prompt:** Read PLAN.md and TIM.md. I am Tomáš (app). Build `app/` per sections 4, 2.1 and 5.3 with FastAPI + sqlite3, auth with hashed
> passwords and cookie sessions, history, share codes, calling `engine` (use `engine/mock.py` until the real one is ready).
> Then `web/patient/` (plain HTML/CSS/JS): login, one-question-at-a-time chat, result screen, "Something changed", history, share.
> All UI text via `t("key")` from `web/shared/i18n.js` (Martin owns it; ask him for new keys via ziadosti/), SK/EN switch in the header.

### Martin (Codex): doctor page + design
1. `web/shared/`: visual style (clean medical), logo, friendly virtual-doctor avatar, components for chat bubbles and cards,
   **`i18n.js`** with all UI strings in Slovak and English + the SK/EN switch component.
2. `web/doctor/`: open a case by code, report: symptoms in clinical terms, timeline, differential table with **probability + match**,
   **rare watch** section, "Why?" bars per evidence, recommended next questions/tests, sources; **add findings** form → updated result.
3. Landing page with the disclaimer, screenshots for Devpost.
4. New in `result()` (request coming): show `confidence_level` plainly, never hide the differential behind a bare "see a
   doctor" even when `no_confident_match` is true (principle 5) - result/advice/summary are always populated. Distinct
   visual treatment for `rare_watch[].source == "hpo"` + its `ai_summary` (section 10) vs. the computed DDXPlus numbers.
> **Prompt:** Read PLAN.md and TIM.md. I am Martin (doctor page + design). Create `web/shared/` styles, `i18n.js` (SK + EN, section 2.1) and the virtual-doctor avatar,
> then `web/doctor/` per sections 1, 2 and 5.3: case by share code, differential with probability and match, rare-watch section,
> "Why?" contributions, add-findings form that calls the API and refreshes. Use mock JSON until Tomáš's API exists.

## 7. Timeline (Sunday 12:00 deadline)
| Time | Done means |
|---|---|
| **22:15** | everyone pulled step 0; skeleton API on the mock engine + empty pages + i18n dictionary |
| **00:30** | end-to-end MVP: register → chat on the **real** engine (DDXPlus) → result with triage |
| **02:30** | red flags, history, "something changed", share + doctor page with add-findings; first eval numbers |
| **05:00** | "Why?", rare watch, check-back timing, LLM free text; eval vs. LLM baseline; demo patients |
| **08:00** | **feature freeze.** Only fixes, Devpost text, screenshots, backup video, pitch rehearsal |
| **11:00** | final Devpost (`2 - HalušKóderi`, repo link, numbers), **submit before 12:00** |

## 8. Judging criteria → what we show
| Criterion | Evidence |
|---|---|
| Accuracy 35 % | eval on unseen DDXPlus patients: top-1/top-3, avg questions, rare recall, vs. plain LLM |
| Bias & hypotheses 25 % | live differential that updates every answer; rare diseases always computed; the patient's own guess doesn't anchor the model |
| Explainability 20 % | "Why?" per number + sources; doctor report |
| Prototype 20 % | working app: accounts, history, check-back, doctor page with findings loop |

## 9. Pitch (3 min)
20 s problem (overloaded doctors, embarrassed patients, rare diseases missed) → 90 s live demo
(patient chat → result → share → doctor adds a finding → rare disease climbs) → 40 s numbers → 30 s how it works + disclaimer.

## 10. Beyond the 49 (stretch layers - built *after* the core works and its tests pass)
The 49 DDXPlus diseases stay the whole product's statistical backbone (priors, likelihoods, the eval numbers that beat
a plain LLM). These layers only *add* coverage for everything else - they never replace or slow down the core, and if
they're not finished in time the app still works exactly as in sections 1-9.

**Layer 2 - thousands of diseases from HPO, computed, not guessed.**
`data/hpo/diseases.json [{id, name_en, prevalence_class, source_url}]`,
`data/hpo/phenotypes.json [{id (HP:...), label_en, synonyms_en: [str], parent: id|null}]`,
`data/hpo/associations.json {disease_id: {hp_id: frequency_weight (0-1)}}` (Patrik, from `hp.json` + `phenotype.hpoa`,
frequency qualifiers mapped to weights, license written to `data/SOURCES.md`) plus a static mapping table from the
existing DDXPlus evidence ids to the matching HP ids, for the symptoms both vocabularies share.
`engine/bayes.py`'s existing functions (`evidence_prob`/`log_scores`/`normalize`) work unchanged on this data - a
disease+evidence+likelihood table is a disease+evidence+likelihood table. The LLM's only job here is mapping the
patient's free text to an HP id, constrained to the real list (embeddings search over `phenotypes.json`'s
labels/synonyms narrows the candidates, the LLM picks among them - never invents an id). Results land in `rare_watch`
with `source: "hpo"`.

**Layer 3 - AI summary for an HPO-only disease, always cited, never live-guessed.**
For a `rare_watch` entry with `source: "hpo"` (no curated DDXPlus advice exists for it), the LLM writes a short summary
*only* from a locally pre-fetched, stored excerpt of its Orphanet/MedlinePlus page (not a live, uncontrolled web call -
safer and actually buildable tonight). Every sentence keeps its `source_url`. The UI must label it distinctly, e.g.
"AI summary from [source] - for your doctor to confirm", never mixed visually with the computed percentages.

**When nothing fits well:** never just "see a doctor" with no result (principle 5). Show the top matches anyway, mark
`no_confident_match: true`, and still give advice for the current most-likely option with its source.

**If time is left:** log doctor-confirmed diagnoses (Tomáš's findings flow) and periodically re-fit the DDXPlus priors
from them offline (a script, not online learning) - stretch within a stretch, cut first if time runs out.

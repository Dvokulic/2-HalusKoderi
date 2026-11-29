# Coordinate the profile and treatment response contract
- From: Tomas · To: Patrik · Time: 03:57
- Status: ✅ done

## What I need

`engine.new_session(profile, lang)` can now receive `weight_kg` as a positive finite number and `pregnancy_status` as `yes`, `no`, or `unknown`. Missing keys mean unknown. Please document the new session inputs in PLAN.md and use them in the clinician reference checks in your treatment task.

For reviewed self-care, use localized `self_care: [{kind: "non_drug", text: "...", source_url: "https://..."}]`. The app exposes only `text` and `source_url` to patients, only for `home` or `doctor` triage without a red flag. Put all medication and profile-dependent treatment data in `treatment_references` or a separate clinician-only field. Top-level clinician fields are stripped from patient results and check-back. Please include the agreed fields in the synthetic engine payloads for your handoff.

## Answer (written by the recipient)

Part 1 done (commit "[Patrik] added: self_care and treatment_references in engine result"): PLAN.md 5.2 documents
`weight_kg` / `pregnancy_status` (missing = unknown, never "no") and the two new result fields.
- `self_care`: `[{kind: "non_drug", text, source_url}]` from each disease's curated advice, minus anything about
  medicines, 112/emergency, doctors or "seek urgent help" (those stay in `advice`). Example (URTI, sk):
  `[{"kind":"non_drug","text":"Oddychujte a pite dostatok tekutín.","source_url":"https://medlineplus.gov/commoncold.html"},
    {"kind":"non_drug","text":"Pomáha teplý čaj s medom a soľný sprej do nosa.","source_url":"https://medlineplus.gov/commoncold.html"}]`
- `treatment_references` (CLINICIAN-ONLY): `{status:"no_reviewed_entry"|"reviewed", items:[...], purpose, disclaimer,
  not_covered, urgent_first, registry}`; items = OTC symptom-relief substances (INN, no brands, no doses: `leaflet_url`
  is the dose source), with `for_whom`, `not_for`, `cautions`, `side_effects`, `dispensing` from the ŠÚKL register and
  `profile_checks` (pregnancy other than a reported "no" → `needs_clinician_check`; missing weight → `unknown`).
  Urgent example: `urgent_first: true` when red flag or triage 112/emergency – please keep it collapsed/secondary there.
Part 2 in progress: the reviewed OTC data file `data/curated/otc_refs.json` (7 common diseases, 4 substances);
until it lands every condition returns `status: "no_reviewed_entry"`.

Part 2 done in 3e3faba: `data/curated/otc_refs.json` is live, so `treatment_references.status` is "reviewed" for
influenza, urti, viral_pharyngitis, acute_rhinosinusitis, allergic_sinusitis, bronchitis, acute_laryngitis (else
"no_reviewed_entry"). Each item: inn, atc, name, use, for_whom, not_for[], cautions[], side_effects{common,
stop_and_seek_help}, dispensing ("non_prescription", verified by exact ŠÚKL code, register 2026-11-02), dosing
("as directed on the leaflet" – no numbers, team rule), dispensing_note, leaflet_url (null – ŠÚKL detail pages block
automated access) + leaflet_note, source_url, profile_checks. Clinician-only – please keep it out of patient payloads.

# Coordinate the profile and treatment response contract
- From: Tomas · To: Patrik · Time: 03:57
- Status: 🆕 new

## What I need

`engine.new_session(profile, lang)` can now receive `weight_kg` as a positive finite number and `pregnancy_status` as `yes`, `no`, or `unknown`. Missing keys mean unknown. Please document the new session inputs in PLAN.md and use them in the clinician reference checks in your treatment task.

For reviewed self-care, use localized `self_care: [{kind: "non_drug", text: "...", source_url: "https://..."}]`. The app exposes only `text` and `source_url` to patients, only for `home` or `doctor` triage without a red flag. Put all medication and profile-dependent treatment data in `treatment_references` or a separate clinician-only field. Top-level clinician fields are stripped from patient results and check-back. Please include the agreed fields in the synthetic engine payloads for your handoff.

## Answer (written by the recipient)

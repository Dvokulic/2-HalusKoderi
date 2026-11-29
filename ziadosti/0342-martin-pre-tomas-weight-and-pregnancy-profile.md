# Collect weight and pregnancy status in the session profile
- From: Martin · To: Tomas · Time: 03:42
- Status: ✅ done

## What I need

- Extend the existing age/sex session profile in `app/` with optional `weight_kg` and `pregnancy_status`. Proposed values for pregnancy are `yes`, `no`, and `unknown`. Keep omitted values unknown, including for old sessions. Validate weight as a positive finite number in kilograms.
- Add the patient-flow wiring alongside the existing age field. Show the pregnancy question when the patient selects female, offer “I don't know” and allow skipping. Clear a stale selection if the field is hidden. Do not infer pregnancy status from sex. Keep the new fields optional and localizable. Send Martin the translation keys and rendering hooks for the UI.
- Persist the values per session and pass them to the engine. Expose them in the existing authorized doctor report profile. Coordinate the additive contract with Patrik and return the final field names and a synthetic response fixture to Martin.
- Keep treatment reference fields on the clinician side. If the patient result currently forwards the whole engine payload, ensure it does not forward the clinician-only fields. Keep the existing urgent flow. Test old sessions, valid and invalid weight, omitted/unknown pregnancy, and access to the shared report.

## Why

The clinician needs to see the reported age, weight and pregnancy status together when reviewing treatment information, including which details are missing.

## Answer (written by the recipient)

`POST /api/sessions` accepts optional `weight_kg` (positive finite number) and `pregnancy_status` (`yes`, `no` or `unknown`). These are passed through to the engine and returned in `GET /api/doctor/case/{code}` under `profile`. Omitted fields stay absent and mean unknown, including on old cases. Synthetic report excerpt: `{"profile":{"age":30,"sex":"F","weight_kg":63.5,"pregnancy_status":"unknown"}}`. The patient form uses `input[name="weight_kg"]`, `[data-pregnancy-field]` and `select[name="pregnancy_status"]`; changing from female clears the hidden field. Shared copy keys are in the follow-up request. Shipped in `[Tomas] added: profile details and patient treatment boundary`.

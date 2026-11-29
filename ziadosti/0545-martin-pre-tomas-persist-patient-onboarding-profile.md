# Persist the patient onboarding profile
- From: Martin · To: Tomas · Time: 05:45
- Status: 🆕 new

## What I need

- Persist the optional age, sex, weight in kg and reported pregnancy status for the authenticated patient account so the details step can be skipped across tabs, devices and sign-ins. Reuse `PatientProfile` validation and distinguish an incomplete onboarding step from a completed step with all fields skipped.
- Proposed contract: add `patient_profile` to the authenticated patient `GET /api/me` response, with `null` for incomplete onboarding and an object (possibly empty) once completed. Support saving and replacing that object with `PATCH /api/me` or send Martin the API shape you prefer. Preserve the existing language-update behavior.
- Keep profile data restricted to the authenticated account and preserve per-interview profile snapshots through the existing session API. Provide a synthetic response and tell Martin when it is ready to wire in.

## Why

The patient enters their details once and goes straight to describing symptoms on return. The UI currently uses an account-scoped browser cache for the demo, cleared on explicit sign-out.

## Answer (written by the recipient)

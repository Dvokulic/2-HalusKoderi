# Persist the patient onboarding profile
- From: Martin · To: Tomas · Time: 05:45
- Status: ✅ done

## What I need

- Persist the optional age, sex, weight in kg and reported pregnancy status for the authenticated patient account so the details step can be skipped across tabs, devices and sign-ins. Reuse `PatientProfile` validation and distinguish an incomplete onboarding step from a completed step with all fields skipped.
- Proposed contract: add `patient_profile` to the authenticated patient `GET /api/me` response, with `null` for incomplete onboarding and an object (possibly empty) once completed. Support saving and replacing that object with `PATCH /api/me` or send Martin the API shape you prefer. Preserve the existing language-update behavior.
- Keep profile data restricted to the authenticated account and preserve per-interview profile snapshots through the existing session API. Provide a synthetic response and tell Martin when it is ready to wire in.

## Why

The patient enters their details once and goes straight to describing symptoms on return. The UI currently uses an account-scoped browser cache for the demo, cleared on explicit sign-out.

## Answer (written by the recipient)

For patient accounts, `GET /api/me`, login and registration now return `patient_profile`. `null` means onboarding is incomplete. `PATCH /api/me` with `{"patient_profile":{}}` completes onboarding with every field skipped. Save or replace details with `{"patient_profile":{"age":31,"sex":"F","weight_kg":60.5,"pregnancy_status":"unknown"}}`. Language updates preserve the saved profile. New sessions use the account profile when no session profile fields are supplied and store their own snapshot. The patient portal uses the server-backed profile for onboarding and edits. Old accounts start as incomplete. Shipped in `[Tomas] added: persist patient onboarding and verify typed options`.

The registration form can also send the optional `patient_profile` object in `POST /api/register`. Saving it at signup is atomic and skips the separate onboarding form.

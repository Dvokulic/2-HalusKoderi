# Require basic patient details on registration
- From: Martin · To: Martin · Time: 06:05
- Status: ❌ won't do

## What I need

This follows up on [account profile persistence](0545-martin-pre-tomas-persist-patient-onboarding-profile.md). The patient registration form now requires age, sex and a positive weight before creating an account.

- Read `patient_profile: {age, sex, weight_kg, pregnancy_status?}` on patient `POST /api/register`. Validate the three required values using the existing profile rules and save the profile with the account. Keep pregnancy status optional and accept it only for the female selection. Preserve doctor registration and existing account sign-in.
- Confirm the request and response contract so the UI can replace its temporary browser cache with the account profile.

## Answer (written by the recipient)

Reassigned to Tomáš at the user's request. See [the backend handoff](0610-martin-pre-tomas-required-registration-profile.md).

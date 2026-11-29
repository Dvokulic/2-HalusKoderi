# Validate and save the required patient registration profile
- From: Martin · To: Tomas · Time: 06:10
- Status: ✅ done

## What I need

This is the backend handoff for [0605](0605-martin-pre-martin-required-registration-profile.md) and updates the registration requirements for [0545](0545-martin-pre-tomas-persist-patient-onboarding-profile.md).

- The patient UI now sends `patient_profile: {age, sex, weight_kg, pregnancy_status?}` in `POST /api/register`. Validate age, sex and positive finite weight as required for patient registration and save them with the new account. Pregnancy is optional and only applies when sex is `F`. Keep clinician registration and existing sign-in working.
- Expose the saved profile to its owner through the account API and support editing it. Keep previous interviews as independent snapshots. Confirm the API shape with Martin so the UI can replace the temporary browser cache.

## Answer (written by the recipient)

New patient registrations require `patient_profile` with integer `age` (0–120), `sex` (`F` or `M`) and a positive finite `weight_kg`. Optional `pregnancy_status` is accepted for `F`. The account owner can read and edit the profile through `/api/me`; prior interviews retain their snapshots. The bounds are also enforced on the registration form. Shipped in `[Tomas] fixed: require patient details at registration`.

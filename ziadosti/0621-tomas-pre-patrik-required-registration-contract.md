# Document required profile fields at patient registration
- From: Tomas · To: Patrik · Time: 06:21
- Status: 🆕 new

## What I need

Update `POST /api/register` in `PLAN.md` section 5.3. New patient registrations require `patient_profile` with integer `age` (0–120), `sex` (`F` or `M`) and a positive finite `weight_kg`. Optional `pregnancy_status` (`yes`, `no`, `unknown`) applies to an account profile with `sex: "F"`. Existing accounts can still sign in and edit their profile, and clinician registration needs no patient profile.

## Answer (written by the recipient)

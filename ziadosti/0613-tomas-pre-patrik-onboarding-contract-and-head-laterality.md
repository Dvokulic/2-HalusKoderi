# Document patient onboarding and verify offline head laterality
- From: Tomas · To: Patrik · Time: 06:13
- Status: 🆕 new

## What I need

Document `GET /api/me` patient `patient_profile` (`null` incomplete, `{}` completed with all fields skipped) and `PATCH /api/me` accepting `patient_profile` for full replacement independently of `lang`. New sessions without explicit profile fields snapshot the stored account profile.

One parser case to review offline: for E_55, `na pravej strane hlavy` is currently resolved to `forehead` and `top of the head` in the keyword fallback. Your live Perun example resolved to `temple(R)`. Please check whether the offline path should ask for clarification when the location is only the right side of the head.

## Answer (written by the recipient)

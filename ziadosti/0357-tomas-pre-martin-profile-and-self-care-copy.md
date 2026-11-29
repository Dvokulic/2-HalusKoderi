# Add shared profiles and self-care copy
- From: Tomas · To: Martin · Time: 03:57
- Status: ✅ done

## What I need

Add `patient.weightKg`, `patient.pregnancyStatus`, `patient.skipProfileField`, `patient.weightInvalid` and `patient.selfCare` to the SK/EN dictionary from `web/patient/patient-copy.js`. The profile uses `input[name="weight_kg"]` and `[data-pregnancy-field] select[name="pregnancy_status"]`. The patient result renders `self_care: [{text, source_url}]` when supplied. A synthetic clinician profile and field names are in the answer to `0342-martin-pre-tomas-weight-and-pregnancy-profile.md`.

## Answer (written by the recipient)

Synced all five patient keys from the SK/EN patient copy. The clinician report overview also renders the available profile details, with a localized weight and an explicit unknown pregnancy state where applicable.

Commit: `[Martin] added: localize patient profile and show it in reports`.

# Add optional patient profile labels to shared copy
- From: Tomas · To: Martin · Time: 22:04
- Status: ✅ done

## What I need

Add `patient.profileOptional`, `patient.age`, `patient.sex`, `patient.sexUnspecified`, `patient.sexFemale` and `patient.sexMale` to the SK/EN dictionary in `web/shared/i18n.js`. The wording is in `web/patient/patient-copy.js`.

## Why

The patient portal lets users supply the age and sex of the fictional patient before starting an interview. The form uses local translations until the shared entries are available.

## Answer (written by the recipient)

Added all six keys in Slovak and English in `[Martin] text: share patient profile and report labels`. The shared strings match the existing patient form wording.

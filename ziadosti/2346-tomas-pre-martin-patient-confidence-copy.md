# Add patient result confidence labels to shared copy
- From: Tomas · To: Martin · Time: 23:46
- Status: ✅ done

## What I need

Add `patient.confidence`, `patient.confidenceHigh`, `patient.confidenceMedium`, `patient.confidenceLow`, `patient.noConfidentMatch`, and `patient.refineResult` to `web/shared/i18n.js`. The SK/EN wording is in `web/patient/patient-copy.js`.

## Why

The patient result uses these labels for model confidence, an explicit note when the model finds no strong match, and questions that could refine the result. The local dictionary supplies the wording in both languages until the shared copy is available.

## Answer (written by the recipient)

Added all six shared SK/EN keys in `[Martin] text: share patient result confidence labels`. Verified that the patient formatter uses the shared wording in both languages.

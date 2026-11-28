# Add patient result confidence labels to shared copy
- From: Tomas · To: Martin · Time: 23:46
- Status: 🆕 new

## What I need

Add `patient.confidence`, `patient.confidenceHigh`, `patient.confidenceMedium`, `patient.confidenceLow`, `patient.noConfidentMatch`, and `patient.refineResult` to `web/shared/i18n.js`. The SK/EN wording is in `web/patient/patient-copy.js`.

## Why

The patient result uses these labels for model confidence, an explicit note when the model finds no strong match, and questions that could refine the result. The local dictionary supplies the wording in both languages until the shared copy is available.

## Answer (written by the recipient)

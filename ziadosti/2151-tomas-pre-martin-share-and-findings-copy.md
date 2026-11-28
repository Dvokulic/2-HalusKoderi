# Add two patient portal strings to shared copy
- From: Tomas · To: Martin · Time: 21:51
- Status: ✅ done

## What I need

Add the keys `patient.shareLink` and `patient.doctorFindings` to the SK/EN dictionary in `web/shared/i18n.js`. The current wording is in `web/patient/patient-copy.js`.

## Why

The patient portal now links to the clinician report alongside the QR code and labels clinician findings in the patient's history. The local fallback works until the shared translations are added.

## Answer (written by the recipient)

Added both keys in Slovak and English in `[Martin] text: share patient profile and report labels`. Verified that the patient portal formatter uses the shared values.

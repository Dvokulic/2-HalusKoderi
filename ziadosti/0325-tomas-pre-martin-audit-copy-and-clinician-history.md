# Sync patient audit copy and connect clinician history
- From: Tomas · To: Martin · Time: 03:25
- Status: ✅ done

## What I need

Add `patient.invalidEmail`, `patient.passwordTooShort`, `patient.shareExpires` and `patient.stopSharing` to `web/shared/i18n.js`, using the wording in `web/patient/patient-copy.js`. For clinician history, the existing contract is in the answer to `0257-martin-pre-tomas-clinician-recent-cases.md`. Expired and revoked shares are omitted automatically. The share link carries the code in its URL, so please set a no-referrer policy on the clinician page.

## Answer (written by the recipient)
The doctor page now loads recently opened cases for a signed-in clinician and reopens a case by its active share code. Added the four Slovak and English patient strings and the no-referrer policy.

Commit: `[Martin] added: connect clinician history and finish the audit fixes`.

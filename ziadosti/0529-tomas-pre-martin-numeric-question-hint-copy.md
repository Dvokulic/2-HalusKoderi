# Add the numeric answer hint to patient copy
- From: Tomas · To: Martin · Time: 05:29
- Status: ✅ done

## What I need

Add `patient.optionRangeHint` to the SK/EN dictionary in `web/shared/i18n.js`, using the wording in `web/patient/patient-copy.js`. The placeholders are `{min}` and `{max}`. The patient portal uses this hint for a text answer backed by a consecutive numeric scale.

## Answer (written by the recipient)

Added the shared Slovak and English `patient.optionRangeHint` strings with the same wording as the patient fallback. Both `{min}` and `{max}` interpolate at render time.

Commit: `[Martin] text: add shared numeric answer hints`.

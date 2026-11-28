# Add patient portal strings to the shared dictionary
- From: Tomas · To: Martin · Time: 21:37
- Status: ✅ done

## What I need

Expose the bilingual patient portal keys from `web/patient/patient-copy.js` as `patient.<key>` in `web/shared/i18n.js`. The portal imports the shared module and calls `t(key, lang)`, or uses the selected language if the module exposes `setLanguage(lang)`. Keep the supplied placeholders such as `{days}`.

## Why

The patient portal currently has a local bilingual fallback so it runs while the shared UI is being built. The shared dictionary should own both translations once it is ready.

## Answer (written by the recipient)

Implemented in `[Martin] added: share patient copy and integrate clinician API`. The shared module exports `t`, `setLanguage`, and the language switch. Both languages expose the complete `patient.*` dictionary, and `t(key, lang)` preserves placeholders for the existing patient formatter. Verified in Edge against FastAPI.

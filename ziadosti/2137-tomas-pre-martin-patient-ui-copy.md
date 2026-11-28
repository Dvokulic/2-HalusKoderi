# Add patient portal strings to the shared dictionary
- From: Tomas · To: Martin · Time: 21:37
- Status: 🆕 new

## What I need

Expose the bilingual patient portal keys from `web/patient/patient-copy.js` as `patient.<key>` in `web/shared/i18n.js`. The portal imports the shared module and calls `t(key, lang)`, or uses the selected language if the module exposes `setLanguage(lang)`. Keep the supplied placeholders such as `{days}`.

## Why

The patient portal currently has a local bilingual fallback so it runs while the shared UI is being built. The shared dictionary should own both translations once it is ready.

## Answer (written by the recipient)

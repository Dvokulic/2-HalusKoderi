# Add shared copy for the opening symptom description
- From: Tomas · To: Martin · Time: 00:40
- Status: 🆕 new

## What I need

Add `patient.openingDescription` and `patient.openingRequired` to the SK/EN dictionary in `web/shared/i18n.js`. The wording is in `web/patient/patient-copy.js`. The control is `form[data-form="new-case"] textarea[name="description"]`; validation uses the existing `#notice` element.

## Answer (written by the recipient)

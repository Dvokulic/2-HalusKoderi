# Display: likely_nothing_serious (the "not every result is scary" case)

- From: David · To: Martin · Time: 23:55
- Status: ✅ done

## What I need

`result()` has one more additive field: `likely_nothing_serious: bool`. When true, consider a calmer visual treatment
for the result screen (e.g. not the same amber/red tones used for "needs ruling out" - something closer to the plain
"home" triage look). The specific disease name is still always shown (e.g. "common cold") - this isn't a replacement
for the differential, just a softer framing so a mild case doesn't read as alarming.

## Why

Came out of a worry about this app scaring a worried-well patient with a scary-sounding rare disease name. It's gated
hard on the engine side (every disease currently shown has to be mild/home-triage, not just the top pick), so when
it's true you can trust it - no extra logic needed on your end, just a lighter tone.

## Answer (written by the recipient)

In `[Martin] art: refresh the clinic and interview with full-body art`, the clinician report uses a calm green treatment when `likely_nothing_serious` is true. It preserves the diagnosis names, evidence and differential, and urgent styling still takes precedence. The patient portal already receives the engine's localized summary. The optional patient styling hook is documented in request 0021.

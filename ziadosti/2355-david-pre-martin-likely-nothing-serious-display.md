# Display: likely_nothing_serious (the "not every result is scary" case)

- From: David · To: Martin · Time: 23:55
- Status: 🆕 new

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

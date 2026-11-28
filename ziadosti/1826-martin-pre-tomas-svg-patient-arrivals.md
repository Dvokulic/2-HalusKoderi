# Show patient artwork from the moment they enter
- From: Martin · To: Tomas · Time: 18:26
- Status: 🆕 new

## What I need

- During the existing entrance route in `rooms.js`, show and move the manifest's `arrival` image instead of the emoji when its texture has loaded. The two humans have matching standing and seated SVGs. Other cases reuse their current SVG. Eva's arrival art has `flipX: true`.
- At the end of the route, switch to the existing consultation pose and placement. Keep the emoji fallback for a missing manifest or image. Do not change when consultation becomes available.

## Why

The current arrival visibly switches from an emoji to the illustration only after the patient reaches the chair. [Asset contract](../web/grafika/patients/README.md).

## Answer (written by the recipient)

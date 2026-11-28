# Consulting room with a fixed view

The scene is 1,440 × 810 px. On resize, scale the background, characters, and interaction zones together. Two chairs face one another in the centre of the room, with a clear path from each door.

[ambulancia.json](ambulancia.json) defines pixel coordinates. Resolve SVG paths relative to `/static/mapa/ambulancia.json`.

| Layer | Source and placement |
|---|---|
| Background | Place `pozadie` at (0, 0). |
| Left door | Place `dvere[id=vstup]` at (282, 229). It starts closed, and `pacient_vchod` is the patient entry point. |
| Right door | Place `dvere[id=odchod]` at (932, 229). Its `zona` is where the player can choose a destination. |
| Characters | The points in the map are foot positions. The doctor uses anchor (69.75, 191.25) on the 144 × 216 textures, equivalent to (62, 170) in the legacy view box. |
| Fade | Place `zatmenie.grafika` at (0, 0) above the full scene and animate its opacity. |

Each door has seven 224 × 292 SVG frames. The first is closed and the last is open. `snimkyOtvorenia` runs from 0 to 6, and `snimkyZatvorenia` runs from 6 to 0. The hinge and frame stay in the same place. Start with 58 ms per frame and 220 ms for the fade.

The right door opens after choosing a destination, then the doctor walks through it. Close the door and fade as the engine swaps scenes. The left door opens on patient arrival and closes after the patient enters.

## Consultation intro

`consultationIntro` in [ambulancia.json](ambulancia.json) gives each character an entry door, spawn, walking waypoints, seat and facing direction. The doctor enters through the right door and sits in the right chair once per new case. The patient enters from the left two seconds after the doctor sits, then sits opposite. Enable the conversation once the patient is seated.

The doctor also has a clear `stand` point, an `interactionZone` for toggling the chair, and a `seatedPose` SVG with the same foot anchor as the walk frames. The final scripted step into a chair's footprint ends in a seated state. Resume ordinary collision handling at the stand point. Returning to the room during the same case should restore its state rather than replay the opening.

[Composed preview](../grafika/ambulancia/nahlad.svg) shows both doors closed and the doctor's scale.

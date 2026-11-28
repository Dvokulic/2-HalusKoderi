# Hospital maps

Use [prechody.json](prechody.json) and the [layer reference](PRECHODY.md) for fixed room views and door transitions. The consulting room is also available as a [standalone scene](AMBULANCIA.md).

## Corridor map

[nemocnica.json](nemocnica.json) is the earlier layout with a shared corridor. The map is 96 × 58 tiles at 32 px each (3,072 × 1,856 px). The consulting room, examination room, and archive are above the corridor, with the meeting room and the Chief of Medicine's office below.

- The background is `../grafika/mapa/nemocnica.svg` at (0, 0). The composed preview with closed doors and the doctor is `../grafika/mapa/nemocnica-nahlad.svg`.
- `podlaha`, `steny`, `nabytok`, and `nad` use a helper grid. Walls and furniture have `kolizia: true`. These layers can be shown in the editor when debugging. `nad` is empty.
- `interakcie` contains `start`, `pacient_vchod`, and `pacient_miesto`, plus zones with properties `typ`, `ciel`, and `nazov`. Examination props match the IDs in the patient data.
- Door objects use `typ: dvere` with the room ID in `ciel`. Their rectangles define interaction range. `grafikaX/Y` set the upper-left artwork position. `koliziaX/Y/Sirka/Vyska` describe the threshold blocked by closed doors.
- The `dvere_<room>` image layer shows the closed door. The corresponding 128 × 128 frames are `../grafika/dvere/otvorenie-0.svg` through `otvorenie-6.svg`. Open by playing them forward and close by reversing them. Start at 55 ms per frame.

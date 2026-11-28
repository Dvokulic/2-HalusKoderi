# Room transitions

[prechody.json](prechody.json) defines the fixed views. Each room is 1,440 × 810 px. Objects and doors use map coordinates. To place one in a room scene, subtract that room rectangle's `x` and `y`. Resolve SVG paths relative to `/static/mapa/prechody.json`.

| Layer | Contents |
|---|---|
| `miestnosti` | Room rectangles with `id`, `nazov` (display name), `pozadie` (background), and `docasnaGrafika` (placeholder flag). The existing room IDs are `ambulancia`, `vysetrovna`, `archiv`, `zasadacka`, and `primar`. |
| `dvere` | One interaction rectangle per room. The object name identifies the door. `miestnost` identifies its room. `grafikaX`, `grafikaY`, `grafikaSirka`, and `grafikaVyska` place the door sprite. Play `snimka0` through `snimka6` to open it and reverse the order to close it. |
| `body` | Each doorway has a `typ: vojdenie` point beyond the threshold and a `typ: prichod` point on clear floor inside the room. Both use the same `dvereId`. The clinic also has `start`, `pacient_vchod`, and `pacient_miesto` points. |
| `podlaha`, `prekazky` | Walkable floor polygons and furniture footprints. Tiled polygon vertices are relative to the polygon object's position. The scripted doorway exit ends outside the walkable polygon. |
| `grafika` | Background and closed-door image layers for previewing the map in Tiled. |

The map's `startMiestnost` is `ambulancia`. Every room has a dedicated SVG background. The right-hand door uses the same location in all five rooms. The clinic's separate patient entrance and its frames are described in [ambulancia.json](ambulancia.json).

The map's `doctorWalk` property points to the [doctor walk manifest](../grafika/postavy/doctor-walk.json). Resolve its frame paths relative to the manifest. Each of `right`, `left`, `down`, and `up` has six 144 × 216 SVG frames with a foot anchor at (69.75, 191.25). The suggested interval is 85 ms. The existing `doktor` property remains the idle pose, with the same normalized foot anchor as the walk frames. The same walk cycles can be used for scripted movement through a doorway.

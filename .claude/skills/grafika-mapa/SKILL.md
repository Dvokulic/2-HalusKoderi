---
name: grafika-mapa
description: 2D game art and maps, including choosing pixel art packs and checking their licenses, building the hospital map in Tiled (layers, collisions, and interaction objects), and drawing sprites for the doctor, NPCs, and patients (server, switchboard, human) in healthy, unwell, and critical states. Use for all work in web/grafika or web/mapa. Role D (Martin).
---

# Hospital art and map

## Rules

- Use a single tile size of **32 × 32** and keep the style and palette consistent.
- Use artwork with a license that permits the intended use, preferably CC0. Record every pack in `web/grafika/LICENCIE.md` with its name, author, link, and license. Do not copy assets from other games, films, or shows.
- Save tilesets in `web/grafika/tilesety/`, character sprite sheets in `web/grafika/postavy/<name>.png`, and the Tiled export in `web/mapa/nemocnica.json`.

## Tiled map contract

- The corridor and five rooms use 32 × 32 tiles. The room layout is in `HRA-2D.md`.
- Tile layers are `podlaha` (floor), `steny` (walls with `kolizia: true`), `nabytok` (furniture with `kolizia: true`), and `nad` (elements drawn above the player).
- The **`interakcie`** object layer contains rectangles with `typ`, `ciel`, and `nazov`. See `HRA-2D.md` for the available types. For examination equipment, use `typ: pristroj` and set `ciel` to the matching patient `prop`, such as `termokamera`, `ct`, `laboratorium`, `smart_sken`, `logy`, or `analyzator`.
- Use point objects for `start` (player spawn), `pacient_vchod` (patient entrance), and `pacient_miesto` (patient seat).
- In Tiled, choose **File → Export As → JSON**. Embed the tileset and use relative paths to images.

## Characters

- **Doctor (player):** Draw walk cycles in four directions, with three or four frames per direction in one sprite sheet.
- **NPCs:** Draw the human patient, companion, lab technician, archivist, three doctors on the team, and Chief of Medicine. Standing or seated poses are enough, with optional subtle breathing animation.
- **Non-human patients:** Draw the server and switchboard in three states: healthy (`ok`), unwell (`zle`, with smoke or sparks), and critical (`kriticky`). Use Piskel or Aseprite. SVG artwork can also be exported as 32 × 32 or 64 × 64 PNGs.

## Order of work

1. Push a rough map with the correct layers and objects so Tomas can test integration.
2. Finish the map artwork with the chosen pack.
3. Draw the doctor's walk cycles, the NPCs, then the server and switchboard states and animations.

## Verification

- Open the map in Tiled and check that all images load and interaction objects have `typ`, `ciel`, and `nazov`.
- Ask Tomas to confirm the map loads in the game and that collision geometry prevents walking through walls.

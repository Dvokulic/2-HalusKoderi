---
name: demo-ui
description: Develop the Phaser 3 game engine in web/ including keyboard movement, collisions, Tiled rooms, E interactions, character animation, HTML dialogs, and API integration. Use for gameplay or UI changes. Role C (Tomas).
---

# Game engine (Phaser 3)

- `web/lib/phaser.min.js` contains the bundled Phaser 3 runtime. The game does not load Phaser from a CDN.
- `web/hra/rooms.js` renders one room at a time, handles movement and animation, and reads the map and assets supplied by Martin.
- `web/hra/controls.js` connects the room game to the HTML dialogs and game actions. `web/hra/copy.js` reads `web/texty/hlasky.json` for text supplied by Patrik. Keep user-facing text in English.
- See `web/mapa/PRECHODY.md` for room, door, and walk animation data and `web/mapa/AMBULANCIA.md` for the consulting room entrance and chair.
- Run `uvicorn hra.server:app --reload --port 8000` and open http://localhost:8000. See `TIM.md` for the API. Ask David through `ziadosti/` if the frontend needs a backend change. Use the existing game state, time, scoring, and API calls in `web/hra.js`.

## Controls and presentation

- WASD or arrow keys move the doctor. E interacts. I or Tab opens the notebook. Esc closes a dialog.
- Show a prompt near each usable interaction. Pause player movement while a dialog is open.
- Use the authored waypoints and foot anchors during scripted walks. Patient consultation becomes available after the patient is seated.
- At a door, show only other rooms as destinations. Open the door, animate the doctor walking through it, and switch the room while the screen is dark.
- Match examination stations to the current patient's `prop` values. Use the notebook for findings and the results screen for the comparison with the rival and the optimal approach.

## Verification

- Play a full case with the keyboard and check the browser console for errors.
- Run `python -m pytest` before committing.

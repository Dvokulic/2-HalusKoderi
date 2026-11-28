# Patient artwork

[manifest.json](manifest.json) lists the seven SVGs by stable **case ID**, including separate artwork for Jana and Mr. Ondrej, who share the human patient type. See them together in [preview.html](preview.html).

Each entry supplies its SVG path relative to the manifest, intrinsic width and height, a ground anchor in source pixels, and its placement mode. Use `anchor.x / width` and `anchor.y / height` as normalized origins. The nested `arrival` object provides the artwork and origin from the moment the entrance opens. Use `arrival.flipX` for Eva so the nose points into the room during arrival.

- **`chair`** is a seated pose facing the doctor. It aligns to the patient chair anchor. These poses are for the end of the arrival sequence.
- **`floor`** is a stationary rig, vehicle, or anthropomorphic object. Place it in the clear area in front of the patient chair. The electric car is wider by design; use a scale appropriate to the room and keep the doorway clear.

Jana and Ondrej have distinct standing arrival and seated consultation poses. The other five cases use the same SVG for arrival and consultation. The engine supplies movement along the existing entrance route.

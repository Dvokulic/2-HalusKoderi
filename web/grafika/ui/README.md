# Consulting room interface

Open [preview.html](preview.html) to see the conversation panel, case status strip and notebook drawer together. The notebook tab at the bottom right opens the sample findings. The conversation header collapses the sample dialogue. These are visual preview controls; the live game uses its own state and handlers.

[interactions.html](interactions.html) previews the interview, examinations, archive, team consultation, diagnosis, medical log, door and chair choices, and case review. Choose a tab with the mouse or use Left/Right while a tab is focused. The shared clinical card is a visual reference; read live data and connect actions through the existing game controls.

- **Status strip:** keep the doctor's name, move count, amount spent, consultations and elapsed time. Show the rival's latest action and progress separately. The mock values are examples, not game defaults.
- **Conversation:** dock the panel low on the left so the room and both characters remain visible. Show the speaker, their latest reply, suggested questions and a free-text field. In the game, wire the existing prompts and input to these visual states.
- **Medical log:** keep the blue cover tab against the lower right of the room. Use the [visit form](interactions.html#log) and [shared styles](visit-log.css) for the open state. Show patient and doctor, location, elapsed game time, and a reason for the visit from live data. Number the actual findings in the order recorded. Label their sources when available; keep an empty ruled findings area until the first entry. Notes are optional and should use only existing case data. Keep the existing click, keyboard, and close controls.
- **Tab artwork:** use [medical-log-tab.svg](medical-log-tab.svg) as the background of a native button. Keep the label and count as readable HTML. Position the button over the lower-right edge of the room so it remains visible with the journal closed.
- **Small screens:** stack the conversation under the scenery and let the drawer expand above its tab. Keep the bottom-right tab separate from the conversation controls.

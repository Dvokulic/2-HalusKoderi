# Consulting room interface

Open [preview.html](preview.html) to see the conversation panel, case status strip and notebook drawer together. The notebook tab at the bottom right opens the sample findings. The conversation header collapses the sample dialogue. These are visual preview controls; the live game uses its own state and handlers.

- **Status strip:** keep the doctor's name, move count, amount spent, consultations and elapsed time. Show the rival's latest action and progress separately. The mock values are examples, not game defaults.
- **Conversation:** dock the panel low on the left so the room and both characters remain visible. Show the speaker, their latest reply, suggested questions and a free-text field. In the game, wire the existing prompts and input to these visual states.
- **Medical log:** place the blue cover tab against the lower right of the room. Clicking or activating it from the keyboard opens the journal. Show the patient, author, and reason for the visit, then list the recorded findings in order. Show their source and time if available. Use an optional “Why it matters” field only for context already earned during the investigation. Keep the existing empty state and keyboard shortcut.
- **Tab artwork:** use [medical-log-tab.svg](medical-log-tab.svg) as the background of a native button. Keep the label and count as readable HTML. Position the button over the lower-right edge of the room so it remains visible with the journal closed.
- **Small screens:** stack the conversation under the scenery and let the drawer expand above its tab. Keep the bottom-right tab separate from the conversation controls.

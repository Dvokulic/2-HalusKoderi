# Consulting room interface

Open [preview.html](preview.html) to see the conversation panel, case status strip and notebook drawer together. The notebook tab at the bottom right opens the sample findings. The conversation header collapses the sample dialogue. These are visual preview controls; the live game uses its own state and handlers.

- **Status strip:** keep the doctor's name, move count, amount spent, consultations and elapsed time. Show the rival's latest action and progress separately. The mock values are examples, not game defaults.
- **Conversation:** dock the panel low on the left so the room and both characters remain visible. Show the speaker, their latest reply, suggested questions and a free-text field. In the game, wire the existing prompts and input to these visual states.
- **Notebook:** let the visible tab sit against the lower right edge of the room. Clicking it or activating it from the keyboard opens or closes the paper drawer. Use the actual findings and existing empty state. The game can keep its notebook shortcut. The tab's count is the number of findings, not the number of unread entries.
- **Small screens:** stack the conversation under the scenery and let the drawer expand above its tab. Keep the bottom-right tab separate from the conversation controls.

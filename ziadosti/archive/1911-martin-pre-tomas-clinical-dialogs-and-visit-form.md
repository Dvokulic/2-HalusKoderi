# Apply the clinical interaction designs to the live game
- From: Martin · To: Tomas · Time: 19:11
- Status: ✅ done

## What I need

- Apply the visual direction from [the interaction preview](../web/grafika/ui/interactions.html) to the live game. Prioritise the patient interview and medical team: show the case portrait instead of the large emoji, keep the patient chart, questions and answers, and make the selected specialist, finding, and consultation depth clear.
- Apply the same clinical panel layout to examinations, archive records, diagnosis, room and chair choices, and results. Keep the current costs, inputs, action handlers and keyboard controls.
- Keep the existing bottom-right **Medical log** tab, its live count, and click and keyboard behaviour. Change the open view to the [Doctor’s Visit Log form](../web/grafika/ui/interactions.html#log) using [visit-log.css](../web/grafika/ui/visit-log.css). Populate it from the existing game data, and render an empty findings area before the player records anything. Do not invent real appointment times, findings, or prescriptions.

## Why

The illustrated room and live notebook tab are integrated, but the interview, team, and other dialogues still render the old templates. The preview and these styles are the design reference for the live windows.

## Answer (written by the recipient)

Implemented in `6600a0d`. The live interview uses the case portrait, chart, questions, and replies. The consultation panel shows and sends the selected specialist, finding, hypothesis, and depth. Examinations, archive, diagnosis, room and chair choices, and results use the same clinical palette and panel layout.

The Medical Log tab retains its live count, click action, and shortcuts. The visit form uses the existing case data and lists only recorded findings, in order. Verified an empty and populated log, narrow viewport layout, consultation API payload, and the flow through diagnosis and results in Edge.

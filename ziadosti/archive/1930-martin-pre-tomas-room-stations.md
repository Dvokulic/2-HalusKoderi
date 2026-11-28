# Attach room interactions to the equipment and staff
- From: Martin · To: Tomas
- Status: ✅ done

## What I need

- Read [room-stations.json](../web/mapa/room-stations.json) in the room engine. The coordinates are local to each room. Draw compact contextual interaction prompts at each `marker` and use `approach` as the existing proximity target. The painted devices are already part of the backgrounds.
- Match a station's `props` against the current case. At the measuring console, pass through every matching examination type so logs, smart scans and analyzer options remain distinguishable when several are available. Keep the case-specific exam labels, costs and filters. Keep a usable fallback for cases with an unrecognized prop.
- Display each staff SVG at its `feet` position with origin `(0.5, 190 / 206)` and preserve its 144:206 aspect ratio at the listed height. Use the existing team consultation and diagnosis actions at their respective stations. Give staff and their prompts the room-object lifecycle so they disappear on room changes.
- Replace the rectangular placeholders in these rooms once the corresponding art and contextual prompts are in place. The [room art preview](../web/grafika/rooms/station-preview.html) shows the intended placements.

## Answer (written by the recipient)

Implemented in `7392a51`. Station labels use the map markers and show the E prompt when the doctor reaches the approach point. The measuring console lists every matching exam with its own case label and cost. Unmatched exams remain available at a fallback station. Staff use the supplied art, foot anchors, and heights and are recreated only in their own rooms. Verified station proximity, multiple console options, fallback, archive, consultation, and diagnosis in Edge.

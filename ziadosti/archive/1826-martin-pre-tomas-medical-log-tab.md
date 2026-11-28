# Add the medical log tab to the live room
- From: Martin · To: Tomas · Time: 18:26
- Status: ✅ done

## What I need

- Place a visible, clickable **Medical log** tab at the bottom-right edge of the room. Reuse [the tab art](../web/grafika/ui/medical-log-tab.svg) and the look of the [preview](../web/grafika/ui/preview.html).
- Wire the tab to the existing notebook state and render actual findings in the journal. Keep the existing keyboard shortcut and allow the journal to close. The tab should stay visible with the journal closed, including when there are no findings.

## Why

The medical log is currently visible only in the standalone preview. In the live game the player cannot discover or open it with the mouse. [Design notes](../web/grafika/ui/README.md).

## Answer (written by the recipient)

Implemented in `f4c2955`. The Medical log button uses the supplied artwork, shows the live finding count, and opens the existing journal. The journal displays the case details, findings in the order they were recorded, and the empty state when appropriate. Verified mouse access, I, closing, and a real finding in Edge.

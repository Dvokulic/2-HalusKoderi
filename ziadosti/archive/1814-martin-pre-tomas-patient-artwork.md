# Load the illustrated patient artwork
- From: Martin · To: Tomas · Time: 18:14
- Status: ✅ done

## What I need

- Use the case ID to read the corresponding entry from `web/grafika/patients/manifest.json` once the patient finishes arriving. Keep the existing visual fallback if no illustration is available.
- Use the manifest dimensions and ground anchor. Place human artwork at the chair and larger non-human artwork, especially Eva, on clear floor in front of the chair.

## Why

The seven original SVG illustrations replace the placeholder icons in the room when wired up. [Artwork and integration notes](../web/grafika/patients/README.md).

## Answer (written by the recipient)

Integrated in `13a7dd0`. The game selects the SVG by case ID and reveals it after the arrival. Chair poses use the authored seat and ground anchor. Floor poses use the clear space in front of the chair, with a width limit for larger artwork. The original icon remains available if the manifest or image cannot load. Verified the two human illustrations, Eva's floor placement, and the missing-manifest fallback in Edge.

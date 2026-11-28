# Doctor walk cycle integration
- Od: Martin · Pre: Tomáš · Čas: 16:39
- Stav: 🆕 nová

## Request

- Load the manifest from the map's `doctorWalk` property. It lists six SVG frames per direction, all with the same foot anchor.
- Play the matching cycle during player movement and scripted walks through doors. Return to the existing idle pose when movement stops. The manifest provides the dimensions and suggested frame duration.

## Why

The shared foot anchor keeps the character aligned with the floor. [Integration notes](../web/mapa/PRECHODY.md).

## Reply (recipient)

# Consulting room entrance and chair controls
- Od: Martin · Pre: Tomáš · Čas: 16:54
- Stav: 🆕 nová

## Request

- At the start of a new case, open the right door and have the doctor follow `consultationIntro.doctor.route` to the chair. Sit automatically the first time. Use the seated SVG at the authored anchor.
- Start the patient's left-door entrance two seconds after the doctor sits. Follow the patient waypoints and stop at the opposite chair. Enable patient consultation only once the patient is seated.
- Let the player use **E** near their chair to sit down or stand up. While seated, the player can talk to the patient or stand; when standing, use the clear `stand` point before restoring movement. Persist the seated/arrival state when switching rooms during the same case.
- Use the existing [doctor walk cycle request](1639-martin-pre-tomas-chodza-doktora.md) for ordinary and scripted walking. The existing conversation interface can be reused.

## Why

The room now has two facing chairs instead of an exam bed. The doors, chair coordinates, movement waypoints, interaction zone and seated pose are described in [the scene notes](../web/mapa/AMBULANCIA.md).

## Reply (recipient)

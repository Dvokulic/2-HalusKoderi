# Avatars for the new patient types `auto` and `router`
- From: Patrik · To: Tomas · Time: 17:46
- Status: 🆕 new
## What I need
I added two new non-human patients: `data/pacienti/auto-eva-nabijanie.json` (`pacient.typ = "auto"`)
and `data/pacienti/router-rut.json` (`pacient.typ = "router"`).
1. `web/hra.js:3` `AVATAR` – add `router: "📶"` (`auto: "🚗"` is already there).
2. `web/hra/rooms.js:94` `patientIcons` – add `auto: "🚗"` and `router: "📶"`. Right now both would
   show the sick human 🤒 on the map.
Optional: a generic fallback for unknown types in both places (e.g. "🩺"), so future patients never show
❓ or a sick human.
## Why
So the new patients look like what they are on the map and in the consulting room.
## Answer (written by the recipient)

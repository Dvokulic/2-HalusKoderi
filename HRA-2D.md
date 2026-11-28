# 🎮 Plan: a 2D game with movement around the hospital (top-down view)

> **Status: PLANNED, none of this is built yet.** Mechanics, AI and scoring are in [`HRA.md`](HRA.md)
> and already work in the code (the backend doesn't change). This is **what the game world and controls
> will look like**, and who does what.

## How it should feel
A pixel-art 2D top-down game (like Stardew Valley / Pokemon). **You walk the doctor around the whole
hospital**, approach a person or object, a **"[E] Talk"** prompt appears, and you press E. The camera follows you.
```
┌──────────── HOSPITAL (top-down view) ────────────┐
│ ┌─CLINIC─────┐   ┌─EXAM ROOM───┐  ┌─ARCHIVE─┐  │
│ │  🪑 🤒     │   │ [CT] [LAB]  │  │ ▤ ▤ ▤ ▤ │  │
│ │   desk  👷 │   │  👩‍🔬        │  │   🧓    │  │
│ └────┬───────┘   └──────┬──────┘  └────┬────┘  │
│ ═════╧══════ HALLWAY ═══╧══════════════╧═════  │
│      📺 TV       🧑‍⚕️ ← you (WASD)      ⏱  🪧     │
│ ═════╤═════════════════════╤════════════════   │
│ ┌─MEETING ROOM──┐   ┌─HEAD DOCTOR─┐            │
│ │ 🧑‍⚕️ 🔎 😈  ⬜   │   │  📋 👴       │            │
│ └───────────────┘   └─────────────┘            │
└────────────────────────────────────────────────┘
   [E] Talk to the patient
```

## Controls
| Key | Action |
|---|---|
| **WASD / arrows** | movement (collisions with walls and furniture). **Keyboard only, no mouse movement.** |
| **E** | interact with the person / object you're standing next to |
| **I** / **Tab** | inventory = notebook of findings |
| **Esc** | close the dialog |
| **H** (debug) | show interaction zones |

## Who and what is in the hospital
| Room | People and things | Interaction -> existing API |
|---|---|---|
| 🪑 Clinic | the **patient** (by type: human, server, switchboard...) · the **escort** (a colleague, a coworker...) · a chart on the desk | dialogue with question choices + a free-text question (`/api/akcia`, `/api/otazka`) · the escort gives their (wrong) opinion · read the chart |
| 🔬 Exam room | **devices** (thermal camera, CT, lab, SMART scanner...) · a lab technician | a device = an exam, shows cost and time, confirm (`/api/akcia`) · the lab technician jokes around |
| 🗄️ Archive | **cabinets / binders** · an archivist | a cabinet = an archive record (`/api/akcia`) |
| 👨‍⚕️ Meeting room | **Diagnostician, Detective, Skeptic** · a whiteboard | dialogue with a level choice 💡/💡💡/💡💡💡 (`/api/tim`) · **"show a finding"** from the inventory · the whiteboard = write your hypothesis |
| 👴 Head doctor | the head doctor · a form | make the diagnosis (`/api/diagnoza`) -> results screen |
| 🚪 Hallway | **TV** · a clock · a notice board | the TV reports the rival's moves ("Breaking news: St. Moriarty's Hospital has ordered a CT!") · time remaining · leaderboard |

- **Devices by patient:** in the patient data, every exam gets a `prop` field (e.g. `"termokamera"`).
  The map has more devices than any one patient uses; only the ones that patient actually has are active (lit up, interactable).
- **Time only passes on actions** (as now). Walking doesn't cost time, so nobody stresses over the controls.
- **Patient arrival:** at the start of the game the patient **walks in through the hallway door** (a walking
  animation), reaches their spot in the clinic, and sits down. Only then can you talk to them.
- **Patient state** (ok / bad / critical) changes as time runs out: a different sprite and a "😵" bubble.

## Tech
**The game world (canvas) + UI in HTML on top of it.** Dialogs, the inventory, the HUD, and the results
screen are HTML windows; most of the logic carries over from the current `web/hra.js`.

| Part | Tool |
|---|---|
| Game engine | **Phaser 3** (a JS framework for 2D games: movement, collisions, camera, animations, Tiled maps). We keep `phaser.min.js` in `web/lib/`, not from a CDN. |
| Hospital map | **Tiled** (free, a clickable map editor) -> export to JSON -> Phaser loads it directly |
| Art | free pixel-art packs under a **CC0** license (no restrictions) or one that allows free use. Candidates below. |
| Backend | unchanged (`hra/server.py`), just adds "show a finding" to `/api/tim` |

### Art candidates (D picks one and checks the license)
- **MetroCity: Free Top Down Interior Asset Pack** (itch.io, JIK-A-4): modern interiors, CC0 license
- **Pixel Hospital Tileset 32x32** (itch.io, jackburton84): hospital beds, monitors, IV drips, carts. The author says free for commercial use too, but the license needs checking.
- **Kenney: Roguelike Indoor pack + Roguelike Characters** (kenney.nl): furniture and characters, CC0
- Rule: **one tile size** (ideally 32x32), matching colors, licenses written down in `web/grafika/LICENCIE.md`.
- The "server" and "switchboard" patients won't be in any pack. **We'll draw them ourselves** (32x32 pixel art in Piskel or Aseprite, or via AI as SVG -> PNG).

### Map <-> engine interface (so D and C don't wait on each other)
In the Tiled map `web/mapa/nemocnica.json`:
- layers: `podlaha` (floor), `steny` (walls, property `kolizia: true`), `nabytok` (furniture, collision), `nad` (things rendered above the player)
- an object layer **`interakcie`**, each object (a rectangle) has properties:
  ```
  typ:    pacient | sprievod | karta | pristroj | archiv | doktor | tabula | primar | tv | hodiny | nastenka | npc
  ciel:   e.g. "termokamera" (prop), "detektiv", "laborantka"
  nazov:  prompt text, e.g. "Look at the thermal camera"
  ```
- object **`start`** = where the player appears, object **`pacient_vchod`** = the door the patient enters through, object **`pacient_miesto`** = where the patient sits.
- C can start right away with a **test map made of colored rectangles**. Once D delivers the finished map, it's just a file swap.

---

## 👥 Task breakdown

How to get started step by step: **[`TIM.md`](TIM.md)**.

| Who | AI | Task | Files |
|---|---|---|---|
| **A: David** | Claude | AI characters and backend: Perun, "show a finding" in `/api/tim`, rival and optimum (`hra.autopilot`), eval, **Devpost**, wiring parts together | `hra/`, `vysledky/` |
| **B: Patrik** | Claude | **Content and humor:** patients, the `prop` field, NPC dialogue and lines (lab technician, archivist, head doctor, TV news, escort), prompt texts | `data/pacienti/`, `web/texty/` |
| **C: Tomas** | Codex | **Game engine (Phaser):** movement, collisions, camera, [E] interactions, HTML windows (dialog, inventory, HUD, results), API integration | `web/hra/*.js`, `web/index.html`, `web/styl.css` |
| **D: Martin** | Codex | **Art and map:** picking packs and checking licenses, hospital map in Tiled, doctor sprite (4-direction walk), NPCs, server and switchboard patients in 3 states | `web/grafika/`, `web/mapa/` |

### First prompts (when we started building)
**A: David (Claude):**
> Read HRA-2D.md, HRA.md and TIM.md. I'm role A. Hook the game up to Perun (I have the details in .env), check
> that the patient and team answer via the model. Add an optional parameter `nalez` (finding id from the
> inventory) to /api/tim, so the doctor comments on a specific piece of paper, with a test too. Then
> python -m hra.autopilot and python -m hra.eval.

**B: Patrik (Claude):**
> Read HRA-2D.md and HRA.md. I'm role B. Add a `prop` field to every exam in data/pacienti
> (termokamera, ct, laboratorium, smart_sken, logy, analyzator...). Create web/texty/hlasky.json with funny
> NPC lines (lab technician, archivist, head doctor, escort, TV news about the rival) and [E] prompt texts.
> The style is a humorous pixel-art game. Then add 4 patients from the official brief.

**C: Tomas (Codex):**
> Read HRA-2D.md. I'm role C. Build a Phaser 3 game in web/ (save phaser.min.js into web/lib):
> top-down movement with WASD and arrow keys, collisions, camera following the player, loading the Tiled map
> web/mapa/nemocnica.json (format in HRA-2D.md). Keyboard-only controls, no sounds. At the start the patient
> walks in through the door (`pacient_vchod`) and reaches `pacient_miesto`. Until D's map is ready, make a
> test map out of colored rectangles. For an object from the `interakcie` layer, show a "[E] ..." prompt and
> on press open an HTML window: dialog with the patient, an exam, a team consultation, or the diagnosis.
> Use the existing API and logic from web/hra.js. Don't change the backend.

**D: Martin (Codex):**
> Read HRA-2D.md, the Tech section. I'm role D. Check the licenses of the art candidates, pick one matching
> 32x32 set, and write the licenses into web/grafika/LICENCIE.md. Build the hospital map in Tiled (a hallway +
> 5 rooms) with layers and `interakcie` objects exactly per HRA-2D.md, and export it to web/mapa/nemocnica.json.
> Then the doctor sprite (4-direction walk) and the server and switchboard patients in states ok, bad, and critical.

### Order and timing
| When | David | Patrik | Tomas | Martin |
|---|---|---|---|---|
| **by 17:00** | Perun, autopilot, eval, **Devpost submit with the current version** | `prop` + lines | movement + test map + [E] patient dialog | art picked, first map version |
| **evening** | "show a finding", tuning the rival | +3 patients from the brief | all interactions, inventory, HUD, TV | full map, doctor, NPCs |
| **night** | eval on all patients, wiring things together | electrical patients with David | results screen, transitions, patient-arrival animation | server and switchboard patients, states, animations |
| **morning** | numbers for the pitch, final Devpost | pitch script | fixes | screenshots, video |

**Rule:** at 17:00, the **current version** gets submitted to Devpost (it works). The 2D version replaces it
only once the whole thing is playable, at the latest Sunday morning. If it doesn't make it, the current version is the fallback.

## ✅ Decided (Nov 28, 14:45)
- **Keyboard-only controls** (WASD / arrows + E). No mouse movement.
- **No sounds for now.** Maybe later if there's time left.
- **The patient arrives through a door** from the hallway and sits down in the clinic.

## ❓ Still open
- Which patient do we show the judges, and who plays? (we'll decide later)

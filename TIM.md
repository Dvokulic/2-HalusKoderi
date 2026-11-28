# HalušKóderi: who does what and how to start (everyone read this, 5 minutes)

Repo: https://github.com/Dvokulic/2-HalusKoderi · Devpost: `2 - HalušKóderi`
What we're building: **[`HRA-2D.md`](HRA-2D.md)** (a 2D game with movement around the hospital) · mechanics and scoring: **[`HRA.md`](HRA.md)** · tech: **[`PLAN.md`](PLAN.md)**

## 👥 Team
| | Who | AI | Task | Their files | Skill |
|---|---|---|---|---|---|
| **A** | **David** | Claude | AI characters and backend: Perun, "show the finding", rival and optimum, eval, **Devpost**, wiring parts together | `hra/`, `vysledky/`, `tests/` | `ladenie-agenta`, `eval-a-perun` |
| **B** | **Patrik** | Claude | content and humor: patients, `prop` on exams, NPC lines, TV news, prompt texts | `data/pacienti/`, `web/texty/` | `novy-pripad` |
| **C** | **Tomas** | Codex | game engine (Phaser): movement, collisions, camera, [E] interactions, patient arrival, HTML windows, API integration | `web/hra/`, `web/index.html`, `web/styl.css`, `web/lib/` | `demo-ui` |
| **D** | **Martin** | Codex | art and map: asset packs and licenses, map in Tiled, doctor (4-direction walk), NPCs, server and switchboard patients | `web/grafika/`, `web/mapa/` | `grafika-mapa` |

```
                    GitHub repo, main branch <- single source of truth
   ┌──────────────────┬───────────────────┬───────────────────┬──────────────────┐
 David + Claude      Patrik + Claude      Tomas + Codex        Martin + Codex
 backend and AI      patients and text    engine (Phaser)      art and map
   └──────────── Commit + Sync every 20-30 min (odovzdanie skill) ────────────┘
```
Everyone changes **only their own files**. Shared files (`HRA*.md`, `PLAN.md`, `TIM.md`, `AGENTS.md`, `CLAUDE.md`, `requirements.txt`) are changed by David.

## 🚀 Getting started (everyone, ~10 minutes)
1. **GitHub:** send David your **GitHub username** -> you'll get an email invite -> **accept it** (you can't push without it).
2. **Clone the project:** VS Code -> `Ctrl+Shift+P` -> `Git: Clone` -> `https://github.com/Dvokulic/2-HalusKoderi.git`
   (already have it: click **Sync Changes** in Source Control).
3. **Extensions:** VS Code will offer recommended extensions -> **Install**. Sign in to your AI
   (Claude: Claude icon -> your account · Codex: Codex panel -> *Sign in with ChatGPT*).
4. **Run the current game** to see how the logic works (VS Code terminal):
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn hra.server:app --reload --port 8000
   ```
   -> open http://localhost:8000 and play through one patient.
5. **Give your AI its first prompt** from [`HRA-2D.md`](HRA-2D.md) (the "First prompts" section, under your letter).
6. **Every 20-30 minutes:** Source Control -> message `[your-name] what you did` -> **Commit** -> **Sync Changes**
   (or tell your AI "commit and sync this").

### What everyone does first
- **David:** get the Perun API details (start.telit-hackathon2026.com or #ai-help) -> `.env` -> send them to the others **privately**.
  Invite everyone to the repo. **Devpost** at 17:00 with the current version.
- **Patrik:** add `prop` to exams and `web/texty/hlasky.json`. Check electrical patients with David.
- **Tomas:** start right away with a **test map made of colored rectangles**, don't wait for the art.
- **Martin:** install **Tiled** (mapeditor.org, free), download and check the art packs (list in `HRA-2D.md`)
  and give Tomas a **map with layers and `interakcie` objects** first, even if it's ugly. Polish it later.

## 🔌 Interfaces (announce a change in the team chat beforehand)
**1. Patient** (Patrik -> everyone): `data/pacienti/<id>.json`
```json
{"id", "nazov", "domena", "cas_limit": 120,
 "pacient": {"meno", "typ": "clovek|server|rozvadzac|ucet|...", "uvod", "karta": [..], "sprievod"},
 "povaha": "1-2 sentences, how the patient talks (optional, goes into the AI patient's prompt)",
 "nevie": ["things the patient doesn't know (optional, goes into the AI patient's prompt)"],
 "sprievod_reakcie": {"question or exam id": "escort's line right after that action (optional)"},
 "otazky": [{"id", "otazka", "odpoved", "klame": false}],
 "vysetrenia": [{"id", "nazov", "miestnost": "vysetrovna|archiv", "prop": "termokamera", "cena", "cas", "popis", "vysledok", "falosna_stopa": false}],
 "optimalny_postup": ["id", ...],
 "superova_cesta": [{"akcia": "otazka|vysetrenie|archiv", "id", "popis", "istota"}, ..., {"akcia": "diagnoza", "text", "spravne", "istota"}],
 "pravda": {"pricina", "falosna_stopa", "kluc_slova": [..], "rozhodujuce": "id"}}
```
**2. Map** (Martin -> Tomas): `web/mapa/nemocnica.json` from Tiled. Layers and `interakcie` objects are described in `HRA-2D.md`.

**3. API** (David -> Tomas):
| Endpoint | Input | Output |
|---|---|---|
| `GET /api/pacienti` | | `[{id, nazov, domena, typ, meno}]` |
| `GET /api/pacient/{id}` | | public view (no answers, results or truth) + `super` (popis, istota) + `cas_limit`, `urovne_rady`; exams also include an optional `prop` (map device name) |
| `POST /api/akcia` | `{pacient, id}` | `{typ, id, nazov, text, cena, cas, sprievod}` (`sprievod` = a line from `sprievod_reakcie`, or `null`) |
| `POST /api/otazka` | `{pacient, text}` | `{odpoved, otazka_id, sprievod}` (`sprievod` based on `otazka_id`, otherwise `null`) |
| `POST /api/tim` | `{pacient, doktor, videne, hypoteza, uroven 1-3, nalez?}` - `nalez` = optional inventory action id (must be in `videne`, otherwise 400; nonexistent -> 404), the doctor comments on exactly that result | `{doktor, rada, uroven, nalez, cas, trest}` (`nalez` = an id or `null`) |
| `POST /api/diagnoza` | `{pacient, text, akcie, rady:[levels], cas, hrac}` | `{spravne, pravda, ty, super, optimum, ...}` |
| `GET /api/rebricek`, `/api/statistiky` | | top 20, % humans/AI/with team/without team |

## 🔀 How to commit without conflicts
A conflict happens **only when two people change the same file**. So:
1. **Change only your own files** (the Team table above). Need a change in someone else's file? Tell its owner, don't make it yourself.
2. **At the start of work:** Source Control -> **Sync Changes**, so you have everyone else's latest changes.
3. **Meaningful messages:** `[Name] type: what changed`, e.g. `[Martin] art: clinic and hallway map`
   (the AI writes these itself per the `odovzdanie` skill, never "update" or "fix").
4. **Save often, in small pieces:** **Commit -> Sync Changes** every 20-30 minutes. The longer you wait, the bigger the chance of a conflict.
5. **Always Commit first, then Sync.** VS Code in this project is set up so that Sync first pulls everyone else's
   changes and puts yours on top (rebase), so the history stays clean.
6. **Never `git push --force`**, and don't delete other people's files.
7. **Patients (`data/pacienti/`):** only Patrik writes them. David's `python -m hra.autopilot` no longer writes
   into them - it saves the rival's paths and the optimal approach into `data/ai/<id>.json` (takes priority in
   the game, if it exists). Patrik can push his files any time, without waiting for David.
8. **Tomas and Martin** are both inside `web/`, but in different folders: Tomas has `web/hra/`, `index.html`, `styl.css`, `web/lib/`,
   Martin has `web/grafika/` and `web/mapa/`. Only Tomas changes `index.html`.
9. Game results (`vysledky/hraci.jsonl`) are **not saved** to git, everyone keeps their own.

**If a conflict does happen:** VS Code shows the file with highlighted sections and buttons
*Accept Current / Accept Incoming / Accept Both*. If unsure, tell your AI:
*"Resolve the conflict in this file. Don't delete anything from others, keep both changes."* Then **Commit -> Sync**.
If it's in someone else's file, call its owner.

## Rhythm
- **Every 20-30 minutes** Commit + Sync. Tests must pass before a commit (`python -m pytest`).
- **Cross-check every 2 hours:** David and Patrik (Claude) have their AI look at Tomas's and Martin's changes (Codex) and vice versa.
- **16:30** everyone pushes what they have. **17:00** David submits to Devpost.
- Stuck for more than 20 minutes? Say so out loud.

## 📨 Requests
Need a change in someone else's file? Don't make it yourself - open a request per `ziadosti/README.md`.

## Skills
The originals live in `.agents/skills/` (Codex). After editing, run `python scripts/sync_skills.py`, which copies them into `.claude/skills/` (Claude).

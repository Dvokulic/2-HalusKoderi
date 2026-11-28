# HalušKóderi: kto čo robí a ako začať (prečítať každý, 5 minút)

Repozitár: https://github.com/Dvokulic/2-HalusKoderi · Devpost: `2 - HalušKóderi`
Čo staviame: **[`HRA-2D.md`](HRA-2D.md)** (2D hra s pohybom po nemocnici) · mechaniky a bodovanie: **[`HRA.md`](HRA.md)** · technika: **[`PLAN.md`](PLAN.md)**

## 👥 Tím
| | Kto | AI | Úloha | Jeho súbory | Skill |
|---|---|---|---|---|---|
| **A** | **Dávid** | Claude | AI postavy a backend: Perun, „ukáž nález“, súper a optimum, eval, **Devpost**, spájanie častí | `hra/`, `vysledky/`, `tests/` | `ladenie-agenta`, `eval-a-perun` |
| **B** | **Patrik** | Claude | obsah a humor: pacienti, `prop` pri vyšetreniach, hlášky NPC, TV správy, texty výziev | `data/pacienti/`, `web/texty/` | `novy-pripad` |
| **C** | **Tomáš** | Codex | herný engine (Phaser): pohyb, kolízie, kamera, interakcie [E], príchod pacienta, HTML okná, napojenie na API | `web/hra/`, `web/index.html`, `web/styl.css`, `web/lib/` | `demo-ui` |
| **D** | **Martin** | Codex | grafika a mapa: balíky a licencie, mapa v Tiled, doktor (chôdza 4 smery), NPC, pacienti server a rozvádzač | `web/grafika/`, `web/mapa/` | `grafika-mapa` |

```
                    GitHub repo, vetva main ← jediný zdroj pravdy
   ┌──────────────────┬───────────────────┬───────────────────┬──────────────────┐
 Dávid + Claude     Patrik + Claude      Tomáš + Codex       Martin + Codex
 backend a AI       pacienti a texty     engine (Phaser)     grafika a mapa
   └──────────── Commit + Sync každých 20–30 min (skill odovzdanie) ────────────┘
```
Každý mení **len svoje súbory**. Spoločné (`HRA*.md`, `PLAN.md`, `TIM.md`, `AGENTS.md`, `CLAUDE.md`, `requirements.txt`) mení Dávid.

## 🚀 Ako začať (každý, cca 10 minút)
1. **GitHub:** pošli Dávidovi svoje **GitHub meno** → príde ti pozvánka e-mailom → **prijmi ju** (bez nej nemôžeš pushovať).
2. **Stiahni projekt:** VS Code → `Ctrl+Shift+P` → `Git: Clone` → `https://github.com/Dvokulic/2-HalusKoderi.git`
   (kto ho už má: v Source Control klikni **Sync Changes**).
3. **Rozšírenia:** VS Code ponúkne odporúčané rozšírenia → **Install**. Prihlás sa do svojho AI
   (Claude: ikona Claude → svoj účet · Codex: panel Codex → *Sign in with ChatGPT*).
4. **Spusti terajšiu hru**, aby si videl, ako funguje logika (terminál vo VS Code):
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn hra.server:app --reload --port 8000
   ```
   → otvor http://localhost:8000 a zahraj si jedného pacienta.
5. **Daj svojmu AI prvý prompt** z [`HRA-2D.md`](HRA-2D.md) (časť Prvé prompty, podľa svojho písmena).
6. **Každých 20–30 minút:** Source Control → správa `[tvoje-meno] čo si spravil` → **Commit** → **Sync Changes**
   (alebo povedz svojmu AI „odovzdaj to“).

### Čo robí kto ako prvé
- **Dávid:** zožeň údaje k Perun API (start.telit-hackathon2026.com alebo #ai-help) → `.env` → pošli ich ostatným **súkromne**.
  Pozvi kolegov do repozitára. O 17:00 **Devpost** so súčasnou verziou.
- **Patrik:** doplň `prop` k vyšetreniam a `web/texty/hlasky.json`. Elektro pacientov konzultuj s Dávidom.
- **Tomáš:** začni hneď s **testovacou mapou z farebných obdĺžnikov**, na grafiku nečakaj.
- **Martin:** nainštaluj **Tiled** (mapeditor.org, zadarmo), stiahni a over grafické balíky (zoznam v `HRA-2D.md`)
  a ako prvé daj Tomášovi **mapu s vrstvami a objektmi `interakcie`**, aj keby bola škaredá. Krásu doladíš potom.

## 🔌 Rozhrania (zmenu vopred ohlásiť v tímovom chate)
**1. Pacient** (Patrik → všetci): `data/pacienti/<id>.json`
```json
{"id", "nazov", "domena", "cas_limit": 120,
 "pacient": {"meno", "typ": "clovek|server|rozvadzac|ucet|...", "uvod", "karta": [..], "sprievod"},
 "povaha": "1-2 vety, ako pacient rozpráva (voliteľné, do promptu AI pacienta)",
 "nevie": ["veci, ktoré pacient nevie (voliteľné, do promptu AI pacienta)"],
 "sprievod_reakcie": {"id otázky alebo vyšetrenia": "hláška sprievodu hneď po tej akcii (voliteľné)"},
 "otazky": [{"id", "otazka", "odpoved", "klame": false}],
 "vysetrenia": [{"id", "nazov", "miestnost": "vysetrovna|archiv", "prop": "termokamera", "cena", "cas", "popis", "vysledok", "falosna_stopa": false}],
 "optimalny_postup": ["id", ...],
 "superova_cesta": [{"akcia": "otazka|vysetrenie|archiv", "id", "popis", "istota"}, ..., {"akcia": "diagnoza", "text", "spravne", "istota"}],
 "pravda": {"pricina", "falosna_stopa", "kluc_slova": [..], "rozhodujuce": "id"}}
```
**2. Mapa** (Martin → Tomáš): `web/mapa/nemocnica.json` z Tiled. Vrstvy a objekty `interakcie` sú popísané v `HRA-2D.md`.

**3. API** (Dávid → Tomáš):
| Endpoint | Vstup | Výstup |
|---|---|---|
| `GET /api/pacienti` | | `[{id, nazov, domena, typ, meno}]` |
| `GET /api/pacient/{id}` | | verejný pohľad (bez odpovedí, výsledkov a pravdy) + `super` (popis, istota) + `cas_limit`, `urovne_rady`; vyšetrenia obsahujú aj voliteľné `prop` (názov prístroja na mape) |
| `POST /api/akcia` | `{pacient, id}` | `{typ, id, nazov, text, cena, cas, sprievod}` (`sprievod` = hláška z `sprievod_reakcie` alebo `null`) |
| `POST /api/otazka` | `{pacient, text}` | `{odpoved, otazka_id, sprievod}` (`sprievod` podľa `otazka_id`, inak `null`) |
| `POST /api/tim` | `{pacient, doktor, videne, hypoteza, uroven 1-3, nalez?}` – `nalez` = voliteľné id akcie z inventára (musí byť vo `videne`, inak 400; neexistujúce 404), doktor komentuje práve ten výsledok | `{doktor, rada, uroven, nalez, cas, trest}` (`nalez` = id alebo `null`) |
| `POST /api/diagnoza` | `{pacient, text, akcie, rady:[úrovne], cas, hrac}` | `{spravne, pravda, ty, super, optimum, ...}` |
| `GET /api/rebricek`, `/api/statistiky` | | top 20, % ľudia/AI/s tímom/bez tímu |

## 🔀 Ako commitovať bez konfliktov
Konflikt vznikne **len vtedy, keď dvaja zmenia ten istý súbor**. Preto:
1. **Meň len svoje súbory** (tabuľka Tím hore). Potrebuješ zmenu v cudzom súbore? Napíš to jeho majiteľovi, nerob ju sám.
2. **Na začiatku práce:** Source Control → **Sync Changes**, aby si mal najnovšie zmeny ostatných.
3. **Zmysluplné správy:** `[Meno] typ: čo sa zmenilo`, napr. `[Martin] grafika: mapa ambulancie a chodby`
   (AI ich píše samo podľa skillu `odovzdanie`, nikdy „update“ alebo „fix“).
4. **Ukladaj často a po malých kúskoch:** každých 20–30 minút **Commit → Sync Changes**. Čím dlhšie čakáš, tým väčšia šanca na konflikt.
5. **Vždy najprv Commit, potom Sync.** VS Code je v tomto projekte nastavený tak, že pri Sync najprv stiahne cudzie zmeny
   a tvoje dá navrch (rebase), takže história ostane čistá.
6. **Nikdy `git push --force`** a nemaž cudzie súbory.
7. **Pacienti (`data/pacienti/`):** píše ich len Patrik. Dávidov `python -m hra.autopilot` do nich už NEZAPISUJE –
   súperove cesty a optimálny postup ukladá do `data/ai/<id>.json` (má pri hre prednosť, ak existuje).
   Patrik môže pushovať svoje súbory kedykoľvek, bez čakania na Dávida.
8. **Tomáš a Martin** sú obaja vo `web/`, ale v iných priečinkoch: Tomáš `web/hra/`, `index.html`, `styl.css`, `web/lib/`,
   Martin `web/grafika/` a `web/mapa/`. `index.html` mení len Tomáš.
9. Výsledky hier (`vysledky/hraci.jsonl`) sa do gitu **neukladajú**, každý ich má len u seba.

**Keď konflikt predsa nastane:** VS Code ukáže súbor so zvýraznenými časťami a tlačidlami
*Accept Current / Accept Incoming / Accept Both*. Ak si nie si istý, povedz svojmu AI:
*„Vyrieš konflikt v tomto súbore. Nič od ostatných nemaž, zachovaj obe zmeny.“* Potom **Commit → Sync**.
Ak je to v cudzom súbore, zavolaj jeho majiteľa.

## Rytmus
- **Každých 20–30 minút** Commit + Sync. Pred commitom musia prejsť testy (`python -m pytest`).
- **Krížová kontrola každé 2 hodiny:** Dávid a Patrik (Claude) nechajú svoje AI pozrieť zmeny Tomáša a Martina (Codex) a naopak.
- **16:30** všetci pushnú, čo majú. **17:00** Dávid odovzdá Devpost.
- Zaseknutý viac ako 20 minút? Povedz to nahlas.

## 📨 Žiadosti
Potrebuješ zmenu v cudzom súbore? Nerob ju sám – vytvor žiadosť podľa `ziadosti/README.md`.

## Skilly
Originály sú v `.agents/skills/` (Codex). Po úprave spusti `python scripts/sync_skills.py`, ktorý ich skopíruje do `.claude/skills/` (Claude).

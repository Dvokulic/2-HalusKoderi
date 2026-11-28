# HalušKóderi: ako pracujeme ako tím (prečítať každý, 3 minúty)

Repozitár: `2-HalusKoderi` · Devpost submission: `2 - HalušKóderi`
Čo staviame: **[`HRA.md`](HRA.md)** (návrh hry) · technika: **[`PLAN.md`](PLAN.md)**

> ⚠️ **Plánujeme 2D hru s pohybom po nemocnici (pohľad zhora)** s novým rozdelením úloh: A = AI a backend,
> B = obsah a humor, C = herný engine (Phaser), D = grafika a mapa. Pozri **[`HRA-2D.md`](HRA-2D.md)**.
> Platí, keď sa tím dohodne. Dovtedy platí rozdelenie nižšie.

## Princíp
```
                 GitHub repo, vetva main ← jediný zdroj pravdy
     ┌─────────────────┬──────────────────┬─────────────────┬─────────────────┐
  A + Claude         B + Claude          C + Codex         D + Codex
  hra/ai.py          data/pacienti/      web/              hra/server.py, llm.py
  hra/autopilot.py                       (index, js, css)  hra/eval.py, skore.py
     └────────────── Commit + Sync každých 20–30 min (skill odovzdanie) ───────────┘
```
- Každý riadi **svoje AI vo VS Code** a mení **len svoje súbory**. Všetci v `main`, bez vetiev.
- AI vie, ako pracovať, z `AGENTS.md` / `CLAUDE.md` a zo skillov (`.agents/skills`, `.claude/skills`).
- Kým sa nemenia **rozhrania** (nižšie), nikto na nikoho nečaká.
- Hra beží aj **bez API kľúča** (mock režim), takže UI a pacientov môžete robiť hneď.

## Kto čo robí a prvý prompt pre AI

### A: Dávid (Claude) · `hra/ai.py`, `hra/autopilot.py` · skill `ladenie-agenta`
AI postavy: pacient, tím doktorov (3 úrovne), súper a optimálny postup.
> Prečítaj HRA.md, PLAN.md, TIM.md a skill ladenie-agenta. Som rola A. Keď je v .env Perun,
> spusti `python -m hra.autopilot` a `python -m hra.eval`, pozri, kde súper zlyháva alebo
> naletí na falošnú stopu, a vylepši prompty v hra/autopilot.py a hra/ai.py bez ladenia
> na konkrétneho pacienta. Pri každej zmene zmeraj pred a po.

### B: Pacienti (Claude) · `data/pacienti/` · skill `novy-pripad`
Zábavní, zákerní pacienti. Toto je obsah hry aj dáta pre eval.
> Prečítaj HRA.md, TIM.md a skill novy-pripad. Som rola B. Vytvor 4 pacientov podľa
> oficiálnych scenárov zo zadania (bankový účet VIP klienta, firemná sieť s DNS tunelovaním,
> pacient s atropínovými kvapkami, dátové centrum s vibráciami klimatizácie) vo formáte
> data/pacienti. Každý musí mať klamúcu odpoveď, falošnú stopu a optimálny postup.
> Over cez python -m pytest.

Potom elektro pacienti s Dávidom (uvoľnený spoj, RCD pri daždi…).

### C: Hra (Codex) · `web/` · skill `demo-ui`
Aby to vyzeralo a hralo sa ako Polda.
> Prečítaj HRA.md, TIM.md a skill demo-ui. Som rola C. Vylepši web/: nakresli SVG postavy
> pacientov podľa typu (človek, server, rozvádzač, účet) s výrazom podľa stavu, pozadia miestností
> a animáciu príchodu pacienta do ambulancie. Backend ani API nemeň. Over, že hra beží:
> uvicorn hra.server:app --port 8000.

### D: Backend, Perun, čísla, Devpost (Codex) · `hra/server.py`, `hra/llm.py`, `hra/eval.py`, `hra/skore.py` · skill `eval-a-perun`
> Prečítaj PLAN.md, TIM.md a skill eval-a-perun. Som rola D. Pomôž mi napojiť sa na Perun API
> (údaje mám), vypíš dostupné modely, over volanie a skontroluj, že AI pacient a tím odpovedajú
> v hre. Potom pridaj do hry QR kód s adresou servera pre ostatných hráčov.

Hneď ako Perun funguje, **pošli ostatným obsah `.env` súkromne** (nie do gitu).
**17:00:** prvý submit na Devpost.

## Rozhrania (zmenu vopred ohlásiť v tímovom chate)
**1. Pacient** (B → všetci): `data/pacienti/<id>.json`
```json
{"id", "nazov", "domena", "cas_limit": 120,
 "pacient": {"meno", "typ": "clovek|server|rozvadzac|ucet|...", "uvod", "karta": [..], "sprievod"},
 "otazky": [{"id", "otazka", "odpoved", "klame": false}],
 "vysetrenia": [{"id", "nazov", "miestnost": "vysetrovna|archiv", "cena", "cas", "popis", "vysledok", "falosna_stopa": false}],
 "optimalny_postup": ["id", ...],
 "superova_cesta": [{"akcia": "otazka|vysetrenie|archiv", "id", "popis", "istota"}, ..., {"akcia": "diagnoza", "text", "spravne", "istota"}],
 "pravda": {"pricina", "falosna_stopa", "kluc_slova": [..], "rozhodujuce": "id"}}
```
**2. API** (D → C):
| Endpoint | Vstup | Výstup |
|---|---|---|
| `GET /api/pacienti` | | `[{id, nazov, domena, typ, meno}]` |
| `GET /api/pacient/{id}` | | verejný pohľad (bez odpovedí, výsledkov a pravdy) + `super` (popis, istota) + `cas_limit`, `urovne_rady` |
| `POST /api/akcia` | `{pacient, id}` | `{typ, id, nazov, text, cena, cas}` |
| `POST /api/otazka` | `{pacient, text}` | `{odpoved, otazka_id}` |
| `POST /api/tim` | `{pacient, doktor, videne, hypoteza, uroven 1-3}` | `{doktor, rada, uroven, cas, trest}` |
| `POST /api/diagnoza` | `{pacient, text, akcie, rady:[úrovne], cas, hrac}` | `{spravne, pravda, ty, super, optimum, ...}` |
| `GET /api/rebricek`, `/api/statistiky` | | top 20, % ľudia/AI/s tímom/bez tímu |

**3. AI funkcie** (A → D): `ai.odpoved_pacienta`, `ai.rada_timu`, `ai.posud_diagnozu`, `autopilot.zahraj_supera`, `autopilot.navrhni_optimum`.

## Rytmus
- **Každých 20–30 minút** Commit + Sync (skill `odovzdanie`). Pred commitom musia prejsť testy.
- **Krížová kontrola každé 2 hodiny:** ľudia s Claude nechajú svoje AI pozrieť zmeny ľudí s Codexom (`git log -p`) a naopak.
- Spoločné súbory (`HRA.md`, `PLAN.md`, `TIM.md`, `requirements.txt`) mení Dávid alebo sa to dohodne.
- Zaseknutý viac ako 20 minút? Povedz to nahlas.

## Skilly
Originály sú v `.agents/skills/` (Codex). Po úprave spusti `python scripts/sync_skills.py`, ktorý ich skopíruje do `.claude/skills/` (Claude).

---
name: demo-ui
description: Herný engine 2D hry vo web/ (Phaser 3) – pohyb WASD/šípky, kolízie, kamera, Tiled mapa, interakcie [E], príchod pacienta dverami, HTML okná (dialóg, inventár, HUD, porada, diagnóza, výsledok) a napojenie na API. Použi pri každej zmene hrateľnosti alebo UI. Rola C (Tomáš).
---

# Herný engine (Phaser 3)

Hra je to, čo porota uvidí a zahrá si. Plynulý pohyb a jasné interakcie rozhodujú.

## Ako to je postavené
- `web/lib/phaser.min.js`: Phaser 3 uložený v repozitári (nie z CDN). Stiahni ho cez `npm i phaser` → `node_modules/phaser/dist/phaser.min.js`.
- `web/hra/*.js`: scéna sveta (mapa, hráč, NPC, interakcie) + UI v HTML nad canvasom.
- Mapa: `web/mapa/nemocnica.json` z Tiled od Martina. Formát (vrstvy, objekty `interakcie`, `start`, `pacient_vchod`, `pacient_miesto`) je v `HRA-2D.md`.
  **Kým nie je, použi vlastnú testovaciu mapu z farebných obdĺžnikov.**
- Backend: `uvicorn hra.server:app --reload --port 8000` → http://localhost:8000. API v `TIM.md`. **Backend ani API nemeň.**
  Ak potrebuješ iné dáta, povedz to Dávidovi.
- Logiku hry (stav, kroky, čas, rady, súper, diagnóza, výsledok) prevezmi z terajšieho `web/hra.js`.

## Ovládanie (rozhodnuté)
- Len klávesnica: WASD / šípky = chôdza, E = interakcia, I alebo Tab = inventár, Esc = zavrieť. Bez myši na pohyb, bez zvukov.
- Pri objekte z `interakcie` sa nad ním ukáže výzva „[E] {nazov}“.
- Na začiatku pacient vojde dverami (`pacient_vchod`) a dôjde na `pacient_miesto`. Až potom sa s ním dá hovoriť.
- Kým je otvorené HTML okno, postava sa nehýbe.

## Priority
1. Pohyb + kolízie + kamera na testovacej mape.
2. [E] pacient → dialóg (otázky + voľná otázka) a zápisník.
3. Prístroje a skrine → vyšetrenie a archív (len tie s `prop` aktuálneho pacienta svietia).
4. Zasadačka (3 doktori × 3 úrovne), primár → diagnóza → výsledok.
5. HUD (krok, €, čas) a TV na chodbe so súperovými ťahmi.
6. Príchod pacienta dverami, stavy pacienta podľa času.

## Overenie
- Prejdi celú hru klávesnicou od príchodu pacienta po výsledok. Konzola prehliadača bez chýb.
- `python -m pytest` musí prejsť.

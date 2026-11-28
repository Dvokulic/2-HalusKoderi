---
name: demo-ui
description: Úpravy hry vo web/ (index.html, hra.js, styl.css) – miestnosti, postavy pacientov, dialógy, HUD so súperom a časom, výsledková obrazovka, rebríček. Použi pri každej zmene vzhľadu alebo hrateľnosti. Rola C.
---

# Hra vo web/ (point-and-click ako Polda)

Hra je to, čo porota uvidí a zahrá si. Prvý dojem rozhoduje.

## Ako funguje
- Čisté HTML, CSS a JS, žiadny build. Servíruje ich `hra/server.py` (`/static/...`).
- Spustenie: `uvicorn hra.server:app --reload --port 8000` → http://localhost:8000. Beží aj bez API kľúča.
- Stav hry je v objekte `S` v `hra.js` (`akcie`, `cena`, `cas`, `rady`, `superKrok`, `miestnost`…).
- Miestnosti sú funkcie v `MIESTNOSTI` (ambulancia, vysetrovna, archiv, zasadacka, diagnoza).
- API a jeho vstupy a výstupy sú v `TIM.md` (Rozhrania). **API nemeň.** Ak potrebuješ iné dáta, povedz to D.

## Priority (v tomto poradí)
1. **Postavy pacientov ako SVG** podľa `typ` (človek, server, rozvádzač, účet), s výrazom podľa stavu (čím menej času, tým horšie vyzerá).
2. **Animácia príchodu** pacienta do ambulancie a efekt „písania“ v dialógovom okne.
3. **Pozadia miestností** (SVG/CSS: stôl, stolička, prístroje, šuplíky archívu).
4. Výsledková obrazovka: animované odhalenie známky, zvýraznená falošná stopa v ceste hráča.
5. QR kód na úvodnej obrazovke (adresa servera) pre ostatných hráčov.

## Overenie
- Prejdi celú hru: čakáreň → otázka → vyšetrenie → porada → diagnóza → výsledok → rebríček.
- Konzola prehliadača bez chýb.
- `python -m pytest` (test `test_index` kontroluje, že sa stránka načíta).

## Pravidlá
- Žiadne externé knižnice z CDN bez dohody. Postavy ani grafika nesmú byť z existujúcich hier ani filmov, iba vlastné.
- Texty po slovensky, krátke, s humorom.

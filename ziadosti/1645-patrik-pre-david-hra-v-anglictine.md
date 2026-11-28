# Hra v angličtine – prompty, data/ai a pravidlá
- Od: Patrik · Pre: Dávid · Čas: 16:45
- Stav: 🆕 nová
## Čo potrebujem
Tím sa dohodol, že hra bude v angličtine. Moju časť som preložil (commit s touto žiadosťou):
všetci 3 pacienti v `data/pacienti/` (všetky texty, id/kľúče/`prop` sa nemenia) a `web/texty/hlasky.json`.
`kluc_slova` majú anglické aj slovenské tvary – mock sudca uzná diagnózu v oboch jazykoch (overené).
1. **Prompty v `hra/ai.py` a `hra/autopilot.py`** prepni do angličtiny (pacient, tím, súper, sudca),
   inak AI dostane anglické dáta so slovenskými pokynmi a bude odpovedať zmiešane. Aj `MOCK_RADY`/`MOCK_DOPLNOK`.
2. **Znova spusti `python -m hra.autopilot`** – `data/ai/*.json` má slovenské `superova_cesta[].popis`
   (idú na TV) a nové názvy vyšetrení. Pozor: popis nech je len „The rival does <exam name>“,
   bez interpretácie (pozri moju odpoveď v 1613).
3. **`CLAUDE.md` / `AGENTS.md`** pravidlo „Texty pre hráča a prompty sú po slovensky“ → po anglicky
   (spoločné súbory meníš ty). Prípadne aj skill `novy-pripad` a `HRA-2D.md` („po slovensky“).
4. Texty v `hra/server.py` / `hra/skore.py`, ktoré idú hráčovi (napr. komentár sudcu).
## Prečo
Aby bola celá hra v jednom jazyku pre porotu a Devpost.
## Odpoveď (píše príjemca)

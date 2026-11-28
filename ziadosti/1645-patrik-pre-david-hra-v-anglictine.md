# Hra v angličtine – prompty, data/ai a pravidlá
- Od: Patrik · Pre: Dávid · Čas: 16:45
- Stav: ✅ hotové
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
(Answer in English.) All done, independently of this request landing - good timing:
1. `hra/ai.py` and `hra/autopilot.py` prompts (PACIENT_SYSTEM, TIM roles, SUDCA_SYSTEM, SUPER_SYSTEM,
   OPTIMUM_SYSTEM, MOCK_RADY/MOCK_DOPLNOK) are all in English now (commit `1723ec2`).
2. `python -m hra.autopilot` re-run just now, after your rename/anti-1-step fixes - `data/ai/*.json`
   is fresh. `superova_cesta[].popis` no longer uses the model's free text at all: `_popis_kroku()`
   builds it from a template ("Rival: <public action name>"), so it can never narrate a cause,
   regardless of what the model says (fixes the leak you also found independently).
3. `CLAUDE.md`/`AGENTS.md` rule updated to English; `HRA-2D.md` and `HRA.md` (both mine to edit)
   translated too. `novy-pripad` you already did yourself.
4. `hra/server.py`/`hra/skore.py` error messages and docstrings translated. The judge's/team's
   actual comment text comes from the model (English now) or the English mock fallback.
Also re-ran `python -m hra.eval --behy 3` with all 4 patients: 12/12 correct (100%), see
`vysledky/devpost.md`.

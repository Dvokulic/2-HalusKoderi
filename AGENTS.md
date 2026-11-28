# Pravidlá pre AI agentov v tomto repozitári

Projekt: **Nemocnica HalušKóderi**, point-and-click hra pre Challenge #2 „Dr. House“ (hackathon, deadline nedeľa 12:00).
Pred prácou si prečítaj `HRA.md` (návrh hry), `PLAN.md` (architektúra) a `TIM.md` (kto robí čo, rozhrania).

## Skilly
`novy-pripad` (B, pacienti), `ladenie-agenta` (A, AI postavy), `demo-ui` (C, web hra), `eval-a-perun` (D, backend/Perun/čísla), `odovzdanie` (všetci).
Codex ich má v `.agents/skills/`, Claude v `.claude/skills/`. Ak úloha sedí na skill, postupuj podľa neho.
Skilly sa upravujú len v `.agents/skills/`. Potom spusti `python scripts/sync_skills.py`.

## Stack
- Python 3.11+, FastAPI, závislosti v `requirements.txt`. Frontend: čisté HTML, CSS a JS vo `web/`, bez build kroku.
- LLM: OpenAI-kompatibilné API na Perune cez `hra/llm.py`. Nikde inde nevolaj API priamo.
- Bez `LLM_API_KEY` je `llm.mock == True` a hra musí fungovať aj tak (náhradná logika v `hra/ai.py`).

## Príkazy
- Hra: `uvicorn hra.server:app --reload --port 8000` → http://localhost:8000
- Testy: `python -m pytest` (musia prejsť pred každým commitom)
- Súper a optimum: `python -m hra.autopilot` · presnosť: `python -m hra.eval`

## Pravidlá
- Všetci pracujú priamo v `main` (žiadne vetvy). Meň len súbory svojej roly podľa `TIM.md`. Cudzie súbory nemeň bez výslovnej žiadosti.
- Pred každým commitom musí prejsť `python -m pytest`. Na ukladanie práce použi skill `odovzdanie`.
- `p["pravda"]` sa NIKDY nesmie dostať do promptu AI pacienta, tímu ani súpera, ani do verejného pohľadu pre hráča (kontrolujú to testy). Výnimka: `navrhni_optimum` (autor prípadu) a sudca diagnózy.
- Zmena formátu pacienta alebo API = uprav `TIM.md` (Rozhrania) v tom istom commite a povedz to tímu.
- Texty pre hráča a prompty sú po slovensky.
- Žiadne tajomstvá v kóde ani v gite (kľúče patria do `.env`). Repozitár je VEREJNÝ.
- Malé, zrozumiteľné zmeny. Nerefaktoruj nesúvisiaci kód.

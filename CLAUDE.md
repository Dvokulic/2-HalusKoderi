# Pravidlá pre AI agentov v tomto repozitári

Projekt: **Dr. House – AI konzílium** (hackathon, deadline nedeľa 12:00). Pred prácou si prečítaj `PLAN.md` (čo staviame) a `TIM.md` (kto robí čo a rozhrania medzi časťami).

## Skilly
Na opakované úlohy sú skilly: `novy-pripad` (B), `ladenie-agenta` (A), `demo-ui` (C), `eval-a-perun` (D), `odovzdanie` (všetci). Codex ich má v `.agents/skills/`, Claude v `.claude/skills/`. Ak úloha sedí na skill, postupuj podľa neho.
Skilly sa upravujú len v `.agents/skills/`. Potom spusti `python scripts/sync_skills.py`.

## Stack
- Python 3.11+, závislosti v `requirements.txt` (openai, python-dotenv, streamlit, pytest)
- LLM: OpenAI-kompatibilné API na Perune cez `konzilium/llm.py`. Nikde inde nevolaj API priamo.
- Bez `LLM_API_KEY` beží mock režim. Všetok kód musí fungovať aj v ňom.

## Príkazy
- Testy: `python -m pytest` (musia prejsť pred každým commitom)
- Demo: `streamlit run app.py`
- Presnosť: `python -m konzilium.eval`

## Pravidlá
- Všetci pracujú priamo v `main` (žiadne vetvy). Meň len súbory svojej roly podľa `TIM.md`. Cudzie súbory nemeň bez výslovnej žiadosti.
- Pred každým commitom musí prejsť `python -m pytest`. Na ukladanie práce použi skill `odovzdanie`.
- `pripad["pravda"]` sa NIKDY nesmie dostať do promptu agenta (kontroluje to test).
- Výstupy agentov sú JSON. Ak meníš ich štruktúru, uprav prompt v `agents.py`, `pipeline.py`, `app.py`, mock v `llm.py` aj `PLAN.md`.
- Texty pre používateľa a prompty sú po slovensky.
- Žiadne tajomstvá v kóde ani v gite (kľúče patria do `.env`).
- Malé, zrozumiteľné zmeny. Nerefaktoruj nesúvisiaci kód.
- Nové prípady patria do `data/cases/` vo formáte z `PLAN.md` a musia prejsť `test_pripady_su_platne`.

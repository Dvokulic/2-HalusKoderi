# Pravidlá pre AI agentov v tomto repozitári

Projekt: **Nemocnica HalušKóderi**, point-and-click hra pre Challenge #2 „Dr. House“ (hackathon, deadline nedeľa 12:00).
Pred prácou si prečítaj `TIM.md` (kto robí čo, rozhrania), `HRA-2D.md` (2D hra, ktorú staviame), `HRA.md` (mechaniky a bodovanie) a `PLAN.md` (architektúra).

**Od 2026-11-28 ~16:45 je všetko nové v ANGLIČTINE** (rozhodnutie tímu pre medzinárodné hodnotenie):
commit správy, kód, komentáre, dokumentácia AJ texty pre hráča a prompty pre AI postavy (pozri
bod nižšie v „Pravidlá“). Staré slovenské súbory/commity sa neprekladajú retroaktívne naraz,
len sa postupne nahrádzajú pri ďalšej práci na danom súbore.

## Skilly
`ladenie-agenta` a `eval-a-perun` (A Dávid: AI, backend, Perun, čísla), `novy-pripad` (B Patrik: pacienti a texty), `demo-ui` (C Tomáš: herný engine), `grafika-mapa` (D Martin: grafika a mapa), `odovzdanie` (všetci).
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

## Git robíš ty, nie človek (automaticky)
Tím nechce robiť git ručne. Preto:
- **Na začiatku každej úlohy** sám spusti `git pull --rebase`, aby si mal najnovšie zmeny ostatných.
- **Po dokončení každej úlohy alebo kúska práce (najneskôr po ~20–30 minútach)** sám, bez pýtania, sprav postup zo skillu
  `odovzdanie`: testy → commit → `git pull --rebase` → testy → `git push`.
- **Commit správa musí dávať zmysel, po anglicky:** `[Name] type: what changed` (type: added / fixed / changed / art / text / docs),
  napr. `[Tomas] added: WASD movement and wall collisions`. Nikdy „update“, „fix“, „wip“ ani čísla. Detail je v skille `odovzdanie`.
- Pri konflikte postupuj podľa skillu `odovzdanie`: v svojom súbore ho vyrieš, v cudzom zachovaj obe zmeny,
  alebo sa spýtaj človeka. Nikdy `--force`, nikdy `reset --hard`.
- Ak `git push` zlyhá pre sieť alebo práva, povedz to človeku jednou vetou (napr. „klikni Sync Changes“ alebo „povoľ sieť“).

## Žiadosti medzi členmi tímu
Potrebuješ zmenu v cudzom súbore? Nerob ju sám. Postupuj podľa `ziadosti/README.md`:
- Na začiatku úlohy, po `git pull --rebase`, pozri `ziadosti/*-pre-<moje-meno>-*.md` so stavom 🆕 alebo 🔄,
  povedz človeku, čo od neho ostatní chcú, a spýtaj sa, či to má spraviť teraz.
- Cudzí súbor nemeň. Vytvor žiadosť pre jeho majiteľa (`ziadosti/<HHMM>-<od>-pre-<komu>-<kratky-nazov>.md`) a povedz to človeku.
- Po vybavení žiadosti pre teba: zmeň jej Stav na ✅ a napíš Odpoveď (čo a v ktorom commite).
- Commit správy: `[Meno] request: for Tomas – …` alebo `[Meno] request: done – …` (text žiadosti samej je po anglicky, nové ziadosti/*.md v angličtine).

## Pravidlá
- Všetci pracujú priamo v `main` (žiadne vetvy). Meň len súbory svojej roly podľa `TIM.md`. Cudzie súbory nemeň bez výslovnej žiadosti.
- Pred každým commitom musí prejsť `python -m pytest`. Na ukladanie práce použi skill `odovzdanie`.
- `p["pravda"]` sa NIKDY nesmie dostať do promptu AI pacienta, tímu ani súpera, ani do verejného pohľadu pre hráča (kontrolujú to testy). Výnimka: `navrhni_optimum` (autor prípadu) a sudca diagnózy.
- Zmena formátu pacienta alebo API = uprav `TIM.md` (Rozhrania) v tom istom commite a povedz to tímu.
- Texty pre hráča a prompty sú po anglicky (zmena z 2026-11-28 ~16:45, pôvodne slovensky).
- Žiadne tajomstvá v kóde ani v gite (kľúče patria do `.env`). Repozitár je VEREJNÝ.
- Malé, zrozumiteľné zmeny. Nerefaktoruj nesúvisiaci kód.

# HalušKóderi: ako pracujeme ako tím (prečítať každý, 3 minúty)

Repozitár: `2-HalusKoderi` · Devpost submission: `2 - HalušKóderi`

## Princíp
```
                 GitHub repo, vetva main ← jediný zdroj pravdy
        ┌───────────────┬──────────┬──────────┬───────────────┐
     A+Claude        B+Claude    C+Codex     D+Codex
  agents.py,       data/cases/   app.py     llm.py, eval.py
  pipeline.py
        └──────── Commit + Sync každých 20–30 min ────────────┘
```
- Každý človek riadi **svoje AI vo VS Code** a mení **len svoje súbory**. Všetci pracujeme priamo v `main`, bez vetiev a Pull Requestov.
- AI vie, ako má pracovať, z `AGENTS.md` (pravidlá) a zo **skillov** v `.agents/skills/`
  (Codex) a `.claude/skills/` (Claude). Skill sa načíta sám, keď úloha sedí na jeho popis,
  alebo ho zavoláte menom.
- Časti do seba zapadajú cez **rozhrania** nižšie. Kým sa rozhranie nemení, nikto na nikoho nečaká.
- Človek je šéf svojho AI: zadáva úlohu, kontroluje diff, rozhoduje. AI nemerguje do `main` samo.

## Kto čo robí a čo dáva svojmu AI

### A: Agenti (Dávid, Claude) · súbory `konzilium/agents.py`, `pipeline.py` · skill `ladenie-agenta`
Zodpovedá za to, aby konzílium **naozaj našlo skrytú príčinu**.
Prvý prompt pre Claude:
> Prečítaj PLAN.md, TIM.md a skill ladenie-agenta. Moja úloha je rola A. Keď D nastaví .env,
> spusti eval a navrhni 3 vylepšenia promptov v konzilium/agents.py, ktoré zvýšia presnosť
> bez ladenia na konkrétny prípad. Implementuj ich po jednom a pri každom zmeraj pred a po.

Do 17:00: konzílium beží na Perune a eval má prvé čísla.

### B: Dáta (Claude) · súbory `data/cases/` · skill `novy-pripad`
Zodpovedá za **10+ kvalitných prípadov**. To je palivo pre eval aj demo.
Prvý prompt pre Claude:
> Prečítaj PLAN.md, TIM.md a skill novy-pripad. Som rola B. Vytvor 4 nové prípady:
> 2 elektro (napr. uvoľnený spoj v rozvádzači, RCD vypína pri daždi), 1 financie, 1 výroba.
> Každý so zavádzajúcou falošnou stopou a príčinou viditeľnou až spojením 2+ zdrojov. Over pytestom.

Tip: elektro prípady konzultuj s Dávidom, je to naša originálna doména.
Do 17:00: aspoň 7 prípadov v `main`.

### C: Demo UI (Codex) · súbor `app.py` · skill `demo-ui`
Zodpovedá za to, **čo uvidí porota**.
Prvý prompt pre Codex:
> Prečítaj PLAN.md, TIM.md a skill demo-ui. Som rola C. Uprav app.py: zrejmú hypotézu
> zobraz preškrtnutú a červenú, verdikt zelený, jeden model vs. konzílium vedľa seba v dvoch
> stĺpcoch a reťaz dôkazov ako graf cez st.graphviz_chart. Logiku agentov nemeň. Over AppTestom.

Do 17:00: demo, ktoré sa dá ukázať, a screenshot pre Devpost.

### D: Perun, eval, Devpost (Codex) · súbory `konzilium/llm.py`, `eval.py`, `vysledky/` · skill `eval-a-perun`
Zodpovedá za **napojenie na modely, čísla a odovzdanie**.
Prvý prompt pre Codex:
> Prečítaj PLAN.md, TIM.md a skill eval-a-perun. Som rola D. Pomôž mi napojiť sa na Perun API
> (údaje mám), vypíš dostupné modely, over volanie a spusti eval. Potom pridaj do LLM.chat timeout
> a jeden opakovaný pokus pri chybe siete, aj s testom.

Hneď ako to funguje, **pošli ostatným na Slack obsah `.env`** (súkromne, nie do gitu).
Do 17:00: všetci majú funkčný `.env`, prvý submit na Devpost.

## Rozhrania (zmenu vopred ohlásiť v tímovom chate)
**1. Prípad** (B → všetci): formát v `PLAN.md`. Agenti nikdy nevidia `pravda`.

**2. Funkcie** (A → C, D):
```python
konzilium(pripad, llm=None, on_event=None) -> {"verdikt", "hypotezy", "fakty", "precitane", "zaznam"}
baseline(pripad, llm=None) -> {"pricina", "istota", "zdovodnenie"}
```
**3. Udalosti `on_event(krok, data)`** (A → C):
| krok | data |
|---|---|
| `diagnostik` | `{"hypotezy":[{"id","popis","pravdepodobnost","potvrdi","vyvrati"}], "zdroje":[id]}` |
| `kolo` | `{"kolo": n, "citam": [id]}` |
| `detektiv` | `{"fakty":[{"fakt","zdroj"}], "prepojenia":[str], "nova_hypoteza": {...}\|null}` |
| `skeptik` | `{"namietky":[{"hypoteza","namietka","zdroj"}], "vyvratene":[id], "overit_zdroje":[id], "hotovo": bool}` |
| `rozhodca` | `{"pricina","istota","retaz_dokazov":[{"krok","dokaz","zdroj"}], "zamietnute":[{"hypoteza","preco"}], "odporucanie"}` |

**4. Eval** (D → C, pitch): `eval_vysledky.json` = zoznam `{"id","konzilium","baseline","konzilium_pricina","baseline_pricina"}`.

## Rytmus
- **Každých 20–30 minút** Commit + Sync (skill `odovzdanie`). Pred commitom musia prejsť testy.
- **Krížová kontrola každé 2 hodiny:** Claude ľudia nechajú svoje AI pozrieť zmeny Codex ľudí (`git log -p`) a naopak, nájdené chyby povedia autorovi.
- **16:30** integrácia: všetko v `main`, každý si stiahne main a overí `streamlit run app.py`.
- Pri konflikte rozhoduje autor súboru. Spoločné súbory (`TIM.md`, `PLAN.md`, `requirements.txt`) mení len Dávid alebo po dohode.
- Zaseknutý viac ako 20 minút? Povedz to nahlas. Nebojujte s AI potichu.

## Skilly
Originály sú v `.agents/skills/` (číta ich Codex). Po úprave spusti `python scripts/sync_skills.py`,
ktorý ich skopíruje do `.claude/skills/` pre Claude. Test overí, že sú zosynchronizované.

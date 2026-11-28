---
name: ladenie-agenta
description: Ladenie agentov konzília (Diagnostik, Detektív, Skeptik, Rozhodca) – úprava promptov v konzilium/agents.py, logiky kôl v konzilium/pipeline.py alebo výber modelov pre agentov. Použi pri akejkoľvek zmene správania agentov alebo štruktúry ich JSON výstupov. Rola A (agenti).
---

# Ladenie agenta

## Pravidlo č. 1: meraj pred a po
1. Pred zmenou spusti `python -m konzilium.eval` a ulož si výsledok (konzílium X/N, baseline Y/N).
2. Sprav JEDNU zmenu (prompt, počet kôl, poradie, model).
3. Spusti eval znova. Zmenu nechaj, len ak sa presnosť nezhoršila. Výsledok zapíš do `vysledky/denik-ladenia.md` (dátum, zmena, pred → po).

## Kde čo je
- `konzilium/agents.py`: systémové prompty. Každý končí presnou JSON schémou.
- `konzilium/pipeline.py`: orchestrácia, `MAX_KOL`, ktoré zdroje sa čítajú.
- `konzilium/llm.py`: modely. `MODEL_<ROLA>` v `.env` dá agentovi iný model.

## Zmena JSON schémy agenta = zmena na 5 miestach
1. prompt v `agents.py`
2. čítanie výstupu v `pipeline.py`
3. zobrazenie v `app.py` (`on_event`) → **povedz to človeku s rolou C (UI)**
4. mock odpoveď v `llm.py` (`_mock_odpoved`)
5. `TIM.md`, časť Rozhrania
Potom `python -m pytest`.

## Nápady, ktoré zvyšujú presnosť
- Skeptik musí citovať fakt, ktorý hypotéze odporuje, nie len pochybovať.
- Rozdielne modely pre Diagnostika a Skeptika (menej spoločnej zaujatosti).
- Diagnostik dostane pokyn: „aspoň jedna hypotéza musí vysvetliť VŠETKY príznaky naraz“.
- Detektív: hľadaj časovú zhodu („čo sa zmenilo tesne pred začiatkom problému?“).
- Rozhodca: ak istota < 0.5, nech to povie a odporučí, aké meranie chýba (body za prácu s neistotou).

## Nikdy
- Nedávaj do promptu `pripad["pravda"]` ani obsah zdrojov, ktoré si agent nevyžiadal.
- Nelaď prompty na konkrétny prípad (žiadne „hľadaj harmonické“). Eval by klamal.

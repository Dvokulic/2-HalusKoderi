---
name: demo-ui
description: Úpravy webového dema v app.py (Streamlit) – zobrazenie priebehu konzília, verdiktu, reťaze dôkazov, porovnania s baseline a výsledkov evalu. Použi pri každej zmene vzhľadu alebo správania dema. Rola C (UI).
---

# Demo UI (Streamlit)

Demo je to, čo porota uvidí. Musí byť jasné do 10 sekúnd: **prvý dojem → skeptik ho rozbije → skutočná príčina s dôkazmi.**

## Ako funguje
- `konzilium(pripad, llm, on_event)` volá `on_event(krok, data)` po každom kroku.
- `krok` je jedno z: `diagnostik`, `kolo`, `detektiv`, `skeptik`, `rozhodca`. Štruktúra `data` je v `TIM.md` (Rozhrania). Na čítanie používaj vždy `.get()`, modely občas pole vynechajú.
- `baseline(pripad, llm)` vráti `{"pricina", "istota", "zdovodnenie"}`.

## Spustenie a testovanie
- `streamlit run app.py`: beží aj bez API kľúča (mock režim, vymyslené dáta).
- Bez prehliadača:
  ```python
  from streamlit.testing.v1 import AppTest
  at = AppTest.from_file("app.py", default_timeout=60).run(); at.button[0].click().run()
  assert not at.exception
  ```

## Priority (v tomto poradí)
1. Vizuálne zvýrazniť zamietnutú zrejmú hypotézu (preškrtnutá, červená) oproti verdiktu.
2. Reťaz dôkazov ako graf: zdroj → fakt → záver (`st.graphviz_chart`, bez ďalších balíkov).
3. Porovnanie vedľa seba: jeden model vs. konzílium (`st.columns(2)`).
4. Stránka s výsledkami evalu z `eval_vysledky.json` (tabuľka + percentá).
5. Klikateľné citácie `[zdroj]`, ktoré ukážu obsah zdroja.

## Pravidlá
- Logiku agentov nemeň (to je rola A). Ak potrebuješ iné dáta, povedz to A.
- Žiadne nové závislosti bez dohody (pridaj do `requirements.txt`).
- Texty po slovensky, krátke.

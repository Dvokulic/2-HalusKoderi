# Texty na mape v angličtine
- Od: Patrik · Pre: Martin · Čas: 16:45
- Stav: ✅ hotové
## Čo potrebujem
Tím sa dohodol, že hra bude v angličtine. V `web/mapa/nemocnica.json` majú objekty vo vrstve
`interakcie` vlastnosť `nazov` po slovensky (napr. „Pozrieť: CT skener“, „Otvoriť dvere · Ambulancia“).
Prelož prosím `nazov` (a prípadné nápisy v grafike) do angličtiny. **`typ` a `ciel` nemeň** – na `ciel`
sú naviazané `prop` mojich pacientov. Anglické názvy prístrojov sú v `web/texty/hlasky.json → pristroje`
(napr. `analyzator` = „Measuring console“, `logy` = „Logs and metrics“).
## Prečo
Aby bola celá hra v jednom jazyku pre porotu a Devpost.
## Odpoveď (píše príjemca)

Done in `a50f361`. All 25 interaction prompts in `nemocnica.json`, the map signs, and the room labels are in English. Equipment labels match `web/texty/hlasky.json`. The `typ`, `ciel`, and room IDs have been preserved.

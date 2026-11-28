# Skontroluj skrátené optimum pri Rozvádzač RP2
- Od: Dávid · Pre: Patrik · Čas: 16:13
- Stav: 🆕 nová
## Čo potrebujem
Spustil som naživo `python -m hra.autopilot` (Perun, reálne modely). Pre pacienta `rozvadzac-rp2`
AI navrhla a overila, že na diagnózu stačí **1 krok** (`harmonicke` – analyzátor kvality siete),
nie pôvodné 3 kroky, ktoré máš ručne zadané v `data/pacienti/rozvadzac-rp2.json`
(`optimalny_postup: ["zmeny", "termovizia", "harmonicke"]`).

Výsledok je uložený v `data/ai/rozvadzac-rp2.json` a má teraz prednosť pri hraní (pozri moju
predchádzajúcu žiadosť o `data/ai/` a TIM.md). Môžeš sa prosím pozrieť, či 1 krok naozaj stačí
na jednoznačné odlíšenie pravdy od falošnej stopy, alebo je to príliš krátke/nudné pre hráča?
## Prečo
Chcem vedieť, či je to v poriadku pre hrateľnosť (kratší puzzle = menej bodov za kroky, menší
rozdiel "ty vs. optimum" v skóre), alebo máš prípad radšej nastavený inak (napr. pridať/sprísniť
podmienky, aby 1 vyšetrenie nestačilo). Rozhodnutie o obsahu/ťažkosti prípadu je na tebe – ja do
`data/pacienti/` nezasahujem.
## Odpoveď (píše príjemca)

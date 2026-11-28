# Plán: Nemocnica HalušKóderi (TELIT Hackathon 2026, Challenge #2 Dr. House)

**Čo staviame:** point-and-click hru, v ktorej si doktor a hľadáš skrytú príčinu problému pacienta
(človek, server, rozvádzač…) s tímom AI doktorov, proti súperovej AI nemocnici.
Celý návrh hry: **[`HRA.md`](HRA.md)**. Kto čo robí: **[`TIM.md`](TIM.md)**.

## Architektúra
```
data/pacienti/*.json   pacienti: karta, otázky (aj klamstvá), vyšetrenia (€, min), optimálny postup,
                       súperova cesta, pravda (AI pacient, tím ani súper ju NIKDY nevidia)
hra/llm.py             OpenAI-kompatibilné API (Perun) + mock režim bez kľúča
hra/pripady.py         načítanie pacientov, verejný pohľad pre hráča, ceny a časy
hra/ai.py              AI pacient (voľné otázky), tím doktorov (3 úrovne porady), sudca diagnózy
hra/autopilot.py       AI súper (rieši naslepo krok po kroku) + AI optimálny postup (+ overenie)
hra/skore.py           bodovanie
hra/server.py          FastAPI backend + rebríček + štatistiky
hra/eval.py            presnosť AI súpera na všetkých pacientoch (35 % hodnotenia)
web/                   hra: index.html, hra.js, styl.css
tests/                 pytest (beží v mock režime)
```

## Spustenie
```
pip install -r requirements.txt
uvicorn hra.server:app --reload --port 8000      → http://localhost:8000
python -m hra.autopilot                          → prepočíta súpera a optimum (treba .env s Perunom)
python -m hra.eval                               → čísla do pitchu
python -m pytest
```
Pre ostatných na hackathone: `uvicorn hra.server:app --host 0.0.0.0 --port 8000` → `http://<tvoja-IP>:8000`.

## Časový plán
- [x] 14:30 kostra hry hrateľná (3 pacienti, mock režim)
- [ ] **15:30** Perun v `.env`, AI pacient a tím odpovedajú cez model
- [ ] **16:30** `python -m hra.autopilot` prepočíta súpera a optimum pre všetkých pacientov, prvé čísla z `hra.eval`
- [ ] **17:00 prvý submit na Devpost**: `2 - HalušKóderi`, popis, odkaz na repo, screenshoty
- [ ] večer: +4 pacienti zo zadania + elektro z praxe, grafika postáv, QR kód, hrajú ostatní
- [ ] noc: ladenie promptov podľa evalu, režim bez tímu, zhoršovanie stavu pacienta
- [ ] ráno: pitch (3 min) = porotca si zahrá jedného pacienta naživo + čísla ľudia vs. AI
- [ ] **nedeľa 12:00 finálny submit**

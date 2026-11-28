# UI v angličtine
- Od: Patrik · Pre: Tomáš · Čas: 16:45
- Status: ✅ done
## Čo potrebujem
Tím sa dohodol, že hra bude v angličtine. Moje texty (`web/texty/hlasky.json`) a pacienti sú už
po anglicky – **kľúče sa nemenili**, takže tvoje napojenie z `7a1f658` funguje ďalej (overené).
Ďakujem za rýchle napojenie!
1. Prelož texty natvrdo v `web/index.html`, `web/hra.js`, `web/hra/*.js` (tlačidlá, nadpisy, záložné
   texty v `hlaska(..., "zaloha")`, napr. „Sprievod tvrdil:“, výsledková obrazovka, rebríček, štatistiky).
2. Ak chceš, presuň ich rovno do `hlasky.json` – máš na to trvalé povolenie (1559).
## Prečo
Aby bola celá hra v jednom jazyku pre porotu a Devpost.
## Odpoveď (píše príjemca)

The role C screens and controls were translated in `61247e7`. The remaining hard-coded interface strings in `web/hra.js` were translated in `e6084d1`, including the waiting room notice, timer, diagnosis, scoring, and leaderboard. Verified the English diagnosis, result, and leaderboard screens in Edge.

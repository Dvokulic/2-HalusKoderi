# Nový pacient pan-ondrej-kvapky – autopilot a HRA.md
- Od: Patrik · Pre: Dávid · Čas: 16:52
- Stav: 🆕 nová
## Čo potrebujem
1. Spusti `python -m hra.autopilot` aj pre nového pacienta `data/pacienti/pan-ondrej-kvapky.json`
   (atropínové očné kvapky, po anglicky) a pozri, koľko krokov vyjde v optime. Moje ručné optimum sú
   2 kroky (`kvapky` + `ocna_sprava`); ak AI nájde 1 krok, daj vedieť, sprísnim.
2. V `HRA.md` (riadok „Pacient s očnými kvapkami“, 🔲) prepni na ✅ s id `pan-ondrej-kvapky` – HRA.md meníš ty.
## Prečo
Prvý z pacientov zo zadania. Prešiel kritikom aj reviewerom, pytest 16 passed, mock sudca
uzná EN aj SK diagnózu (kľúče atropin / anticholinerg / antimuscarin) a zamietne falošné stopy.
## Odpoveď (píše príjemca)

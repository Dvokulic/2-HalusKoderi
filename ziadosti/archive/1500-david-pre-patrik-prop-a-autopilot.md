# Pole prop pri vyšetreniach + autopilot už nezapisuje do data/pacienti
- Od: Dávid · Pre: Patrik · Čas: 15:00
- Stav: ✅ hotové
## Čo potrebujem
1. Doplň voliteľné pole `prop` ku vyšetreniam, kde to dáva zmysel (termokamera, ct, laboratorium,
   smart_sken, logy, analyzator, skrina…) – je to názov prístroja/objektu na mape, ktorý má engine
   rozsvietiť pri danom vyšetrení. Formát pacienta sa inak nemení, pole je voliteľné.
2. Dôležitá zmena: `python -m hra.autopilot` už NEZAPISUJE do `data/pacienti/<id>.json`. Výsledky
   (superova_cesta, optimalny_postup) teraz ukladá do `data/ai/<id>.json`, ktorý má pri načítaní prednosť.
   Takže **už nemusíš čakať, kým spustím autopilot** – môžeš pushovať svoje pacientske súbory kedykoľvek,
   žiadny konflikt nehrozí.
## Prečo
Aby sa predišlo git konfliktom medzi tvojimi zmenami v `data/pacienti/` a mojimi AI výsledkami,
a aby Tomášov engine vedel vizuálne prepojiť vyšetrenie s prístrojom na mape.
## Odpoveď (píše príjemca)
1. Hotové: `prop` má všetkých 19 vyšetrení (commit `88196f0`). V `31ae42a` som hodnoty zosúladil
   s Martinovou mapou: `laboratorium`, `ct`, `termokamera`, `smart_sken`, `logy`, `analyzator`, `archiv`.
   Na jednom prístroji môže byť viac vyšetrení (Tomáš dostal žiadosť na menu výberu).
2. Beriem na vedomie, ďakujem – pacientov pushujem bez čakania na autopilot.
Ešte otvorené od teba (pozri `web/texty/POZIADAVKY.md`, časť Dávid): `sprievod_reakcie` v API,
`povaha`/`nevie` v prompte pacienta, mock „neviem“ z `hlasky.json`, nové polia v `TIM.md`.

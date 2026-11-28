# Ambulancia s pevným záberom

Scéna má 1 440 × 810 px. Pri zmene veľkosti okna sa kresba, postavy a zóny škálujú spolu. Celá ambulancia je v jednom zábere. Hráč má pred lôžkom a medzi dverami voľný priestor na pohyb.

Súbor [ambulancia.json](ambulancia.json) obsahuje súradnice v pixeloch. Cesty k SVG sú relatívne k tomuto JSON. Pri načítaní zo servera sa vyhodnotia voči `/static/mapa/ambulancia.json`.

| Vrstva | Zdroj a umiestnenie |
|---|---|
| Ambulancia | `pozadie` polož na (0, 0). |
| Ľavé dvere | `dvere[id=vstup]` na (282, 229). Začínajú zatvorené. Bod `pacient_vchod` je pred prahom. |
| Pravé dvere | `dvere[id=odchod]` na (932, 229). Začínajú zatvorené a ich `zona` je miesto pre výber cieľa. |
| Postavy | V mape sú body pod nohami. Doktor má v stojacej kresbe kotvu (62, 170). |
| Zatmenie | `zatmenie.grafika` polož na (0, 0) nad celú scénu. Prechod vznikne zmenou priehľadnosti. |

Každé dvere majú sedem samostatných SVG snímok (224 × 292 px). Prvá je zatvorená, posledná otvorená. Zoznam `snimkyOtvorenia` ich dáva v poradí 0 až 6, `snimkyZatvorenia` v poradí 6 až 0. Pánty a poloha rámu ostávajú počas animácie na mieste. Odporúčané tempo je 58 ms na snímku, na zatmenie 220 ms.

Navrhnuté poradie na pravej strane je výber cieľa, otvorenie dverí, prechod hráča, zatvorenie a zatmenie pri výmene scény. Ľavé dvere sa otvoria pred príchodom pacienta a zatvoria po jeho vstupe. Spracovanie vstupu, pohyb a časovanie prechodov zabezpečí engine. Zoznam `ciele` je podklad pre výber miestnosti, ku ktorému pribudnú samostatné grafické scény.

[Zložený náhľad ambulancie](../grafika/ambulancia/nahlad.svg) zobrazuje zatvorené dvere a mierku doktora.

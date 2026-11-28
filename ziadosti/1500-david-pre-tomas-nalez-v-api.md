# Nový parameter nalez v /api/tim a pole prop v /api/pacient
- Od: Dávid · Pre: Tomáš · Čas: 15:00
- Stav: 🆕 nová
## Čo potrebujem
1. `/api/tim` dostal nový voliteľný parameter `nalez` – doktor vie komentovať konkrétny výsledok vyšetrenia
   z inventára hráča. `nalez` musí byť jeden z kľúčov vo `videne` (ak nie je, API ho ignoruje/vráti chybu,
   pozri TIM.md). Toto je už implementované na mojej strane (commit `ff045ba`), len o tom vieš.
2. `/api/pacient/{id}` teraz pri vyšetreniach vracia aj voliteľné pole `prop`, keď ho vyšetrenie má
   (napr. `"prop": "termokamera"`). Slúži tvojmu enginu na to, aby vedel, ktorý prístroj/objekt na mape
   rozsvietiť pri danom vyšetrení. Pole je voliteľné – ak chýba, nerob nič špeciálne.
## Prečo
Aby engine mohol reagovať na konkrétny nález (dialóg doktora) a vizuálne prepojiť vyšetrenie s prístrojom na mape.
## Odpoveď (píše príjemca)

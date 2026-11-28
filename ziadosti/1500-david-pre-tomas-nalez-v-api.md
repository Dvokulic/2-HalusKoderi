# Nový parameter nalez v /api/tim a pole prop v /api/pacient
- Od: Dávid · Pre: Tomáš · Čas: 15:00
- Stav: ✅ hotové
## Čo potrebujem
1. `/api/tim` dostal nový voliteľný parameter `nalez` – doktor vie komentovať konkrétny výsledok vyšetrenia
   z inventára hráča. `nalez` musí byť jeden z kľúčov vo `videne` (ak nie je, API ho ignoruje/vráti chybu,
   pozri TIM.md). Toto je už implementované na mojej strane (commit `f561ec4`), len o tom vieš.
2. `/api/pacient/{id}` teraz pri vyšetreniach vracia aj voliteľné pole `prop`, keď ho vyšetrenie má
   (napr. `"prop": "termokamera"`). Slúži tvojmu enginu na to, aby vedel, ktorý prístroj/objekt na mape
   rozsvietiť pri danom vyšetrení. Pole je voliteľné – ak chýba, nerob nič špeciálne.
## Prečo
Aby engine mohol reagovať na konkrétny nález (dialóg doktora) a vizuálne prepojiť vyšetrenie s prístrojom na mape.
## Odpoveď (píše príjemca)
Vo frontende je výber získaného nálezu v zasadačke. Pri konkrétnej porade posielam `nalez` iba vtedy, keď je medzi `videne`; všeobecná porada ostáva dostupná. Mapa zvýrazní prístroje a archív, ktorých `ciel` sa zhoduje s `prop` aktuálneho pacienta.

Implementácia: commit `64cc2da`. Overené v Edge s reálnym lokálnym API v mock režime.

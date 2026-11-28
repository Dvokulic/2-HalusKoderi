---
name: novy-pripad
description: Vytvorenie alebo úprava pacienta v data/pacienti (karta, otázky aj s klamstvami, vyšetrenia s cenou a časom, falošná stopa, optimálny postup, súperova cesta, pravda). Použi vždy, keď treba pridať pacienta do hry, sťažiť existujúceho alebo pridať šum. Rola B (Patrik).
---

# Nový pacient do Nemocnice HalušKóderi

Pacient je zároveň **úroveň hry** aj **test pre AI**. Musí byť zábavný, zákerný a férový:
zrejmá diagnóza je zlá a skutočnú príčinu odhalí až spojenie 2+ informácií.

## Postup
1. **Pacient môže byť čokoľvek:** človek, server, rozvádzač, bankový účet, auto, sieť… (`typ`).
   Hovorí v prvej osobe, vtipne, vo svojom štýle („Pán doktor, horí mi hlava a vypadáva mi istič“).
2. Najprv napíš `pravda`:
   - `pricina`: mechanizmus, nie len názov,
   - `falosna_stopa`: čo si myslí každý a prečo je to zlé,
   - `kluc_slova`: 3 až 6 špecifických slov (nie „disk“, ale „sdc“, „sektor“). Krátke slová sa skrývajú v iných, napr. „co“ je aj v „čo“.
   - `rozhodujuce`: id jedného kroku, ktorý to rozsekne.
3. `pacient.uvod` a `pacient.sprievod` majú **tlačiť na falošnú stopu**.
4. `otazky`: 4 až 6 otázok. Aspoň 1 kľúčová (napr. „Zmenilo sa niečo?“) a **aspoň 1 s `"klame": true`**
   (pacient tvrdí niečo nepravdivé, pravdu odhalí vyšetrenie).
5. `vysetrenia`: 5 až 8 položiek. `miestnost` je `vysetrovna` alebo `archiv`, ďalej `cena` (€), `cas` (min) a `prop`
   (aký prístroj alebo skriňa na mape ho robí: termokamera, ct, laboratorium, smart_sken, logy, analyzator, skrina…).
   Archív je lacný (10 €, 5 min) a drahé vyšetrenia stoja 100–300 € a 20–45 min.
   Aspoň 2 vyšetrenia s `"falosna_stopa": true` (podporujú zlú diagnózu) a aspoň 1 bezcenné (šum).
6. `optimalny_postup`: najmenej krokov a najlacnejšie, čo stačí. Typicky 2–4 akcie. Celkový čas musí byť pod `cas_limit` (120).
7. `superova_cesta`: realistický postup AI súpera, ktorý najprv chvíľu blúdi po falošnej stope.
   Na konci `{"akcia":"diagnoza","text":...,"spravne":true,"istota":1.0}`. `istota` rastie, ako sa blíži k pravde.
   Toto je len ručný odhad do pacienta – keď je Perun v `.env`, Dávidov `python -m hra.autopilot` prepočíta
   presnejšiu cestu a uloží ju do `data/ai/<id>.json` (nezasahuje do tvojho súboru, pushuj kedykoľvek).
8. Ulož ako `data/pacienti/<id>.json` (UTF-8). Formát je v `TIM.md` (Rozhrania). Pridaj riadok do tabuľky v `HRA.md`.

## Overenie (povinné)
- `python -m pytest`: kontroluje formát, id, že optimum dá 1000 bodov a zmestí sa do času a že pravda nie je vo verejnom pohľade.
- Zahraj si pacienta: `uvicorn hra.server:app --port 8000`. Je to zábavné? Dá sa to vyriešiť férovo?
- Ak je Perun: `python -m hra.eval`. Ak súper vyrieši pacienta hneď na prvý krok, je príliš ľahký.

## Inšpirácia
- Oficiálne scenáre zo zadania: atropínové kvapky, vibrácie klimatizácie a disky, falošná notifikácia o zamietnutej platbe, DNS tunelovanie počas návštevy externistu.
- Elektro z praxe (konzultuj s Dávidom): uvoľnený spoj (teplo na jednej svorke), RCD vypína pri daždi (vlhkosť v krabici), zlá selektivita ističov, prepätie pri spínaní kompenzácie.

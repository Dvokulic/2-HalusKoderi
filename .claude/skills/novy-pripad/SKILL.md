---
name: novy-pripad
description: Vytvorenie alebo úprava diagnostického prípadu v data/cases (JSON s príznakmi, zdrojmi, falošnou stopou a skrytou príčinou). Použi vždy, keď treba pridať nový prípad, sťažiť existujúci alebo pridať šum do dát. Rola B (dáta).
---

# Nový prípad pre konzílium

Prípad je test pre konzílium: musí nachytať jeden model na zrejmú odpoveď, no konzílium
ho má vyriešiť spojením viacerých zdrojov.

## Postup
1. Vyber doménu: elektro, IT ops, zdravie, financie, výroba, kyberbezpečnosť. Uprednostni domény, ktoré v `data/cases` ešte chýbajú.
2. Najprv napíš `pravda`: skutočnú príčinu (mechanizmus, nielen názov), falošnú stopu a 3 až 6 kľúčových slov **bez diakritiky alebo s diakritikou**. Porovnávanie diakritiku ignoruje, ale slová musia byť špecifické: nie „disk“, ale „sdc“, „sektor“. Pozor na krátke slová, ktoré sa skrývajú v iných slovách (napr. „co“ je aj v „čo“).
3. Napíš `symptomy` tak, aby **ukazovali na falošnú stopu** a obsahovali zavádzajúci názor človeka („údržbár navrhuje väčší istič“).
4. Napíš 6 až 8 zdrojov (`id`, `nazov`, `popis` na jeden riadok, `obsah` s konkrétnymi číslami a časmi):
   - skrytá príčina je viditeľná **až spojením aspoň 2 zdrojov** (napr. denník zmien + meranie),
   - aspoň 1 zdroj podporuje falošnú stopu,
   - aspoň 1 až 2 zdroje sú šum (irelevantné),
   - aspoň 1 zdroj je neúplný (chýba meranie, „nemerané“).
5. `popis` zdroja nesmie prezradiť príčinu, agenti podľa neho vyberajú, čo čítať.
6. Ulož ako `data/cases/<domena>-<kratky-nazov>.json` (UTF-8, `ensure_ascii=False`).

## Formát
```json
{"id": "...", "nazov": "...", "domena": "...", "symptomy": "...",
 "zdroje": [{"id": "...", "nazov": "...", "popis": "...", "obsah": "..."}],
 "pravda": {"pricina": "...", "falosna_stopa": "...", "kluc_slova": ["..."]}}
```

## Overenie (povinné)
- `python -m pytest tests -k pripady` musí prejsť.
- Ak je v `.env` kľúč: `python -m konzilium.eval` a pozri, či baseline (jeden model) padne na falošnú stopu. Ak prípad vyrieši aj baseline, je príliš ľahký, tak skry príčinu hlbšie.
- Inšpirácia z praxe (elektro): harmonické v N vodiči, uvoľnený spoj (teplo na jednej svorke), zlá selektivita ističov, RCD vypína pri daždi (vlhkosť v krabici), prepätie pri spínaní kompenzácie.

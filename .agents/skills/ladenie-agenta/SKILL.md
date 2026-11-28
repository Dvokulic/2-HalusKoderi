---
name: ladenie-agenta
description: Ladenie AI postáv hry – AI pacient, tím doktorov (Diagnostik/Detektív/Skeptik, 3 úrovne porady), AI súper a návrh optimálneho postupu v hra/ai.py a hra/autopilot.py. Použi pri každej zmene promptov, logiky súpera alebo modelov. Rola A (Dávid).
---

# Ladenie AI postáv

## Pravidlo č. 1: meraj pred a po
1. Pred zmenou: `python -m hra.eval` a zapíš si výsledok (správne X/N, kroky oproti optimu, falošné stopy).
2. Sprav JEDNU zmenu.
3. Znova `python -m hra.eval`. Zmenu nechaj, len ak sa nezhoršila. Zapíš ju do `vysledky/README.md`.
4. Po zmene súpera alebo optima: `python -m hra.autopilot` prepočíta cesty v `data/pacienti` a tie commitni.

## Kde čo je
- `hra/ai.py`
  - `PACIENT_SYSTEM`: pacient hovorí v role a klame len tam, kde má `klame: true`.
  - `TIM` + `UROVNE_POKYN`: 3 doktori × 3 úrovne (vysvetli / poraď / názor). Tím **nepozná pravdu**.
  - `SUDCA_SYSTEM`: vyhodnotenie diagnózy hráča.
- `hra/autopilot.py`
  - `SUPER_SYSTEM`: súper rieši naslepo krok po kroku. Toto je **meranie presnosti (35 % hodnotenia)**.
  - `OPTIMUM_SYSTEM`: pozná pravdu a navrhne najkratší postup, potom ho súper overí.
- Rôzne modely pre rôzne roly: `MODEL_PACIENT`, `MODEL_TIM`, `MODEL_SUPER`, `MODEL_SUDCA`, `MODEL_OPTIMUM` v `.env`.

## Nápady na vyššiu presnosť súpera
- Pokyn „Hypotéza musí vysvetliť VŠETKY príznaky naraz. Ak nevysvetľuje, hľadaj ďalej.“
- „Najprv zisti, čo sa zmenilo pred začiatkom problému“ (časová zhoda).
- „Sprievod pacienta sa často mýli, jeho názor ber ako hypotézu, nie fakt.“
- Súper si v každom kroku vedie 2–3 hypotézy a vyberá akciu, ktorá ich najlepšie rozlíši.

## Nikdy
- Nedávaj `p["pravda"]` do promptu pacienta, tímu ani súpera (kontrolujú to testy).
- Neladiť na konkrétneho pacienta (žiadne „hľadaj harmonické“), inak eval klame.
- Úroveň 1 tímu nesmie povedať, čo robiť. Úroveň 2 nesmie dať celý postup. Inak úrovne strácajú zmysel.

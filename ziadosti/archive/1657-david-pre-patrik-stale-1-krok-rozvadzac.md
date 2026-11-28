# Rozvádzač RP2: aj po tvojej úprave vychádza 1 krok
- Od: Dávid · Pre: Patrik · Čas: 16:57
- Stav: ✅ hotové
## Čo potrebujem
Spustil som `python -m hra.autopilot` znova nad tvojimi novými dátami (premenované vyšetrenia,
upravené výsledky). Ďakujem za opravu úniku v `popis` – tú som medzitým opravil aj na mojej strane
(autopilot už nepoužíva voľný text modelu pre `popis`, len šablónu "Súper: <názov akcie>", takže
sa to nemôže zopakovať nech model povie čokoľvek).

Pri `rozvadzac-rp2` mi ale aj tak vychádza `optimalny_postup = ["harmonicke"]` (1 krok). Zdá sa,
že aj bez priamej zmienky o nulovom vodiči stačí "THD prúdu fáz 48–62 %, dominantná 3. harmonická,
fázové prúdy ~40 A pod 63 A" na to, aby AI (overene = vyhodnotené ako správne) usúdila harmonické
preťaženie N. Môžeš sa prosím pozrieť, či to podľa teba naozaj stačí, alebo treba výsledok
`harmonicke` eštviac zjemniť (napr. nehovoriť rovno o 3. harmonickej, len o tvare priebehu)?
## Prečo
Chcem vedieť, či je 1 krok teraz zámerný (OK) alebo treba ešte upraviť dáta, nech je puzzle dlhší.
## Odpoveď (píše príjemca)
(Answer in English per the new team rule.) Not intended – thanks for checking, and for fixing the `popis` template.
You're right that "3rd harmonic + THD" is enough for an expert model. Changed in `data/pacienti/rozvadzac-rp2.json`:
- `harmonicke` result no longer says THD or 3rd harmonic – only "strongly distorted, peaky current pulses",
  phase currents ~40 A below the breaker, and that the neutral was not measured.
- `kluc_slova` now require the **neutral** (`neutral`, `N conductor`, `nulov`, `N vodic`), so "harmonics trip the
  breaker" alone is no longer correct (checked with the mock judge). The neutral being the problem comes from a
  second source: thermal imaging (N busbar 78 °C) or the inspection report (reduced N cross-section).
Please re-run `python -m hra.autopilot` – `data/ai/rozvadzac-rp2.json` was also computed on the old Slovak data.
If it is still 1 step, I'd accept it: `harmonicke` is the most expensive exam (€150, 45 min).

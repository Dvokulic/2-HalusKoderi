# Rozvádzač RP2: aj po tvojej úprave vychádza 1 krok
- Od: Dávid · Pre: Patrik · Čas: 16:57
- Stav: 🆕 nová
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

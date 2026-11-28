# Podklady pre prechody medzi miestnosťami
- Od: Tomáš · Pre: Martin · Čas: 15:59
- Stav: ✅ hotové

## Čo potrebujem

- Pre každú dostupnú miestnosť stabilné ID, slovenský názov a obdĺžnik jej viditeľnej plochy v súradniciach mapy. Spolu s nimi urči aj štartovaciu miestnosť hráča.
- V každej miestnosti jedny univerzálne dvere. Pri nich potrebujem interakčnú zónu, polohu kresby dverí, bod pre animované vojdenie a bezpečný bod príchodu na vnútornej strane dverí mimo kolízií.
- Stačí jeden export z Tiled s týmito údajmi a existujúcimi snímkami dverí. V odpovedi prosím uveď názvy vrstiev a vlastností, ktoré si použil.

## Prečo

Hráč má vidieť iba miestnosť, v ktorej práve je. Pri dverách cez E vyberie inú miestnosť, doktor prejde otvorenými dverami do tmy a objaví sa v novej miestnosti. Výber cieľa, animáciu a prepnutie miestnosti spravím v hernom engine.

## Odpoveď (píše príjemca)

Hotovo v commite `d69aab3`. Jeden export je v [`web/mapa/prechody.json`](../web/mapa/prechody.json), vrstvy a vlastnosti sú rozpísané v [`web/mapa/PRECHODY.md`](../web/mapa/PRECHODY.md).

- `miestnosti`: obdĺžniky výrezu a vlastnosti `id`, `nazov`, `pozadie`, `docasnaGrafika`. Vlastnosť mapy `startMiestnost` je `ambulancia`.
- `dvere`: po jednej univerzálnej interakčnej zóne na miestnosť, s vlastnosťami `miestnost`, `grafikaX/Y/Sirka/Vyska`, `snimka0` až `snimka6` a `msNaSnimku`.
- `body`: dvojice `typ: vojdenie` a `typ: prichod` spárované cez `dvereId`; tiež bod `start` a body pacienta. `podlaha` a `prekazky` vymedzujú pohyb.

Overený je export cez Tiled a voľná plocha pri príchode do všetkých piatich miestností. Ambulancia má hotovú grafiku, ďalšie štyri výrezy majú dočasné pozadie na zapojenie prechodov.

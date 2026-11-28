# Prechody medzi miestnosťami

[prechody.json](prechody.json) je mapa pre pevné zábery. Každá miestnosť má viditeľný obdĺžnik 1 440 × 810 px. Pozície objektov a dverí sú v spoločných súradniciach mapy. Pri samostatnej scéne od nich odpočítaj `x` a `y` obdĺžnika miestnosti. Cesty k SVG sa vyhodnocujú voči URL mapy `/static/mapa/prechody.json`.

| Vrstva | Obsah |
|---|---|
| `miestnosti` | Obdĺžniky výrezu. Vlastnosti `id`, `nazov`, `pozadie` a `docasnaGrafika`. ID sú `ambulancia`, `vysetrovna`, `archiv`, `zasadacka`, `primar`. |
| `dvere` | Jeden obdĺžnik interakcie na miestnosť. Identifikátor dverí je názov objektu. `miestnost` určuje, kde sa nachádzajú. `grafikaX`, `grafikaY`, `grafikaSirka` a `grafikaVyska` určujú umiestnenie kresby. `snimka0` až `snimka6` sú cesty k snímkam. Stav 0 je zatvorený, 6 otvorený. Pri zatváraní obráť poradie. |
| `body` | `typ: vojdenie` je záverečný bod animácie za prahom. `typ: prichod` je miesto pre nohy hráča vo vnútri miestnosti, na voľnej podlahe mimo prekážok. Každý pár má rovnaké `dvereId`. V ambulancii sú tiež body `start`, `pacient_vchod` a `pacient_miesto`. |
| `podlaha`, `prekazky` | Polygón pohybu v každej miestnosti a pevné prekážky. Polygón Tiled má vrcholy relatívne k začiatku svojho objektu. Pri animovanom vojdení sa bod za prahom nachádza mimo oblasti bežného pohybu. |
| `grafika` | Obrazové vrstvy pozadí a zatvorených dverí, aby sa dali polohy pozrieť v editore. |

Vlastnosť mapy `startMiestnost` je `ambulancia`. Mapa odkazuje aj na grafiku doktora s kotvou pod nohami a na vrstvu `zatmenie` s odporúčanou dĺžkou `zatmenieMs`.

Ambulancia má hotovú kresbu a samostatný ľavý vstup pacienta. Jeho snímky sú v [ambulancia.json](ambulancia.json). Ostatné štyri výrezy majú spoločné dočasné SVG pozadie s voľnou podlahou, aby sa dali prechody zapojiť, kým budú hotové kresby. Pravé dvere a súradnice sa dajú použiť aj s finálnymi kresbami.

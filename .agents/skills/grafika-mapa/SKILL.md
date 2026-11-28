---
name: grafika-mapa
description: Grafika a mapa 2D hry – výber pixel-art balíkov a licencií, mapa nemocnice v Tiled (vrstvy, kolízie, objekty interakcie), sprity doktora, NPC a pacientov (server, rozvádzač, človek) v stavoch ok/zle/kriticky. Použi pri akejkoľvek práci vo web/grafika alebo web/mapa. Rola D (Martin).
---

# Grafika a mapa nemocnice

## Pravidlá
- **Jedna veľkosť dlaždíc: 32×32.** Jednotný štýl a farby.
- **Len grafika s licenciou, ktorá to dovoľuje** (ideálne CC0). Každý použitý balík zapíš do `web/grafika/LICENCIE.md`
  (názov, autor, odkaz, licencia). Nič z cudzích hier, filmov ani seriálov.
- Súbory: `web/grafika/tilesety/`, `web/grafika/postavy/<meno>.png` (spritesheet), `web/mapa/nemocnica.json` (export z Tiled).

## Mapa v Tiled (presne takto, engine na to spolieha)
- Mapa: dlaždice 32×32, chodba + 5 miestností (ambulancia, vyšetrovňa, archív, zasadačka, primár) podľa náčrtu v `HRA-2D.md`.
- Vrstvy dlaždíc: `podlaha`, `steny` (vlastnosť `kolizia: true`), `nabytok` (`kolizia: true`), `nad` (veci nad hráčom).
- Objektová vrstva **`interakcie`**: obdĺžniky s vlastnosťami `typ`, `ciel`, `nazov` (zoznam typov je v `HRA-2D.md`).
  Vo vyšetrovni má každý prístroj `typ: pristroj` a `ciel` = hodnota `prop` z pacientov (termokamera, ct, laboratorium, smart_sken, logy, analyzator…).
- Body: `start` (hráč), `pacient_vchod` (dvere, kde pacient príde), `pacient_miesto` (kde si sadne).
- Export: *File → Export As → JSON*, **tileset vložený do mapy** (Embed tileset), cesty k obrázkom relatívne.

## Postavy
- **Doktor (hráč):** chôdza v 4 smeroch, 3–4 snímky na smer, jeden spritesheet.
- **NPC:** pacient-človek, sprievod, laborantka, archivár, 3 doktori tímu, primár (stačí stojaci/sediaci, môžu jemne „dýchať“).
- **Pacienti, ktorí nie sú ľudia:** server a rozvádzač, každý v 3 stavoch: `ok`, `zle` (dym, iskry), `kriticky`.
  Kresli v Piskel (online, zadarmo) alebo Aseprite. Môže pomôcť AI (SVG → export do PNG 32×32 alebo 64×64).

## Poradie
1. Rýchla **škaredá mapa** s vrstvami a objektmi → pushni hneď, aby Tomáš mohol testovať.
2. Pekná mapa z vybraného balíka.
3. Doktor (chôdza) → NPC → server a rozvádzač → stavy a animácie.

## Overenie
- Mapa sa otvorí v Tiled bez chýbajúcich obrázkov a objekty majú `typ`, `ciel` a `nazov`.
- Tomáš potvrdí, že sa načíta v hre. Kolízie sedia (cez stenu sa nedá prejsť).

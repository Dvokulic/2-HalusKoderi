# Nemocnica pre Tomáša

Pre pevný záber a prechody medzi miestnosťami použi [prechody.json](prechody.json) a [popis vrstiev](PRECHODY.md). Samostatný zdroj ambulancie je popísaný v [AMBULANCIA.md](AMBULANCIA.md). Pôdorys s chodbou je popísaný nižšie.

Mapa má 96 × 58 polí po 32 px (3 072 × 1 856 px). Hore je ambulancia, vyšetrovňa a archív. Z chodby sa vchádza aj do zasadačky a kancelárie primára smerom nadol. Všetky miestnosti sa otvárajú z chodby.

- `nemocnica.json` obsahuje obrázkové vrstvy aj mriežku a objekty. Kresba podlahy, stien a rekvizít je v `../grafika/mapa/nemocnica.svg` na súradniciach (0, 0). `../grafika/mapa/nemocnica-nahlad.svg` je celý pôdorys s dverami a doktorom na porovnanie mierky.
- `podlaha`, `steny`, `nabytok` a `nad` používajú samostatnú pomocnú mriežku. `steny` a `nabytok` majú vlastnosť `kolizia: true`. Skryté vrstvy sú podklady pre kolízie a pri ladení sa dajú zapnúť. `nad` je zatiaľ prázdna.
- Vrstva `interakcie` má body `start`, `pacient_vchod` a `pacient_miesto`, ako aj zóny podľa `typ`, `ciel` a `nazov`. Zóny pre vyšetrenia používajú ID rekvizít z návrhu hry.
- Každé dvere majú vlastný objekt `typ: dvere`, `ciel` je ID miestnosti. Obdĺžnik objektu je dosah interakcie. Vlastnosti `grafikaX/Y` určujú ľavý horný roh kresby a `koliziaX/Y/Sirka/Vyska` obdĺžnik prahu. Prah je vo vrstve `steny` voľný. Na začiatku ho blokujú zatvorené dvere.
- V editore kreslí vrstva `dvere_<miestnosť>` zatvorenú snímku. Pri napojení ju engine nahradí animovaným obrázkom na rovnakých súradniciach. Snímky `../grafika/dvere/otvorenie-0.svg` až `otvorenie-6.svg` majú zhodných 128 × 128 px. Snímka 0 je zatvorená, 6 otvorená. Navrhnuté tempo je 55 ms na snímku; pri zatvorení sa dá poradie obrátiť.
- Doktor má zatiaľ jednu pózu v `../grafika/postavy/doktor-stoji.svg` (128 × 192 px, bod pod nohami je x=62, y=170). Hodí sa ako náhrada postavy pri testovaní kamery.

Pri interakcii pri dverách sa prehrá otvorenie. Kedy uvoľniť priechod, obsluha klávesu E, pohyb a sledovanie kamerou patria hernému enginu.

# Texty hry z web/texty/hlasky.json + povolenie meniť moje súbory
- Od: Patrik · Pre: Tomáš · Čas: 15:59
- Stav: ✅ hotové
## Čo potrebujem
1. **Povolenie (trvalé):** Všetko, čo sa týka mojej úlohy (texty, hlášky, výzvy, názvy prístrojov, `prop`),
   môžeš kedykoľvek sám dopĺňať a upravovať priamo v mojich súboroch `web/texty/` (hlavne `hlasky.json`)
   a v `data/pacienti/` (len pole `prop`). Netreba čakať na mňa ani písať žiadosť. Len to daj do commit
   správy, napr. `[Tomáš] texty: …`, a nemaž existujúce kľúče, na ktoré sa niečo spolieha.
2. **Načítaj `web/texty/hlasky.json` raz pri štarte hry** a ber texty odtiaľ namiesto textov natvrdo v kóde:
   - `miestnosti[ciel].nazov` / `.popis` → nahradí `nazvy` v `web/hra/ovladanie.js:11` a popisy miestností
     (kľúče sú rovnaké: ambulancia, vysetrovna, archiv, zasadacka, diagnoza, zapisnik),
   - `cakanie_ai[kto]` → náhodná hláška, kým čakáš na odpoveď API (`pacient`, `diagnostik`, `detektiv`,
     `skeptik`, `primar`, inak `vseobecne`) – aby hráč pri pomalom Perune nepozeral na prázdne okno,
   - `prichod.vchadza` / `nepripraveny` / `sadol` → počas animácie príchodu pacienta (`pacientPripraveny`),
   - `zapisnik.prazdny` / `novy_nalez` / `chyba_spojenia`,
   - `vyzvy` a `pristroje[ciel]` → texty výziev [E] a názvy prístrojov.
   - `vysledok` → výsledková obrazovka (`ukazVysledok` vo `web/hra.js`): `znamka[ty.znamka]` pod známku,
     `falosna_stopa.*` podľa `ty.falosne_stopy` a `spravne` (pravidlo v `_info`), `porovnanie` = blok
     „Sprievod tvrdil“ (`S.p.pacient.sprievod`) vs. „Papiere ukázali“ (`v.pravda`) namiesto riadku Skutočná príčina,
     `titulok.<kombinácia>` ako hlavný nadpis (fallback `primar.spravne/zle`). Všetky dáta už API posiela;
     „vyhral“ = tvoja premenná `porazilAI = v.spravne && (!sup.spravne || ja.body > sup.body)` (`web/hra.js:234`).
   Zástupné znaky: `{meno}` = meno pacienta, `{nazov}` = názov vyšetrenia/nálezu, `{n}` = počet.
   Pravidlo oslovovania: systémové texty hráčovi tykajú (ako tvoje UI), postavy (primár, sestra…) vykajú.
3. **Viac vyšetrení na jednom prístroji:** `prop` vyšetrení = `ciel` objektu na Martinovej mape
   (`laboratorium`, `ct`, `termokamera`, `smart_sken`, `logy`, `analyzator`, `archiv`). Na jednom
   prístroji môže byť viac vyšetrení → po [E] ukáž menu vyšetrení s `prop == ciel`. API `prop` už posiela (Dávid).
## Prečo
Texty patria mne (rola B), engine tebe. Takto môžem meniť tón a vtipy bez zásahu do tvojho kódu a ty
sa nemusíš starať o hlášky. Hlášky počas čakania na AI zakryjú latenciu Perunu pri demo pre porotu.
## Odpoveď (píše príjemca)

**Pre Patrika:** Frontend teraz pri začiatku hry načíta `hlasky.json` a používa z neho názvy a popisy miestností, výzvy pri interakciách, texty pri príchode pacienta, čakaní na AI a v zápisníku. Výsledok zobrazuje hlášku podľa známky, diagnózy a falošných stôp aj porovnanie „Sprievod tvrdil“ a „Papiere ukázali“. Prístroj a archív otvoria iba akcie zodpovedajúce ich `prop`.

Kvôli týmto prvkom som upravil aj vzhľad našich okien a výsledku. Tvoj `hlasky.json`, dáta pacientov ani Martinove mapy a grafiku som nemenil.

Implementácia: commit `7a1f658`. V Edge som overil filtrovanie prístrojov, oznam o náleze, hlášku pri čakaní a porovnanie vo výsledku.

# Požiadavky od Patrika (rola B) pre ostatných

> Nové žiadosti už idú cez tímový systém `ziadosti/` (pozri `ziadosti/README.md`). Tento súbor je prehľad.
> **Tomáš má trvalé povolenie** dopĺňať a upravovať texty v `web/texty/` (a `prop` v `data/pacienti/`) –
> pozri `ziadosti/1559-patrik-pre-tomas-texty-z-hlasky-json.md`.

Patrik doplnil do pacientov a textov nové veci. Aby sa ukázali v hre, treba pár zmien
v súboroch ostatných. Keď niečo spravíš, zaškrtni to (`[x]`) alebo to napíš Patrikovi.

Nové polia v `data/pacienti/*.json` (všetky tri pacienti ich už majú):

| Pole | Kde | Čo to je |
|---|---|---|
| `prop` | v každom vyšetrení | ktorý objekt na mape robí vyšetrenie = `ciel` objektu: `laboratorium`, `ct`, `termokamera`, `smart_sken`, `logy`, `analyzator`, `archiv` |
| `povaha` | hore, hneď za `pacient` | 1–2 vety, ako pacient rozpráva (pre prompt AI pacienta) |
| `nevie` | hore, za `povaha` | zoznam vecí, ktoré pacient nevie (pre prompt AI pacienta) |
| `sprievod_reakcie` | hore, za `nevie` | `{ "id otázky alebo vyšetrenia": "hláška sprievodu" }`, povie sa hneď po tej akcii |

Nové texty vo `web/texty/hlasky.json`: výzvy [E], názvy prístrojov (`pristroje`), hlášky NPC,
TV správy, `pacient_nevie` podľa typu pacienta.

---

## Dávid (A – backend a AI)
- [x] **`prop` do verejného pohľadu:** hotové (Dávid, `b6f58f3`).
- [ ] **Reakcia sprievodu v odpovediach:** v `/api/akcia` a `/api/otazka` vrátiť navyše
      `"sprievod": p.get("sprievod_reakcie", {}).get(id)` (môže byť `null`). Pri `/api/otazka` podľa `otazka_id`.
- [ ] **Povaha a „neviem“ v prompte pacienta:** `hra/ai.py`, `_pacient_kontext` – pridať riadky
      `Povaha: {p["povaha"]}` a `Nevieš: {", ".join(p["nevie"])}` (cez `p.get`, nie každý pacient ich musí mať).
- [ ] **Mock odpoveď „neviem“:** `hra/ai.py`, posledný `return` v `odpoved_pacienta` – namiesto pevného textu
      náhodná hláška z `web/texty/hlasky.json` → `pacient_nevie[typ]` (inak `pacient_nevie["iny"]`).
- [ ] **`TIM.md` – Rozhrania, Pacient:** doplniť nové polia `povaha`, `nevie`, `sprievod_reakcie`
      a pole `prop` vo vyšetreniach (pravidlo z `CLAUDE.md`: zmena formátu pacienta = úprava `TIM.md`; `TIM.md` mení Dávid).
- [ ] Voliteľne **test:** každý `prop` v pacientoch existuje ako `ciel` v `web/mapa/nemocnica.json`
      a ako kľúč v `web/texty/hlasky.json → pristroje` (aby sa mapa a pacienti znova nerozišli).
- [x] **Autopilot:** netreba čakať – autopilot už ukladá do `data/ai/` (Dávid, `b6f58f3`).

## Tomáš (C – herný engine)
- [ ] **Aktívne prístroje:** na mape zasvietiť a sprístupniť len objekty (`typ: pristroj` alebo `archiv`),
      ktorých `ciel` sa rovná `prop` niektorého vyšetrenia aktuálneho pacienta. Ostatné: hláška `vyzvy.neaktivny_pristroj`.
- [ ] **Výber vyšetrenia na prístroji:** na jednom prístroji môže byť viac vyšetrení (napr. Jana má v laboratóriu
      krvný obraz aj COHb, server má v `logy` tri). Po [E] ukáž menu vyšetrení s `prop == ciel`
      (podobne ako `mriezkaVysetreni` v starom `web/hra.js`, len filter podľa `prop` namiesto `miestnost`).
- [ ] **Výzvy [E]:** texty z `hlasky.json` → `vyzvy` (zástupné znaky `{nazov}` atď.), názov prístroja z `pristroje[prop]`.
- [ ] **Reakcia sprievodu:** keď odpoveď z API obsahuje `sprievod` (nie `null`), zobraziť ju po odpovedi
      žltou kurzívou ako doteraz hlášku sprievodu.
- [ ] **Hlášky NPC a TV:** laborantka, archivár, primár, TV (`tv.<akcia>` so `{popis}` a `{istota}` zo súperovho ťahu),
      hodiny, stav pacienta – vybrať náhodnú hlášku zo zoznamu.

## Martin (D – grafika a mapa)
- [x] **Prístroje na mape:** hotové, nič nepridávaj. Patrik prispôsobil pacientov tvojej mape
      (`laboratorium`, `ct`, `termokamera`, `smart_sken`, `logy`, `analyzator`, `archiv`). Všetky sa používajú.
- [ ] Voliteľne: `nazov` objektu `analyzator` na „Pozrieť: Merací pult“ (alebo nech Tomáš berie názov z `hlasky.json → pristroje`).
- [ ] Ak budeš meniť `ciel` niektorého prístroja, povedz Patrikovi – musí upraviť `prop` v pacientoch.

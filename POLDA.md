# 🎨 Plán: hra v štýle Polda

> **Stav: PLÁNUJEME, nič z tohto ešte nie je postavené.** Mechaniky, AI a bodovanie sú v [`HRA.md`](HRA.md)
> a v kóde už fungujú. Tu je, **ako má hra vyzerať a ovládať sa**, a kto čo spraví.
> Inšpirujeme sa žánrom (česko-slovenská kreslená point-and-click adventúra s humorom), ale **všetka
> grafika, postavy a texty sú naše vlastné**. Nič nekopírujeme z hry Polda.

## Ako to má pôsobiť
- **Celoobrazovkové kreslené scény** (16:9) namiesto panelov s tlačidlami. Každá miestnosť je obrázok.
- **Klikáš na veci v scéne:** na pacienta, stôl, prístroj, šuplík, dvere. Pri prejdení myšou sa ukáže popis („Termokamera“, „Dvere na chodbu“).
- **Doktor (ty) je postavička v scéne.** Prejde tam, kam klikneš (verzia 2, najprv môže len stáť).
- **Dialógy ako v adventúre:** dole bublina s textom a **výber odpovedí/otázok** (1, 2, 3…) + voľná otázka.
- **Humor:** pacient-server kašle dátové pakety, rozvádzač iskrí, údržbár Fero všetko vie najlepšie, Skeptik je uštipačný.
- **Inventár = zápisník nálezov.** Výsledky vyšetrení sú papiere v inventári. Klasická adventúrová mechanika:
  **„použi nález na doktora“** = ukážeš papier Detektívovi a on k nemu niečo povie (to je porada s tímom).

## 🗺️ Mapa nemocnice
```
                 ┌───────────────┐
                 │  📋 Kancelária │  ← tu stanovíš diagnózu (primár)
                 │    primára     │
                 └───────┬───────┘
┌────────────┐   ┌───────┴────────────────────┐   ┌────────────┐
│ 🪑 Ambulancia├───┤  🚪 CHODBA (rozcestník)     ├───┤ 🔬 Vyšetrovňa│
│  pacient   │   │  📺 TV: správy o súperovi    │   │  prístroje │
└────────────┘   │  ⏱ veľké hodiny (čas)        │   └────────────┘
                 │  🪧 nástenka (rebríček)      │
┌────────────┐   │                             │   ┌────────────┐
│ 🗄️ Archív   ├───┤                             ├───┤ 👨‍⚕️ Zasadačka│
│ šuplíky    │   └─────────────────────────────┘   │ 3 doktori  │
└────────────┘                                     └────────────┘
```
- **Chodba** je rozcestník. Hodiny na stene ukazujú čas pacienta. **Televízor** hlási, čo práve robí súper:
  „Mimoriadne správy: Nemocnica sv. Moriartyho práve objednala termovíziu!“ (namiesto lišty v rohu).

## Scény a klikateľné miesta (hotspoty)
| Scéna | Hotspoty | Čo spravia |
|---|---|---|
| 🪑 Ambulancia | pacient · karta na stole · sprievod (Fero/Maťo…) · dvere | rozhovor s výberom otázok · prečítať kartu · sprievod povie svoj (zlý) názor · na chodbu |
| 🚪 Chodba | 5 dverí · TV · hodiny · nástenka | presun · súperove správy · koľko času ostáva · rebríček |
| 🔬 Vyšetrovňa | každý prístroj = 1 vyšetrenie (termokamera, CT, laboratórium, analyzátor siete, SMART skener…) · laborantka | klik na prístroj = objednať (ukáže cenu a čas, potvrdenie) · laborantka vtipne okomentuje |
| 🗄️ Archív | šuplíky / šanóny = archívne záznamy · archivár | otvoriť záznam |
| 👨‍⚕️ Zasadačka | Diagnostik · Detektív · Skeptik · tabuľa | rozhovor: výber úrovne (💡 / 💡💡 / 💡💡💡) · **použiť nález z inventára na doktora** · na tabuľu napíšeš hypotézu |
| 📋 Kancelária primára | primár · formulár diagnózy | stanoviť diagnózu → výsledková scéna |
| 🏆 Výsledok | primár hodnotí, vedľa „správy“ súpera | ty vs. súper vs. optimum (už hotové, len prekresliť) |

**Prístroje sa menia podľa typu pacienta:** pri človeku CT a laboratórium, pri serveri SMART skener
a logy, pri rozvádzači termokamera a analyzátor. Riešenie: v dátach pacienta má každé vyšetrenie pole `prop`
(napr. `"termokamera"`) a vyšetrovňa nakreslí tie prístroje, ktoré pacient potrebuje.

## Grafika: pravidlá štýlu (vlastná, jednotná)
- **Formát:** SVG, scéna `viewBox="0 0 1600 900"`. Postavy ako samostatné SVG, aby sa dali hýbať.
- **Štýl:** kreslený, hrubé čierne obrysy, teplé farby, mierne prehnané proporcie (veľké hlavy, nosy).
- **Paleta:** pastelová nemocničná zelená a krémová na steny, drevo na nábytok, výrazné akcenty pre klikateľné veci.
- **Pacienti podľa typu** (človek / server / rozvádzač / účet / …) v **3 stavoch:** `ok`, `zle`, `kriticky`.
  Stav sa mení podľa zostávajúceho času.
- **Animácie (CSS):** dýchanie a blikanie postáv, iskry z rozvádzača, dym zo servera, vchod pacienta do dverí.
- **Kde vziať grafiku rýchlo:** (1) AI v editore nakreslí SVG podľa týchto pravidiel, (2) ručná kresba na papier
  → odfotiť → obkresliť do SVG, (3) voľné ikony s licenciou CC0. **Nič z cudzích hier ani filmov.**
- **Súbory:** `web/grafika/sceny/<scena>.svg`, `web/grafika/postavy/<typ>-<stav>.svg`, `web/grafika/prvky/<prop>.svg`.

## Technika: scénový engine
Grafika, texty aj logika sa robia paralelne vďaka tomu, že **scény sú dáta**:
```json
// web/sceny/ambulancia.json
{"id": "ambulancia", "pozadie": "grafika/sceny/ambulancia.svg",
 "postavy": [{"id": "pacient", "x": 62, "y": 40, "sirka": 22}],
 "hotspoty": [
   {"id": "pacient", "nazov": "Pacient", "x": 60, "y": 35, "w": 25, "h": 55, "akcia": {"typ": "dialog", "ciel": "pacient"}},
   {"id": "karta", "nazov": "Karta pacienta", "x": 30, "y": 62, "w": 12, "h": 8, "akcia": {"typ": "karta"}},
   {"id": "dvere", "nazov": "Na chodbu", "x": 2, "y": 20, "w": 10, "h": 70, "akcia": {"typ": "chod", "ciel": "chodba"}}
 ]}
```
- Súradnice v **percentách**, aby to sedelo pri každej veľkosti okna.
- Typy akcií: `chod` (iná scéna), `dialog`, `karta`, `vysetrenie` (id z pacienta), `archiv`, `tim`, `diagnoza`, `tv`, `rebricek`.
- **Backend sa nemení.** Engine volá to isté API ako teraz (`/api/akcia`, `/api/otazka`, `/api/tim`, `/api/diagnoza`).
  Pribudne len **„použi nález na doktora“** = `/api/tim` s parametrom `nalez` (rieši A).
- Ladiaci režim: klávesa `H` zobrazí obdĺžniky hotspotov, aby sa dali ľahko umiestniť na obrázok.

---

## 👥 Rozdelenie úloh

| Kto | AI | Čo robí | Súbory |
|---|---|---|---|
| **A: Dávid** | Claude | AI postavy a backend: Perun, „použi nález na doktora“, súper a optimum (`hra.autopilot`), eval, **Devpost** | `hra/`, `vysledky/` |
| **B** | Claude | **Obsah a humor:** pacienti, dialógy, texty hotspotov, hlášky laborantky, archivára, primára a TV správ, `prop` pre vyšetrenia | `data/pacienti/`, `web/texty/` |
| **C** | Codex | **Scénový engine:** scény z JSON, hotspoty, popisky, dialógy s výberom, inventár, prechody, TV, hodiny | `web/hra.js`, `web/styl.css`, `web/sceny/*.json` |
| **D** | Codex | **Grafika a animácie:** SVG scény, postavy v 3 stavoch, prístroje, animácie, (zvuky) | `web/grafika/` |

### Prvé prompty (keď začneme stavať)
**A (Claude):**
> Prečítaj POLDA.md, HRA.md a TIM.md. Som rola A. Napoj hru na Perun (údaje mám v .env), over, že pacient
> a tím odpovedajú cez model. Potom pridaj do /api/tim voliteľný parameter `nalez` (id nálezu z inventára),
> aby doktor komentoval konkrétny papier, aj s testom. Nakoniec python -m hra.autopilot a python -m hra.eval.

**B (Claude):**
> Prečítaj POLDA.md a HRA.md. Som rola B. Pre každého pacienta v data/pacienti doplň ku každému vyšetreniu
> pole `prop` (aký prístroj ho robí) a vytvor web/texty/hlasky.json: vtipné hlášky laborantky, archivára,
> primára, TV správy o súperovi a popisy hotspotov. Štýl je kreslená humorná adventúra, po slovensky.
> Potom pridaj 4 pacientov z oficiálneho zadania.

**C (Codex):**
> Prečítaj POLDA.md. Som rola C. Prerob web/ na scénový engine: scény sa načítajú z web/sceny/*.json
> (formát v POLDA.md), hotspoty v percentách s popiskou pri prejdení myšou, dialóg s výberom možností,
> inventár nálezov, chodba ako rozcestník, TV so súperom, hodiny. Kým D nemá grafiku, použi farebné
> zástupné obdĺžniky. Backend ani API nemeň. Klávesa H zobrazí hotspoty.

**D (Codex):**
> Prečítaj POLDA.md, časť Grafika. Som rola D. Nakresli v SVG (viewBox 0 0 1600 900) scény ambulancia,
> chodba, vyšetrovňa, archív, zasadačka a kancelária primára v jednotnom kreslenom štýle podľa pravidiel.
> Potom postavy: pacient človek, server a rozvádzač v stavoch ok, zle a kriticky, doktor hráč, 3 doktori tímu
> a primár. Ukladaj do web/grafika/. Žiadna grafika z cudzích hier.

### Poradie a čas
| Kedy | A | B | C | D |
|---|---|---|---|---|
| **do 17:00** | Perun, autopilot, eval, **Devpost submit** (so súčasnou verziou) | `prop` + hlášky, 1 nový pacient | engine + chodba + ambulancia (zástupné tvary) | ambulancia + chodba + pacient človek |
| **večer** | „použi nález“, ladenie súpera | +3 pacienti zo zadania | všetky scény, inventár, TV | zvyšné scény, server + rozvádzač |
| **noc** | eval na všetkých pacientoch | elektro pacienti s Dávidom | animácie, prechody, výsledková scéna | stavy postáv, animácie, zvuky |
| **ráno** | čísla do pitchu | scenár pitchu | opravy | screenshoty, video |

**Pravidlo:** do 17:00 sa na Devpost odovzdá **súčasná verzia** (funguje). Polda verzia ju nahradí, až keď bude hrateľná celá.

## ❓ Na dohodnutie pred štartom
- Chodí doktor po scéne (viac práce, viac Poldu), alebo stačí pohľad z prvej osoby a klikanie?
- Ručne kreslená grafika (krajšia a originálnejšia), alebo AI nakreslené SVG (rýchlejšie)?
- Zvuky a hudba áno alebo nie?
- Kto bude pri pitchi „hráč“ a ktorého pacienta ukážeme?

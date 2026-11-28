# 🎮 Plán: 2D hra s pohybom po nemocnici (pohľad zhora)

> **Stav: PLÁNUJEME, nič z tohto ešte nie je postavené.** Mechaniky, AI a bodovanie sú v [`HRA.md`](HRA.md)
> a v kóde už fungujú (backend sa nemení). Tu je, **ako bude vyzerať svet hry a ovládanie**, a kto čo spraví.

## Ako to má pôsobiť
Pixelartová 2D hra zhora (štýl ako Stardew Valley / Pokémon). **Chodíš doktorom po celej nemocnici**,
prídeš k človeku alebo k veci, zobrazí sa **„[E] Porozprávať sa“** a stlačíš E. Kamera ide za tebou.
```
┌──────────── NEMOCNICA (pohľad zhora) ────────────┐
│ ┌─AMBULANCIA─┐   ┌─VYŠETROVŇA──┐  ┌─ARCHÍV──┐  │
│ │  🪑 🤒     │   │ [CT] [LAB]  │  │ ▤ ▤ ▤ ▤ │  │
│ │   stôl  👷 │   │  👩‍🔬        │  │   🧓    │  │
│ └────┬───────┘   └──────┬──────┘  └────┬────┘  │
│ ═════╧══════ CHODBA ════╧══════════════╧═════  │
│      📺 TV       🧑‍⚕️ ← ty (WASD)      ⏱  🪧     │
│ ═════╤═════════════════════╤════════════════   │
│ ┌─ZASADAČKA─────┐   ┌─PRIMÁR──┐               │
│ │ 🧑‍⚕️ 🔎 😈  ⬜   │   │  📋 👴   │               │
│ └───────────────┘   └─────────┘               │
└────────────────────────────────────────────────┘
   [E] Porozprávať sa s pacientom
```

## Ovládanie
| Kláves | Akcia |
|---|---|
| **WASD / šípky** | chôdza (kolízie so stenami a nábytkom). **Len klávesnica, myšou sa nechodí.** |
| **E** | interakcia s človekom / vecou, pri ktorej stojíš |
| **I** / **Tab** | inventár = zápisník nálezov |
| **Esc** | zavrieť dialóg |
| **H** (ladenie) | ukáže interakčné zóny |

## Kto a čo je v nemocnici
| Miestnosť | Ľudia a veci | Interakcia → existujúce API |
|---|---|---|
| 🪑 Ambulancia | **pacient** (podľa typu: človek, server, rozvádzač…) · **sprievod** (Fero, Maťo…) · karta na stole | rozhovor s výberom otázok + voľná otázka (`/api/akcia`, `/api/otazka`) · sprievod povie svoj (zlý) názor · prečítať kartu |
| 🔬 Vyšetrovňa | **prístroje** (termokamera, CT, laboratórium, SMART skener…) · laborantka | prístroj = vyšetrenie, ukáže cenu a čas, potvrdenie (`/api/akcia`) · laborantka vtipkuje |
| 🗄️ Archív | **skrine / šanóny** · archivár | skriňa = archívny záznam (`/api/akcia`) |
| 👨‍⚕️ Zasadačka | **Diagnostik, Detektív, Skeptik** · tabuľa | rozhovor s výberom úrovne 💡/💡💡/💡💡💡 (`/api/tim`) · **„ukáž nález“** z inventára · tabuľa = napíš hypotézu |
| 👴 Primár | primár · formulár | stanoviť diagnózu (`/api/diagnoza`) → výsledková obrazovka |
| 🚪 Chodba | **TV** · hodiny · nástenka | TV hlási súperove ťahy („Mimoriadne správy: Nemocnica sv. Moriartyho objednala CT!“) · zostávajúci čas · rebríček |

- **Prístroje podľa pacienta:** v dátach pacienta dostane každé vyšetrenie pole `prop` (napr. `"termokamera"`).
  Na mape je viac prístrojov, aktívne (svietia, dá sa s nimi interagovať) sú len tie, ktoré daný pacient má.
- **Čas beží len akciami** (ako teraz). Chôdza čas neberie, aby sa nikto nestresoval z ovládania.
- **Príchod pacienta:** na začiatku hry pacient **vojde dverami z chodby** (animácia chôdze), dôjde na svoje miesto
  v ambulancii a sadne si. Až potom sa s ním dá hovoriť.
- **Stav pacienta** (ok / zle / kriticky) sa mení s ubúdajúcim časom: iný sprite a bublina „😵“.

## Technika
**Svet v hre (canvas) + UI v HTML nad ním.** Dialógy, inventár, HUD a výsledok sú HTML okná,
väčšinu logiky prevezmeme z terajšieho `web/hra.js`.

| Časť | Nástroj |
|---|---|
| Herný engine | **Phaser 3** (JS framework na 2D hry: pohyb, kolízie, kamera, animácie, Tiled mapy). Súbor `phaser.min.js` uložíme do `web/lib/`, nie z CDN. |
| Mapa nemocnice | **Tiled** (zadarmo, klikací editor máp) → export JSON → Phaser ho načíta priamo |
| Grafika | voľné pixel-art balíky s licenciou **CC0** (bez obmedzení) alebo s licenciou, ktorá dovoľuje voľné použitie. Kandidáti nižšie. |
| Backend | bez zmeny (`hra/server.py`), pribudne len „ukáž nález“ v `/api/tim` |

### Kandidáti na grafiku (D vyberie a overí licenciu)
- **MetroCity: Free Top Down Interior Asset Pack** (itch.io, JIK-A-4): moderné interiéry, licencia CC0
- **Pixel Hospital Tileset 32×32** (itch.io, jackburton84): nemocničné postele, monitory, kvapačky, vozíky. Podľa autora zadarmo aj na komerčné použitie, licenciu treba overiť.
- **Kenney: Roguelike Indoor pack + Roguelike Characters** (kenney.nl): nábytok a postavičky, CC0
- Pravidlo: **jedna veľkosť dlaždíc** (ideálne 32×32), zladené farby, licencie zapísané do `web/grafika/LICENCIE.md`.
- Pacienti „server“ a „rozvádzač“ nebudú v žiadnom balíku. **Nakreslíme ich sami** (pixel art 32×32 v Piskel alebo Aseprite, alebo cez AI ako SVG → PNG).

### Rozhranie mapa ↔ engine (aby D a C nečakali na seba)
V Tiled mape `web/mapa/nemocnica.json`:
- vrstvy: `podlaha`, `steny` (vlastnosť `kolizia: true`), `nabytok` (kolízia), `nad` (veci nad hráčom)
- objektová vrstva **`interakcie`**, každý objekt (obdĺžnik) má vlastnosti:
  ```
  typ:    pacient | sprievod | karta | pristroj | archiv | doktor | tabula | primar | tv | hodiny | nastenka | npc
  ciel:   napr. "termokamera" (prop), "detektiv", "laborantka"
  nazov:  text výzvy, napr. "Pozrieť termokameru"
  ```
- objekt **`start`** = kde sa objaví hráč, objekt **`pacient_vchod`** = dvere, kde pacient príde, objekt **`pacient_miesto`** = kde sedí pacient.
- C môže začať hneď s **testovacou mapou z farebných štvorcov**. Keď D dodá hotovú mapu, len sa vymení súbor.

---

## 👥 Rozdelenie úloh

Ako začať krok za krokom: **[`TIM.md`](TIM.md)**.

| Kto | AI | Úloha | Súbory |
|---|---|---|---|
| **A: Dávid** | Claude | AI postavy a backend: Perun, „ukáž nález“ v `/api/tim`, súper a optimum (`hra.autopilot`), eval, **Devpost**, spájanie častí | `hra/`, `vysledky/` |
| **B: Patrik** | Claude | **Obsah a humor:** pacienti, pole `prop`, dialógy a hlášky NPC (laborantka, archivár, primár, TV správy, sprievod), texty výziev | `data/pacienti/`, `web/texty/` |
| **C: Tomáš** | Codex | **Herný engine (Phaser):** pohyb, kolízie, kamera, interakcie [E], HTML okná (dialóg, inventár, HUD, výsledok), napojenie na API | `web/hra/*.js`, `web/index.html`, `web/styl.css` |
| **D: Martin** | Codex | **Grafika a mapa:** výber balíkov a licencie, mapa nemocnice v Tiled, sprite doktora (chôdza 4 smery), NPC, pacient server a rozvádzač v 3 stavoch | `web/grafika/`, `web/mapa/` |

### Prvé prompty (keď začneme stavať)
**A: Dávid (Claude):**
> Prečítaj HRA-2D.md, HRA.md a TIM.md. Som rola A. Napoj hru na Perun (údaje mám v .env), over, že pacient
> a tím odpovedajú cez model. Pridaj do /api/tim voliteľný parameter `nalez` (id nálezu z inventára), aby
> doktor komentoval konkrétny papier, aj s testom. Potom python -m hra.autopilot a python -m hra.eval.

**B: Patrik (Claude):**
> Prečítaj HRA-2D.md a HRA.md. Som rola B. Ku každému vyšetreniu v data/pacienti doplň pole `prop`
> (termokamera, ct, laboratorium, smart_sken, logy, analyzator…). Vytvor web/texty/hlasky.json s vtipnými
> hláškami NPC (laborantka, archivár, primár, sprievod, TV správy o súperovi) a textami výziev [E].
> Štýl je humorná pixelartová hra, po slovensky. Potom pridaj 4 pacientov z oficiálneho zadania.

**C: Tomáš (Codex):**
> Prečítaj HRA-2D.md. Som rola C. Postav vo web/ hru v Phaser 3 (phaser.min.js ulož do web/lib):
> top-down pohyb WASD a šípkami, kolízie, kamera za hráčom, načítanie Tiled mapy web/mapa/nemocnica.json
> (formát v HRA-2D.md). Ovládanie len klávesnicou, bez zvukov. Na začiatku pacient vojde dverami
> (`pacient_vchod`) a dôjde na `pacient_miesto`. Kým nie je mapa od D, vytvor testovaciu mapu z farebných obdĺžnikov. Pri objekte
> z vrstvy `interakcie` ukáž výzvu „[E] …“ a po stlačení otvor HTML okno: dialóg s pacientom, vyšetrenie,
> poradu s tímom alebo diagnózu. Použi existujúce API a logiku z web/hra.js. Backend nemeň.

**D: Martin (Codex):**
> Prečítaj HRA-2D.md, časť Technika. Som rola D. Over licencie kandidátov na grafiku, vyber jeden zladený
> set 32×32 a zapíš licencie do web/grafika/LICENCIE.md. Postav v Tiled mapu nemocnice (chodba + 5 miestností)
> s vrstvami a objektmi `interakcie` presne podľa HRA-2D.md a exportuj ju do web/mapa/nemocnica.json.
> Potom sprite doktora (chôdza v 4 smeroch) a pacientov server a rozvádzač v stavoch ok, zle a kriticky.

### Poradie a čas
| Kedy | Dávid | Patrik | Tomáš | Martin |
|---|---|---|---|---|
| **do 17:00** | Perun, autopilot, eval, **Devpost submit so súčasnou verziou** | `prop` + hlášky | pohyb + testovacia mapa + [E] dialóg s pacientom | grafika vybraná, prvá verzia mapy |
| **večer** | „ukáž nález“, ladenie súpera | +3 pacienti zo zadania | všetky interakcie, inventár, HUD, TV | celá mapa, doktor, NPC |
| **noc** | eval na všetkých pacientoch, spájanie | elektro pacienti s Dávidom | výsledková obrazovka, prechody, animácia príchodu pacienta | pacienti server a rozvádzač, stavy, animácie |
| **ráno** | čísla do pitchu, finálny Devpost | scenár pitchu | opravy | screenshoty, video |

**Pravidlo:** o 17:00 sa na Devpost odovzdá **súčasná verzia** (funguje). 2D verzia ju nahradí, až keď bude hrateľná celá,
najneskôr v nedeľu ráno. Ak by sa nestihla, súčasná verzia je záloha.

## ✅ Rozhodnuté (28. 11., 14:45)
- **Ovládanie len klávesnicou** (WASD / šípky + E). Chodenie myšou nebude.
- **Zvuky zatiaľ nie.** Možno neskôr, ak ostane čas.
- **Pacient prichádza dverami** z chodby a sadne si v ambulancii.

## ❓ Ešte otvorené
- Ktorého pacienta ukážeme porote a kto bude hrať? (rozhodneme neskôr)

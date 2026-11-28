# 🏥 Nemocnica HalušKóderi: návrh hry

> Živý dokument. Upravujte ho, keď sa niečo zmení. **✅ = už je v hre**, **🔲 = nápad / treba spraviť.**
>
> 🎨 **Vzhľad a ovládanie v štýle Polda (scény, hotspoty, inventár) plánujeme v [`POLDA.md`](POLDA.md).**

## Jednou vetou
Point-and-click hra v štýle Poldu: si doktor v nemocnici, kde sa lieči **čokoľvek** (ľudia, servery,
rozvádzače, bankové účty…). Každý pacient klame alebo nevie, čo mu je, sprievod tlačí na
**zrejmú, no zlú diagnózu**. S pomocou svojho tímu AI doktorov musíš nájsť **skutočnú príčinu** skôr
a lacnejšie ako **súperova AI nemocnica**, v časovom limite.

## Prečo to sedí na Challenge #2 (hodnotenie)
| Kritérium | Váha | V hre |
|---|---|---|
| Presnosť nájdenia skrytej príčiny | 35 % | AI súper rieši každého pacienta sám: `python -m hra.eval` = % správnych + kroky oproti optimu |
| Prekonanie zaujatosti, hypotézy | 25 % | falošné stopy, klamúci pacienti, Skeptik v tíme, štatistika „koľko ľudí naletelo“ |
| Vysvetliteľnosť | 20 % | na konci 3 cesty vedľa seba: tvoja / súperova / optimálna + rozhodujúci krok |
| Technická realizácia | 20 % | hrateľná hra, modely na Perune, rebríček a štatistiky z hackathonu |

---

## Priebeh jednej hry
1. ✅ **Čakáreň:** napíšeš meno a vyberieš pacienta.
2. ✅ **Ambulancia:** pacient sedí oproti tebe a povie, čo ho trápi. Máš jeho **kartu** a počuješ **sprievod**
   (údržbár, vývojár, kolegyňa…), ktorý tlačí na falošnú stopu.
3. Chodíš po **miestnostiach** a zbieraš nálezy do **zápisníka** (vpravo).
4. ✅ **Diagnóza:** napíšeš vlastnými slovami, čo je príčinou. Vyhodnotí ju AI sudca.
5. ✅ **Výsledok:** porovnanie so súperom aj s optimálnym postupom, známka S–D.
6. ✅ **Rebríček a štatistiky** ľudia vs. AI.

## Miestnosti
| | Miestnosť | Čo tam robíš | Stojí |
|---|---|---|---|
| ✅ | 🪑 Ambulancia | pripravené otázky + **voľná otázka vlastnými slovami** (odpovedá AI pacient) | 3 min / otázka |
| ✅ | 🔬 Vyšetrovňa | merania, skeny, testy | € + minúty (podľa vyšetrenia) |
| ✅ | 🗄️ Archív | denníky zmien, logy, staré správy | lacné, 5 min |
| ✅ | 👨‍⚕️ Zasadačka | porada s tímom (3 doktori × 3 úrovne) | minúty + trestné body |
| ✅ | 📋 Diagnóza | stanovenie diagnózy | – |

## Mechaniky
- ✅ **Kroky:** každá nová informácia (otázka, vyšetrenie, archív) = 1 krok. Po každom tvojom kroku spraví krok aj súper.
- ✅ **Peniaze:** vyšetrenia stoja €.
- ✅ **Čas:** každý pacient má limit (teraz 120 min). Keď vyprší, môžeš už len stanoviť diagnózu.
  Pod 20 % času hodiny blikajú.
- ✅ **Klamúci pacienti:** niektoré odpovede sú nepravdivé (`"klame": true`). Pravdu odhalí vyšetrenie.
- ✅ **Falošné stopy:** vyšetrenia označené `falosna_stopa` ťa ťahajú zlým smerom. Na konci uvidíš, koľkokrát si naletel.
- ✅ **Tím AI doktorov:** nepozná odpoveď, radí len z toho, čo si už zistil:
  - 🧑‍⚕️ **Diagnostik:** navrhne možné príčiny
  - 🔎 **Detektív:** hľadá súvislosti (čo sa zmenilo pred začiatkom problému)
  - 😈 **Skeptik:** rozbije tvoju hypotézu (napíšeš ju do políčka)
- ✅ **Úrovne porady** (čím lepšie vysvetlenie, tým drahšie):
  | Úroveň | Čo dostaneš | Čas | Body |
  |---|---|---|---|
  | 💡 Vysvetli mi to | len vysvetlenie faktov „ako pre laika“ | 5 min | −10 |
  | 💡💡 Poraď mi, čo ďalej | vysvetlenie + čo by urobil ďalej | 15 min | −20 |
  | 💡💡💡 Tvoj názor na postup | jeho osobný názor na príčinu aj celý postup | 30 min | −35 |
- ✅ **Súper (Nemocnica sv. Moriartyho):** AI, ktoré rieši toho istého pacienta samo a nepozná pravdu.
  Vidíš, čo práve robí („Súper robí termovíziu“) a na koľko % je hotový, ale nie jeho diagnózu.

## Bodovanie (max 1000)
| Časť | Body |
|---|---|
| Správna diagnóza | 500 (nesprávna = 0 a efektivita sa nepočíta) |
| Kroky oproti **optimálnemu postupu** | až 300 (rovnako ako optimum = 300, dvakrát viac = 150) |
| Cena oproti optimu | až 200 |
| Porady s tímom | −10 / −20 / −35 podľa úrovne |
| **Známka** | S ≥ 900 · A ≥ 750 · B ≥ 600 · C ≥ 400 · D |

**Optimálny postup** vymyslí AI, ktoré pozná pravdu: najmenej krokov a najlacnejšie, čo stačí na odlíšenie
skutočnej príčiny od falošnej stopy. Potom sa **overí**: súper, ktorý dostane len tieto informácie, musí trafiť.
(`python -m hra.autopilot`)

## Výsledková obrazovka
✅ Správne / vedľa · ✅ „🏆 Porazil si nemocnicu sv. Moriartyho!“ · ✅ skutočná príčina · ✅ falošná stopa
(a či si na ňu naletel) · ✅ rozhodujúci krok · ✅ 3 stĺpce: **Ty / Súper / Optimum** (známka, body, kroky,
€, minúty, celá cesta).

---

## Pacienti (data/pacienti/)
| ✅ | Pacient | Typ | Zrejmá, no zlá diagnóza | Skutočná príčina |
|---|---|---|---|---|
| ✅ | Rozvádzač RP2 | ⚡ elektro | preťaženie ohrievačmi → väčší istič | 3. harmonické z LED a PC prehrievajú nulový vodič |
| ✅ | Server DB-01 | 🖥️ IT | nová verzia aplikácie | zlyhávajúci disk v RAID, záloha trvá do rána |
| ✅ | Jana, 34 r. | 🤒 človek | stres / chudokrvnosť | otrava CO zo starého kotla |
| 🔲 | Bankový účet VIP klienta | 💳 financie | lepšie úroky u konkurencie | falošná nočná notifikácia o zamietnutej platbe (z oficiálneho zadania) |
| 🔲 | Firemná sieť | 🛡️ kyber | DLP falošný poplach | DNS tunelovanie z meeting room počas návštevy externistu (zo zadania) |
| 🔲 | Pacient s očnými kvapkami | 🤒 človek | vírus / arytmia | atropínové kvapky → anticholinergná toxicita (zo zadania) |
| 🔲 | Dátové centrum | 🖥️ IT | backup cron | vibrácie kompresorov klimatizácie o 8:10 (zo zadania) |
| 🔲 | 2–3 ďalšie elektro z praxe | ⚡ | … | uvoľnený spoj, RCD pri daždi, selektivita… |

## Nápady do budúcna (podľa času)
- 🔲 **Grafika:** SVG postavy namiesto emoji (pacient sa tvári podľa stavu), pozadia miestností, animácia príchodu pacienta.
- 🔲 **Pacientovi sa zhoršuje stav** s časom (avatar, nové príznaky v polovici limitu).
- 🔲 **Moriarty generátor:** AI vymýšľa nových pacientov so zákernými falošnými stopami.
- 🔲 **QR kód na stenu:** ostatní účastníci hrajú cez noc → štatistika „X % ľudí naletelo, AI Y %“.
- 🔲 **Režim bez tímu (hardcore)** na porovnanie: hráči s tímom vs. bez tímu.
- 🔲 **2 hráči:** dve nemocnice proti sebe (napr. dvaja porotcovia).
- 🔲 **Zvuky:** dvere, zvonček pri výsledku, tikanie hodín na konci.
- 🔲 **Náhodné udalosti:** „Do nemocnice volá šéf: máš o 15 minút menej!“

## Otvorené otázky pre tím
- Má súper hrať po ťahoch (teraz) alebo v reálnom čase?
- Má sa čas počítať aj reálne (stopky), alebo len herný čas za akcie (teraz)?
- Má voľná otázka, ktorá nič nové nezistí, stáť krok? (teraz stojí len 3 min, krok nie)

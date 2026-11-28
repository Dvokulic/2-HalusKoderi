# Devpost – 2 - HalušKóderi

> Pracovná verzia pre prvý submit (17:00). Čísla v sekcii „Results“ sú zatiaľ z MOCK režimu
> (ručne zadané cesty súpera, nie živé AI). Po napojení na Perun ich nahradiť výstupom `python -m hra.eval`.

Repo: https://github.com/Dvokulic/2-HalusKoderi

---

## 🇬🇧 English

### Name
2 - HalušKóderi – Hospital HalušKóderi (Dr. House: AI consilium)

### Problem
Diagnosing a hidden root cause is hard for people and for AI alike. The obvious explanation is usually
the wrong one: patients lie or don't know, colleagues push the first plausible hypothesis, and one
misleading test result sends the whole investigation the wrong way. And it's not just about people:
servers, electrical switchboards and bank accounts get "sick" too.

### Solution
A diagnostic game where you play the doctor in a hospital that treats *anything* – people, servers,
switchboards. Each patient comes with a chart, an escort who pushes a plausible but wrong diagnosis,
answers that can be lies, and paid tests (money + time), some of which are false leads.

- **AI patient** – answers your own free-text questions in character, knows only its chart, and lies where the case says so.
- **Team of AI doctors** – Diagnostician (possible causes), Detective (what changed before the problem started), Skeptic (attacks your hypothesis). Three consultation levels, from "explain it to me" to "your view on the whole approach". The more help you get, the more time and points it costs. You can also show a doctor one specific finding from your notebook and ask for a comment on it. The team never knows the right answer.
- **AI rival hospital** – an AI that solves the same patient step by step without knowing the truth. You see what it is doing, but not its diagnosis.
- **Optimum** – the shortest correct path for each case. At the end you see three paths side by side (yours, the rival's, the optimal one), the decisive step, and how many false leads you fell for.
- **AI judge** – grades your free-text diagnosis by its mechanism, not by keywords. A false lead doesn't count as a match.
- Leaderboard and live stats: humans vs. AI, with and without the team, how many players fell for the false lead.

### How we built it
- **Backend:** Python, FastAPI (`hra/server.py`), case and scoring logic (`hra/pripady.py`, `hra/skore.py`)
- **AI characters:** `hra/ai.py` (patient, team, judge), `hra/autopilot.py` (rival + optimum). All model calls go through one wrapper, `hra/llm.py`, to an OpenAI-compatible API on **Perun**, and each role can use a different model. Outputs are JSON, and the wrapper retries when the JSON is invalid.
- **Frontend:** HTML/JS, with a 2D top-down hospital in **Phaser 3** in progress (keyboard movement, interactions, map from Tiled).
- **Mock mode:** without an API key the whole game runs on deterministic fallback logic, so it's always playable and testable.
- **Safety:** the hidden truth never gets into the prompts of the patient, team or rival, or into the public view. Tests check this.

### Results
| Metric | Value |
|---|---|
| Patients (domains) | 3 (human, server, switchboard) |
| AI rival correct | 3/3 *(mock, scripted paths)* |
| Average steps AI vs. optimum | 5.0 vs. 3.0 |
| False leads taken by AI | 5 in total (2 + 1 + 2) |

*To be replaced with the live Perun eval.*

### What's next
More patients and domains, the full 2D hospital, and the AI rival and optimum generated live by models on Perun.

---

## 🇸🇰 Slovensky

### Názov
2 - HalušKóderi – Nemocnica HalušKóderi (Dr. House: AI konzílium)

### Problém
Nájsť skrytú príčinu je ťažké pre ľudí aj pre AI. Zrejmé vysvetlenie býva zlé: pacient klame alebo
nevie, okolie tlačí na prvú hypotézu a jeden zavádzajúci výsledok pošle celé vyšetrovanie zlým smerom.
A „ochorieť“ môže aj server, rozvádzač či bankový účet.

### Riešenie
Diagnostická hra: si doktor v nemocnici, kde sa lieči **čokoľvek**. Každý pacient má kartu, sprievod,
ktorý tlačí na zrejmú, no zlú diagnózu, odpovede, ktoré môžu byť klamstvá, a platené vyšetrenia
(peniaze + čas). Niektoré vyšetrenia sú falošné stopy.

- **AI pacient** odpovedá na voľné otázky v štýle svojej postavy, vie len to, čo má v karte, a klame tam, kde to prípad určuje.
- **Tím AI doktorov:** Diagnostik (možné príčiny), Detektív (čo sa zmenilo pred začiatkom problému), Skeptik (útočí na tvoju hypotézu). Porada má 3 úrovne a čím viac pomoci, tým viac to stojí času aj bodov. Doktorovi môžeš ukázať aj konkrétny nález zo zápisníka. Tím správnu odpoveď nepozná.
- **AI súper (konkurenčná nemocnica)** rieši toho istého pacienta krok po kroku bez znalosti pravdy. Vidíš, čo práve robí, ale nie jeho diagnózu.
- **Optimum** je najkratší správny postup. Na konci vidíš 3 cesty vedľa seba (tvoju, súperovu a optimálnu), rozhodujúci krok a koľkokrát si naletel na falošnú stopu.
- **AI sudca** hodnotí diagnózu napísanú vlastnými slovami podľa mechanizmu, nie podľa slov. Falošná stopa sa za zhodu nepočíta.
- Rebríček a štatistiky: ľudia vs. AI, s tímom a bez tímu, koľko ľudí naletelo.

### Technológie
- **Backend:** Python, FastAPI
- **AI postavy:** pacient, tím, sudca, súper a optimum. Všetky volania idú cez jeden obal `hra/llm.py` na OpenAI-kompatibilné API na **Perune** a každá rola môže mať iný model. Výstupy sú JSON s opakovaným pokusom pri chybe.
- **Frontend:** HTML/JS, 2D nemocnica v **Phaser 3** (rozpracované: chodenie klávesnicou, interakcie, mapa z Tiled)
- **Mock režim:** bez kľúča hra beží na deterministickej logike, takže je vždy hrateľná a testovateľná.
- **Bezpečnosť:** pravda sa nikdy nedostane do promptu pacienta, tímu ani súpera, ani do verejného pohľadu. Kontrolujú to testy.

### Výsledky
| Metrika | Hodnota |
|---|---|
| Pacienti (domény) | 3 (človek, server, rozvádzač) |
| AI súper správne | 3/3 *(mock, ručne zadané cesty)* |
| Priemer krokov AI vs. optimum | 5,0 vs. 3,0 |
| Falošné stopy, na ktoré AI naletela | spolu 5 (2 + 1 + 2) |

*Nahradiť živým evalom na Perune.*

### Čo ďalej
Viac pacientov a domén, celá 2D nemocnica a súper aj optimum generované naživo modelmi na Perune.

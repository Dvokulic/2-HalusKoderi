# Dr. House – AI konzílium (TELIT Hackathon 2026, Challenge #2)

## Nápad
Jeden model sa chytí prvého zrejmého vysvetlenia. My postavíme **konzílium agentov**, ktoré
sa zámerne hádajú:

| Agent | Úloha |
|---|---|
| 🧑‍⚕️ Diagnostik | navrhne 3–5 hypotéz vrátane tej zrejmej a vyberie zdroje na čítanie |
| 🔎 Detektív | číta zdroje, vyťahuje fakty s citáciou a hľadá prepojenia medzi nesúvisiacimi dátami |
| 😈 Skeptik | útočí na najpravdepodobnejšiu hypotézu a žiada ďalšie dôkazy |
| ⚖️ Rozhodca | verdikt + reťaz dôkazov krok za krokom + prečo boli ostatné hypotézy zamietnuté |

Agenti **nevidia všetky dáta naraz**. Musia si zdroje vyžiadať. Vďaka tomu je vidieť,
ako sa dopracovali k pravde.

## Ako nás hodnotia → čo ukážeme
| Kritérium | Váha | Náš dôkaz |
|---|---|---|
| Presnosť nájdenia skrytej príčiny | 35 % | `python -m konzilium.eval`: konzílium vs. jeden model na 10+ prípadoch |
| Prekonanie zaujatosti, práca s hypotézami | 25 % | Skeptik, vyvrátené hypotézy, falošné stopy v každom prípade |
| Vysvetliteľnosť, reťaz dôkazov | 20 % | reťaz dôkazov s citáciou zdroja pri každom kroku |
| Technická realizácia | 20 % | Streamlit demo, testy, modely na Perune |

**Originalita:** okrem zdravotníctva aj elektroinštalácie (harmonické prúdy v nulovom vodiči)
a IT ops. Prípady máme z praxe, nie z učebnice.

## Architektúra
```
data/cases/*.json   prípady: príznaky, zdroje dát, "pravda" (agenti ju NIKDY nevidia)
konzilium/llm.py    OpenAI-kompatibilné API (Perun) + mock režim bez kľúča
konzilium/agents.py systémové prompty agentov
konzilium/pipeline.py  orchestrácia: Diagnostik → (Detektív → Skeptik) × 3 → Rozhodca
konzilium/eval.py   meranie presnosti konzília aj baseline
app.py              Streamlit demo (živý priebeh rokovania)
tests/              pytest (bežia v mock režime)
```

## Rozdelenie práce (4 ľudia, všetci v `main`, každý svoje súbory)
| Kto | AI | Súbory | Zodpovednosť |
|---|---|---|---|
| **A** – Dávid | Claude | `agents.py`, `pipeline.py` | `pipeline.py`, `agents.py`: ladenie promptov, kolá, rôzne modely pre agentov |
| **B** | Claude | `data/cases/` | 10+ prípadov v `data/cases` (elektro, IT ops, zdravie, financie), zašumené a zavádzajúce dáta |
| **C** | Codex | `app.py` | `app.py`: graf reťaze dôkazov, porovnanie s baseline, pekné demo |
| **D** | Codex | `llm.py`, `eval.py` | napojenie na Perun, `eval.py`, robustnosť (zlý JSON, chýbajúce dáta), testy, Devpost + pitch |

Pravidlo: **nikto nemení cudzie súbory bez dohody.** Zmena formátu JSON prípadu alebo
výstupov agentov = najprv sa dohodnúť a upraviť tento súbor.

## Časový plán
- [ ] **12:30–13:00** všetci: klon, `.env`, `streamlit run app.py` beží (aj v mock režime)
- [ ] **13:00–15:30** A: konzílium funguje na Perune · B: +4 prípady · C: UI · D: eval na reálnych modeloch
- [ ] **16:30** merge do `main`, prvé čísla z eval
- [ ] **17:00 – prvý submit na Devpost** (formát názvu: `2 - <nazov_timu>`)
- [ ] **večer** 10+ prípadov, ladenie promptov podľa eval, rôzne modely pre agentov
- [ ] **noc** robustnosť (šum, chýbajúce zdroje), graf dôkazov, video
- [ ] **ráno** pitch (3 min): problém → živé demo → čísla eval → elektro prípad
- [ ] **nedeľa 12:00 – finálny submit**

## Formát prípadu (`data/cases/*.json`)
```json
{
  "id": "kratke-id", "nazov": "...", "domena": "elektro|IT ops|zdravie|...",
  "symptomy": "čo vidno na prvý pohľad (vrátane zavádzajúceho názoru)",
  "zdroje": [{"id": "x", "nazov": "...", "popis": "jednoriadkový popis", "obsah": "dáta"}],
  "pravda": {"pricina": "...", "falosna_stopa": "...", "kluc_slova": ["..."]}
}
```
Dobrý prípad má: 1 zrejmú falošnú stopu, 1–2 irelevantné zdroje (šum), skrytú príčinu
viditeľnú až **spojením 2+ zdrojov**, aspoň jeden zavádzajúci názor človeka.

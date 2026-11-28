---
name: eval-a-perun
description: Napojenie na modely na Perune (OpenAI-kompatibilné API), spúšťanie a vyhodnocovanie python -m konzilium.eval, robustnosť pri zlých odpovediach modelov a príprava čísel do pitchu a Devpostu. Použi pri problémoch s API, timeoutoch, neplatnom JSON alebo pri meraní presnosti. Rola D (eval).
---

# Eval a Perun

## Napojenie
1. Údaje z platformy (start.telit-hackathon2026.com, prípadne #ai-help na Slacku): base URL (končí obvykle `/v1`), API kľúč, názvy modelov.
2. `.env` (nikdy necommitovať): `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`.
3. Overenie:
   ```python
   from konzilium.llm import LLM; l = LLM(); print(l.mock, l.chat("test", "Odpovedz OK.", "ping"))
   ```
4. Zoznam modelov: `from openai import OpenAI; [m.id for m in OpenAI(base_url=..., api_key=...).models.list()]`.
   Vyber 2 až 3 rôzne modely a pošli ich názvy človeku s rolou A (`MODEL_DIAGNOSTIK`, `MODEL_SKEPTIK`...).

## Eval
- `python -m konzilium.eval` → konzílium X/N vs. baseline Y/N, detail v `eval_vysledky.json`.
- Modely nie sú deterministické. Na čísla do pitchu spusti eval **3×** a uveď priemer.
- Kópie výsledkov ukladaj do `vysledky/eval-<cas>.json` (tie sa commitujú) a súhrn do `vysledky/README.md`.

## Robustnosť (body za „noisy, incomplete data“)
- Neplatný JSON: `llm.json` skúša raz znova. Ak padá často, pridaj do `parse_json` opravy (napr. jednoduché úvodzovky) a test do `tests/`.
- Timeouty: pridaj `timeout=` a jednu opakovanú požiadavku do `LLM.chat`.
- Test na šum: kópia prípadu s jedným zmazaným kľúčovým zdrojom. Konzílium by malo znížiť istotu, nie si vymýšľať.

## Devpost a pitch (zodpovedá D)
- Názov submission: `2 - <nazov_timu>`.
- Do popisu: problém, ako funguje konzílium, čísla z evalu, screenshot dema, odkaz na GitHub.

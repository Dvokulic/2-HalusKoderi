---
name: eval-a-perun
description: Napojenie hry na modely na Perune (OpenAI-kompatibilné API), backend hra/server.py, spúšťanie python -m hra.eval a hra.autopilot, rebríček a štatistiky, čísla do pitchu a Devpost. Použi pri problémoch s API, timeoutoch, neplatnom JSON, pri úprave backendu alebo pri meraní presnosti. Rola D.
---

# Perun, backend a čísla

## Napojenie
1. Údaje z platformy (start.telit-hackathon2026.com, prípadne #ai-help na Slacku): base URL (zvyčajne končí `/v1`), API kľúč, názvy modelov.
2. `.env` (nikdy necommitovať, repozitár je verejný): `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`.
3. Overenie:
   ```python
   from hra.llm import LLM; l = LLM(); print(l.mock, l.chat("test", "Odpovedz OK.", "ping"))
   ```
4. Zoznam modelov: `from openai import OpenAI; [m.id for m in OpenAI(base_url=..., api_key=...).models.list()]`.
   Pošli Dávidovi (A) 2–3 najlepšie a nastavte `MODEL_SUPER`, `MODEL_TIM`… podľa potreby.
5. V hre over: voľná otázka v ambulancii aj porada v zasadačke musia odpovedať cez model, nie mockom
   (`/api/info` → `"mock": false`).

## Čísla do pitchu
- `python -m hra.autopilot`: AI súper a optimum pre všetkých pacientov (treba po každom novom pacientovi).
- `python -m hra.eval --behy 3`: presnosť AI súpera (priemer z 3 behov), kroky oproti optimu, falošné stopy
  + štatistiky hráčov. Ukladá sa do `vysledky/eval-*.json`.
- Štatistiky hráčov: `vysledky/hraci.jsonl` (zapisuje server). Kľúčové čísla: % ľudí, ktorí naleteli na falošnú stopu,
  ľudia s tímom vs. bez tímu, AI súper.
- Pre ostatných hráčov: `uvicorn hra.server:app --host 0.0.0.0 --port 8000`, adresa je `http://<IP>:8000` (alebo cez Tailscale).

## Robustnosť
- Pri chybe modelu `hra/ai.py` padá späť na mock odpoveď, takže hra nesmie spadnúť. Over to.
- Neplatný JSON: `llm.json` skúša raz znova. Ak padá často, rozšír `parse_json` a pridaj test.

## Devpost (zodpovedá D)
- Názov submission: `2 - HalušKóderi`. Odkaz na GitHub: https://github.com/Dvokulic/2-HalusKoderi
- Popis: problém → hra → tím AI doktorov → súper → čísla z evalu, screenshoty, neskôr video.

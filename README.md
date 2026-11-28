# 🩺 Dr. House – AI konzílium

**Tím HalušKóderi** · TELIT Hackathon 2026 · Challenge #2 · Devpost: `2 - HalušKóderi`

Tím AI agentov (Diagnostik, Detektív, Skeptik, Rozhodca), ktorý sa nenechá zviesť prvým
vysvetlením a nájde skrytú príčinu problému aj s reťazou dôkazov. TELIT Hackathon 2026, Challenge #2.

## Rýchly štart
```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate      macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # Windows: copy .env.example .env  → vyplň údaje k Perun API
streamlit run app.py          # demo v prehliadači
python -m konzilium.eval      # presnosť: konzílium vs. jeden model
python -m pytest              # testy (bežia aj bez API kľúča)
```
Bez `LLM_API_KEY` v `.env` všetko beží v **mock režime** s vymyslenými odpoveďami, takže môžete
vyvíjať UI aj pipeline ešte pred napojením na Perun.

Plán, rozdelenie práce a formát prípadov: [`PLAN.md`](PLAN.md). Pravidlá pre AI: [`AGENTS.md`](AGENTS.md).

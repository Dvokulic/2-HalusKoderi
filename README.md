# 🏥 Nemocnica HalušKóderi

**Tím HalušKóderi** · TELIT Hackathon 2026 · Challenge #2 „Dr. House“ · Devpost: `2 - HalušKóderi`

Point-and-click hra: si doktor v nemocnici, kde sa lieči čokoľvek (ľudia, servery, rozvádzače…).
Pacienti klamú, sprievod tlačí na zrejmú, no zlú diagnózu. S tímom AI doktorov (Diagnostik, Detektív,
Skeptik) hľadáš **skrytú príčinu** v časovom limite, proti **súperovej AI nemocnici**. Na konci sa porovnáš
so súperom aj s **optimálnym postupom**, ktorý vymyslelo AI.

## Spustenie
```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate      macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env        # macOS/Linux: cp → vyplň údaje k Perun API (bez nich beží mock režim)
uvicorn hra.server:app --reload --port 8000
```
Otvor **http://localhost:8000**.

- `python -m hra.autopilot`: AI súper a optimálne postupy pre všetkých pacientov (treba Perun)
- `python -m hra.eval`: presnosť AI na všetkých pacientoch + štatistiky hráčov
- `python -m pytest`: testy

Návrh hry: [`HRA.md`](HRA.md) · architektúra: [`PLAN.md`](PLAN.md) · tím: [`TIM.md`](TIM.md)

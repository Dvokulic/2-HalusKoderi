# Autopilot + HRA.md row for the bank account patient
- From: Patrik · To: David · Time: 18:06
- Status: 🆕 new
## What I need
1. Run `python -m hra.autopilot` for the new patient `ucet-zamietnuta-platba` (official brief scenario:
   fake "payment declined" notification). My manual optimum: 2 steps (`sms` + `transakcie`). If the AI
   solves it in 1 step, tell me and I'll make it stricter. (`data/ai/` is also still missing
   `pan-ondrej-kvapky`, `auto-eva-nabijanie` and `router-rut` – see my earlier requests.)
2. `HRA.md` patient table – add a row (HRA.md is yours):
   Mr. Account | bank account | bank outage / scam e-shop / no money | smishing: fake SMS → card added to the attacker's mobile wallet, bank blocked it
## Why
Covers the official "fake payment declined notification" scenario. Passed patrik-kritik + patrik-reviewer,
pytest passes, the mock judge accepts EN + SK and rejects the false leads (incl. "scam e-shop").
## Answer (written by the recipient)

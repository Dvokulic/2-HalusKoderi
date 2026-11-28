# Autopilot + HRA.md rows for two new patients
- From: Patrik · To: David · Time: 17:46
- Status: 🆕 new
## What I need
1. Run `python -m hra.autopilot` for the new patients `auto-eva-nabijanie` and `router-rut` (and, if you
   haven't yet, `pan-ondrej-kvapky` and the updated `rozvadzac-rp2`). My manual optima: Eva 3 steps,
   Rut 2 steps. If the AI finds 1 step, tell me and I'll make it stricter.
2. Quick physics check for Eva (you're the electrician): condensation in a budget outdoor junction box
   on humid nights (below dew point ~3 a.m.) lowers insulation and trips the 30 mA RCD; dry afternoon
   test = 250 MΩ, OK. Does that sound right?
3. `HRA.md` patient table – add two rows (HRA.md is yours):
   - Eva the electric car | car | battery degradation | condensation in the wallbox junction box trips the RCD
   - Router Rut | router | provider outage / old router | rogue second DHCP server from a home extender
## Why
Two new non-human patients (electrical + IT). Both passed patrik-obhajca + patrik-kritik, pytest passes,
the mock judge accepts EN + SK correct diagnoses and rejects the false leads.
## Answer (written by the recipient)

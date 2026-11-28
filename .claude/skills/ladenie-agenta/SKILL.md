---
name: ladenie-agenta
description: Tuning the game's AI characters - AI patient, team of doctors (Diagnostician/Detective/Skeptic, 3 consultation levels), AI rival and the optimal-approach proposal in hra/ai.py and hra/autopilot.py. Use for every change to prompts, rival logic, or models. Role A (David).
---

# Tuning the AI characters

## Rule #1: measure before and after
1. Before the change: `python -m hra.eval` and note the result (correct X/N, steps vs. optimum, false leads).
2. Make ONE change.
3. `python -m hra.eval` again. Keep the change only if it didn't get worse. Write it down in `vysledky/README.md`.
4. After changing the rival or optimum: `python -m hra.autopilot` recomputes the paths in `data/ai` - commit those.

## Where things are
- `hra/ai.py`
  - `PACIENT_SYSTEM`: the patient speaks in character and lies only where it has `klame: true`.
  - `TIM` + `UROVNE_POKYN`: 3 doctors x 3 levels (explain / advise / opinion). The team **doesn't know the truth**.
  - `SUDCA_SYSTEM`: evaluates the player's diagnosis.
- `hra/autopilot.py`
  - `SUPER_SYSTEM`: the rival solves the case blind, step by step. This is the **accuracy measure (35% of scoring)**.
  - `OPTIMUM_SYSTEM`: knows the truth and proposes the shortest approach, which the rival then verifies.
- Different models per role: `MODEL_PACIENT`, `MODEL_TIM`, `MODEL_SUPER`, `MODEL_SUDCA`, `MODEL_OPTIMUM` in `.env`.

## Ideas for higher rival accuracy
- Instruction "The hypothesis must explain ALL symptoms at once. If it doesn't, keep looking."
- "First find out what changed before the problem started" (timing match).
- "The patient's escort is often wrong - treat their opinion as a hypothesis, not a fact."
- At each step the rival keeps 2-3 hypotheses and picks the action that best tells them apart.

## Never
- Never put `p["pravda"]` into the patient's, team's, or rival's prompt (tests check this).
- Don't tune for one specific patient (no "look for harmonics"), or the eval becomes a lie.
- Team level 1 must not say what to do. Level 2 must not give the whole approach. Otherwise the levels lose their point.

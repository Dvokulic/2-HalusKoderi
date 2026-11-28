---
name: novy-pripad
description: Creating or editing a patient in data/pacienti (chart, questions including lies, exams with cost and time, false lead, optimal approach, rival's path, truth). Use whenever a patient needs to be added to the game, an existing one made harder, or noise added. Role B (Patrik).
---

# A new patient for HalusKoderi Hospital

A patient is both a **game level** and a **test for the AI**. It must be fun, tricky and fair:
the obvious diagnosis is wrong and the real cause is revealed only by combining 2+ pieces of information.

All player-facing text is in **English**. Keys and ids stay Slovak (`pacient`, `otazky`, `vysetrenia`, `prop`…),
because the code reads them.

## Steps
1. **A patient can be anything:** a human, a server, a switchboard, a bank account, a car, a network… (`typ`).
   It speaks in the first person, funny, in its own style ("Doctor, my head is on fire and my breaker keeps tripping").
2. Write `pravda` first:
   - `pricina`: the mechanism, not just a name,
   - `falosna_stopa`: what everyone thinks and why it is wrong,
   - `kluc_slova`: 3 to 6 specific words, **English and Slovak** forms without diacritics (the mock judge looks for
     a substring in the player's diagnosis). Not "disk" but "sdc", "sector". Make them specific enough that the
     false lead or a half-right answer does NOT match (e.g. not "eye drop", but "atropin", "anticholinerg").
     Short words hide inside others.
   - `rozhodujuce`: the id of the one step that settles it.
3. `pacient.uvod` and `pacient.sprievod` must **push towards the false lead**.
4. `otazky`: 4 to 6 questions. At least 1 key question (e.g. "Has anything changed?") and **at least 1 with `"klame": true`**
   (the patient claims something false; an exam reveals the truth; add `pravda_poznamka`).
5. `vysetrenia`: 5 to 8 items. `miestnost` is `vysetrovna` or `archiv`, plus `cena` (€), `cas` (min) and `prop`.
   `prop` must be an object on Martin's map: `laboratorium`, `ct`, `termokamera`, `smart_sken`, `logy`, `analyzator`,
   `archiv` (names in `web/texty/hlasky.json → pristroje`). Several exams can share one machine.
   The archive is cheap (€10, 5 min); expensive exams cost €100–300 and take 20–45 min.
   At least 2 exams with `"falosna_stopa": true` (they support the wrong diagnosis) and at least 1 worthless one (noise).
6. `optimalny_postup`: the fewest and cheapest steps that are enough. Typically 2–4 actions. Total time under `cas_limit` (120).
7. `superova_cesta`: a realistic path of the AI rival that wanders down the false lead first.
   Ends with `{"akcia":"diagnoza","text":...,"spravne":true,"istota":1.0}`. `istota` grows as it gets closer to the truth.
   This is only a manual estimate – when Perun is in `.env`, David's `python -m hra.autopilot` computes a more precise
   path and saves it to `data/ai/<id>.json` (it doesn't touch your file, push any time).
8. Optional fields (already used by the API): `povaha` (how the patient talks), `nevie` (what it doesn't know),
   `sprievod_reakcie` (`{action id: companion's line}`, always defending the false lead).
9. Save as `data/pacienti/<id>.json` (UTF-8). The format is in `TIM.md` (Interfaces). `HRA.md` belongs to David –
   send him the table row through a request in `ziadosti/`.

## Not solvable in 1 step (important)
The player and the AI see the chart, the question buttons, and the names and descriptions of all exams **from the start**.
- Exam names must not reveal the hypothesis (not "Carboxyhaemoglobin", but "Blood gases"; not "Harmonic analyser",
  but "All-day network recording").
- The chart and question buttons must not point straight at the cause.
- The decisive result must not tell the whole truth alone – the cause must come from combining 2+ sources.
- After pushing, ask David for an autopilot run. If the AI optimum is 1 step, make it stricter.

## Verification (required)
- `python -m pytest`: checks the format, ids, that the optimum gives 1000 points and fits in time, and that the truth isn't in the public view.
- Check the mock judge: the correct diagnosis (EN and SK) → `spravne: true`, the false lead → `false` (`hra.ai.posud_diagnozu`).
- Play the patient: `uvicorn hra.server:app --port 8000`. Is it fun? Can it be solved fairly?
- With Perun: `python -m hra.eval`. If the rival solves the patient on the very first step, it is too easy.

## Inspiration
- Official scenarios from the brief: atropine eye drops (done: `pan-ondrej-kvapky`), air-conditioning vibrations and disks,
  a fake "payment declined" notification, DNS tunnelling during an external visitor's stay.
- Electrical issues from practice (consult David): a loose connection (heat on one terminal), an RCD tripping when it rains
  (moisture in a junction box), poor breaker selectivity, overvoltage when power-factor correction switches.

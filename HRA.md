# 🏥 HalušKóderi Hospital: game design

> Living document. Update it whenever something changes. **✅ = already in the game**, **🔲 = idea / to do.**
>
> 🎮 **Movement around the hospital (top-down view, walking, interactions) is planned in [`HRA-2D.md`](HRA-2D.md).**

## In one sentence
A point-and-click game: you're a doctor in a hospital that treats **anything** (people, servers,
switchboards, bank accounts...). Every patient lies or doesn't know what's wrong, and their escort
pushes an **obvious but wrong diagnosis**. With help from your team of AI doctors, you must find the
**true cause** faster and cheaper than the **rival AI hospital**, within a time limit.

## Why this fits Challenge #2 (judging)
| Criterion | Weight | In the game |
|---|---|---|
| Accuracy of finding the hidden cause | 35% | the AI rival solves every patient on its own: `python -m hra.eval` = % correct + steps vs. optimum |
| Overcoming bias, hypotheses | 25% | false leads, lying patients, the Skeptic on the team, "% of people who fell for it" stats |
| Explainability | 20% | at the end, 3 paths side by side: yours / the rival's / the optimal one + the decisive step |
| Technical execution | 20% | a playable game, models on Perun, leaderboard and stats from the hackathon |

---

## One playthrough
1. ✅ **Waiting room:** enter your name and pick a patient.
2. ✅ **Clinic:** the patient sits across from you and says what's wrong. You get their **chart** and hear
   their **escort** (a maintenance worker, a developer, a colleague...) pushing a false lead.
3. You walk through **rooms** collecting findings into your **notebook** (on the right).
4. ✅ **Diagnosis:** write the cause in your own words. An AI judge evaluates it.
5. ✅ **Results:** comparison with the rival and with the optimal approach, grade S-D.
6. ✅ **Leaderboard and stats**, humans vs. AI.

## Rooms
| | Room | What you do there | Cost |
|---|---|---|---|
| ✅ | 🪑 Clinic | prepared questions + a **free-text question in your own words** (answered by the AI patient) | 3 min / question |
| ✅ | 🔬 Exam room | measurements, scans, tests | € + minutes (depends on the exam) |
| ✅ | 🗄️ Archive | change logs, logs, old messages | cheap, 5 min |
| ✅ | 👨‍⚕️ Meeting room | team consultation (3 doctors x 3 levels) | minutes + penalty points |
| ✅ | 📋 Diagnosis | make the diagnosis | - |

## Mechanics
- ✅ **Steps:** every new piece of information (a question, an exam, an archive lookup) = 1 step. After every one of your steps, the rival also takes a step.
- ✅ **Money:** exams cost €.
- ✅ **Time:** every patient has a limit (currently 120 min). Once it runs out, you can only make a diagnosis.
  The clock flashes below 20% of the time left.
- ✅ **Lying patients:** some answers are false (`"klame": true`). An exam reveals the truth.
- ✅ **False leads:** exams flagged `falosna_stopa` pull you the wrong way. At the end you see how many times you fell for one.
- ✅ **Team of AI doctors:** they don't know the answer, they only advise based on what you've found so far:
  - 🧑‍⚕️ **Diagnostician:** suggests possible causes
  - 🔎 **Detective:** looks for connections (what changed before the problem started)
  - 😈 **Skeptic:** attacks your hypothesis (you type it into a field)
- ✅ **Consultation levels** (the better the explanation, the more it costs):
  | Level | What you get | Time | Points |
  |---|---|---|---|
  | 💡 Explain it to me | just an explanation of the facts "for a layperson" | 5 min | -10 |
  | 💡💡 Advise me what to do next | explanation + what they'd do next | 15 min | -20 |
  | 💡💡💡 Your opinion on the approach | their personal opinion on the cause and the whole approach | 30 min | -35 |
- ✅ **Rival (St. Moriarty's Hospital):** an AI that solves the same patient on its own and doesn't know the truth.
  You see what it's currently doing ("The rival runs a thermal scan") and how close it is (%), but not its diagnosis.

## Scoring (max 1000)
| Part | Points |
|---|---|
| Correct diagnosis | 500 (wrong = 0, and efficiency doesn't count) |
| Steps vs. the **optimal approach** | up to 300 (same as the optimum = 300, twice as many = 150) |
| Cost vs. the optimum | up to 200 |
| Team consultations | -10 / -20 / -35 by level |
| **Grade** | S >= 900 · A >= 750 · B >= 600 · C >= 400 · D |

The **optimal approach** is worked out by an AI that knows the truth: the fewest and cheapest steps
needed to tell the real cause apart from the false lead. It's then **verified**: a rival that gets
only this information must get it right. (`python -m hra.autopilot`)

## Results screen
✅ Correct / not · ✅ "🏆 You beat St. Moriarty's Hospital!" · ✅ the true cause · ✅ the false lead
(and whether you fell for it) · ✅ the decisive step · ✅ 3 columns: **You / Rival / Optimum** (grade, points, steps,
€, minutes, the full path).

---

## Patients (data/pacienti/)
| ✅ | Patient | Type | Obvious but wrong diagnosis | True cause |
|---|---|---|---|---|
| ✅ | Switchboard RP2 | ⚡ electrical | overload from heaters -> bigger breaker | 3rd-order harmonics from LEDs and PCs overheating the neutral conductor |
| ✅ | Server DB-01 | 🖥️ IT | the new app version | a failing disk in the RAID, the backup runs until morning |
| ✅ | Jana, 34 | 🤒 human | stress / anaemia | CO poisoning from an old boiler |
| ✅ | Mr. Ondrej | 🤒 human | flu / infection or a heart problem | atropine poisoning (anticholinergic syndrome) from using eye drops too often |
| ✅ | Eva the electric car | 🚗 electrical | battery degradation | condensation in the wallbox junction box trips the RCD |
| ✅ | Router Rut | 📡 IT | provider outage / old router | a rogue second DHCP server from a home extender |
| ✅ | Mr. Account | 💳 finance | bank outage / scam e-shop / no money | smishing: a fake SMS led to the card being added to the attacker's mobile wallet, the bank blocked it |
| 🔲 | Corporate network | 🛡️ cyber | DLP false alarm | DNS tunneling from the meeting room during an external visitor's stay (from the brief) |
| 🔲 | Data center | 🖥️ IT | backup cron job | AC compressor vibrations at 8:10 (from the brief) |
| 🔲 | 2-3 more electrical cases from real life | ⚡ | ... | a loose connection, RCD tripping in rain, selectivity... |

## Future ideas (time permitting)
- 🔲 **Art:** SVG characters instead of emoji (the patient's face matches their state), room backgrounds, a patient-arrival animation.
- 🔲 **The patient's condition worsens** over time (avatar, new symptoms at the halfway mark).
- 🔲 **Moriarty generator:** an AI invents new patients with devious false leads.
- 🔲 **A QR code on the wall:** other attendees play overnight -> stats "X% of people fell for it, AI Y%".
- 🔲 **No-team (hardcore) mode** for comparison: players with team vs. without team.
- 🔲 **2 players:** two hospitals competing against each other (e.g. two judges).
- 🔲 **Sounds:** a door, a bell on the results screen, a ticking clock at the end.
- 🔲 **Random events:** "The hospital director calls: you have 15 minutes less!"

## Open questions for the team
- Should the rival play turn-based (current) or in real time?
- Should time be tracked in real time (a stopwatch), or just game-time per action (current)?
- Should a free-text question that reveals nothing new cost a step? (currently it costs 3 min, not a step)

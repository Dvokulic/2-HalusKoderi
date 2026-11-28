# HalušKóderi: tím a úlohy / team and tasks

Repo: https://github.com/Dvokulic/2-HalusKoderi · Devpost: `2 - HalušKóderi` · Technický plán / technical plan: **[`PLAN.md`](PLAN.md)**

---

## 🇸🇰 Po slovensky

### Čo staviame
**Virtuálneho doktora v štýle Akinatora.** Pacient sa s ním rozpráva, algoritmus sa pýta otázku, ktorá najviac zúži možnosti,
a odhaduje, čo mu je. **Bežné aj zriedkavé choroby počíta stále naraz**, cieľ je zachytiť to 1 % zriedkavých.
Najprv skontroluje **varovné príznaky (112)**, potom dá **triáž** (doma / lekár / pohotovosť), **kedy sa ozvať**
(podľa priebehu choroby, max. 7 dní, alebo **hneď, keď sa niečo zmení**) a **súhrn**.
Pacient má **účet s históriou** a vie **zdieľať správu s lekárom**. **Lekár dopĺňa zistenia** a algoritmus sa prepočíta.
**Percentá počíta algoritmus z reálnych dát (DDXPlus), nie AI.** Pri každom čísle je „Prečo?“ a zdroj.
**Aplikácia je po slovensky aj po anglicky** (prepínač SK/EN).

### Kto čo robí
| Kto | AI | Úloha | Priečinky | Skill |
|---|---|---|---|---|
| **Dávid** | Claude | **mozog:** Bayesov model, výber otázky, varovné príznaky, „Prečo?“, Perun (voľný text → príznaky, súhrny), **meranie presnosti**, Devpost, pitch | `engine/`, `eval/` | `engine` |
| **Patrik** | Claude | **dáta a medicína:** DDXPlus (anglicky + slovenský preklad), tabuľky pre model, varovné príznaky, triáž, kedy sa ozvať, rady, zdroje, demo pacienti | `data/`, `scripts/data_*` | `data-ddxplus` |
| **Tomáš** | Codex | **aplikácia:** FastAPI, SQLite, účty a prihlásenie, história, zdieľanie s lekárom, **chat pre pacienta** | `app/`, `web/patient/` | `app-backend` |
| **Martin** | Codex | **lekár a dizajn:** **stránka pre lekára** (diagnózy, zriedkavé choroby, „Prečo?“, pridanie zistení), vzhľad, avatar doktora, **preklady UI (`i18n.js`)** | `web/doctor/`, `web/shared/` | `doctor-ui` |

Spoločné súbory (`PLAN.md`, `TIM.md`, `AGENTS.md`, `CLAUDE.md`, `README.md`, `requirements.txt`) mení Dávid.

### Ako začať (každý, teraz)
1. **Sync Changes** vo VS Code. Stará hra zmizne, to je v poriadku (ostáva v histórii gitu).
2. Otvor `PLAN.md`, sekcia 6, a **vlož svojmu AI prompt pod svojím menom**.
3. **Tomáš a Martin** môžu začať hneď s `engine/mock.py` (vracia pevné otázky a výsledok). Skutočný mozog sa neskôr len vymení.
4. Potrebuješ niečo od iného? Žiadosť do `ziadosti/` (staré žiadosti sú v `ziadosti/archive/`, tie ignoruj).

### Kontrolné body
| Čas | Musí byť hotové |
|---|---|
| **22:15** | všetci stiahli zmeny, kostra API na mock mozgu, prázdne stránky, slovník SK/EN |
| **00:30** | **celý tok funguje:** registrácia → chat so skutočným mozgom → výsledok s triážou. **Ukázať mentorovi.** |
| **02:30** | varovné príznaky, história, „niečo sa zmenilo“, zdieľanie + stránka lekára s pridaním zistení, prvé čísla presnosti |
| **05:00** | „Prečo?“, zriedkavé choroby, kedy sa ozvať, voľný text cez Perun, porovnanie s obyčajným AI, demo pacienti |
| **08:00** | **stop nových funkcií.** Len opravy, Devpost, screenshoty, záložné video, nácvik pitchu |
| **11:00** | finálny Devpost, **odovzdať pred 12:00** |

---

## 🇬🇧 In English

### What we build
An **Akinator-style virtual doctor**. It asks the question that narrows the possibilities the most and estimates what the patient has.
**Common and rare diseases are always computed together**; the goal is to catch the rare 1 %.
Red flags first (112), then **triage** (home / doctor / emergency), **when to check back** (by disease course, max 7 days,
or **immediately if anything changes**) and a **summary**. Patients have an **account with history** and can **share a report with their doctor**,
who **adds findings** and the model recomputes. **Numbers come from the algorithm over real data (DDXPlus), never from the LLM.**
Every number has a "Why?" and a source. **The app is in Slovak and English** (SK/EN switch).

### Who does what
| Who | AI | Task | Folders | Skill |
|---|---|---|---|---|
| **David** | Claude | **brain:** Bayesian model, question selection, red flags, "Why?", Perun (free text → evidences, summaries), **accuracy eval**, Devpost, pitch | `engine/`, `eval/` | `engine` |
| **Patrik** | Claude | **data & medicine:** DDXPlus (English + Slovak translation), model tables, red flags, triage, check-back days, advice, sources, demo patients | `data/`, `scripts/data_*` | `data-ddxplus` |
| **Tomáš** | Codex | **app:** FastAPI, SQLite, accounts and login, history, sharing with a doctor, **patient chat** | `app/`, `web/patient/` | `app-backend` |
| **Martin** | Codex | **doctor & design:** **doctor page** (differential, rare watch, "Why?", add findings), styling, doctor avatar, **UI translations (`i18n.js`)** | `web/doctor/`, `web/shared/` | `doctor-ui` |

### Start now
1. **Sync Changes** in VS Code. The old game disappears (it stays in git history).
2. Open `PLAN.md` section 6 and **paste the prompt under your name** to your AI.
3. Tomáš and Martin start right away on `engine/mock.py`; the real engine gets swapped in later.
4. Need something from someone? Create a request in `ziadosti/` (ignore `ziadosti/archive/`).

Checkpoints: see the table above (22:15 · 00:30 end-to-end + mentor · 02:30 · 05:00 · 08:00 freeze · 11:00 submit).

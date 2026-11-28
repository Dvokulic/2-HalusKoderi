# 🩺 HalušKóderi – virtual doctor (Akinator-style)

**Team HalušKóderi** · TELIT Hackathon 2026 · Challenge #2 "Dr. House" · Devpost: `2 - HalušKóderi`

A virtual doctor that interviews the patient like Akinator, computes **common and rare diseases together** from real data
(DDXPlus), checks red flags first, gives triage and when to check back, keeps the patient's history, and hands the doctor
a report with sources where they can add findings. **The algorithm computes, the LLM only talks.** Slovak + English.

> ⚠️ Educational prototype, not a medical device. A doctor decides. · Edukačný prototyp, nie zdravotnícka pomôcka. Rozhoduje lekár.

- Plan: [`PLAN.md`](PLAN.md) · Team / tím: [`TIM.md`](TIM.md) · Rules for AI agents: [`AGENTS.md`](AGENTS.md)
- Setup: `python -m venv .venv` → activate → `pip install -r requirements.txt` → copy `.env.example` to `.env` and add your Perun key → `python -m pytest`

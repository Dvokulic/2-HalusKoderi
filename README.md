# 🩺 HalušKóderi – virtual doctor (Akinator-style)

**Team HalušKóderi** · TELIT Hackathon 2026 · Challenge #2 "Dr. House" · Devpost: `2 - HalušKóderi`

A virtual doctor that interviews the patient like Akinator, computes **common and rare diseases together** from real data
(DDXPlus), checks red flags first, gives triage and when to check back, keeps the patient's history, and hands the doctor
a report with sources where they can add findings. **The algorithm computes, the LLM only talks.** Slovak + English.

> ⚠️ Educational prototype, not a medical device. A doctor decides. · Edukačný prototyp, nie zdravotnícka pomôcka. Rozhoduje lekár.

- Plan: [`PLAN.md`](PLAN.md) · Team / tím: [`TIM.md`](TIM.md) · Rules for AI agents: [`AGENTS.md`](AGENTS.md)
- Setup: `python -m venv .venv` → activate → `pip install -r requirements.txt` → copy `.env.example` to `.env` and add your Perun key → `python -m pytest`

## Deployment
- Run: `uvicorn app.main:app --host 0.0.0.0 --port 8000` (add `--reload` only for development).
- Behind an HTTPS proxy (ngrok, Render, nginx): `--proxy-headers --forwarded-allow-ips=<trusted proxy IP>`. Never use `*` in production,
  otherwise any client can spoof `X-Forwarded-Proto`.
- `HOSPITAL_SECURE_COOKIES=1` forces `Secure` login cookies, set it for any deployment served over HTTPS.
- `HOSPITAL_DB_PATH` sets the SQLite file (default `app/app.db`), keep it on persistent storage.
- `LLM_API_KEY` (Perun) goes in `.env` only, never in code or git. Without it the app falls back to mock mode (keyword free-text mapping, no LLM summaries).

### Demo limitations
- Synthetic data only. Do not enter real personal or health data.
- Clinician signup is self-service (no verification), which is fine for the synthetic demo only.
- A share code grants access to any signed-in clinician account until it expires (24 h) or the patient revokes it.
- Share codes from older databases have no expiry and are treated as expired: the patient must reissue them.

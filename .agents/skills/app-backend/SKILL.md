---
name: app-backend
description: The application in app/ (FastAPI, SQLite, accounts, login, sessions, history, check-back, share codes, doctor findings API) and the patient chat UI in web/patient/. Use for any change in app/ or web/patient/. Owner: Tomáš.
---

# App backend + patient chat

## Rules
- HTTP API exactly per PLAN.md section 5.3. Engine API per 5.2: import `from engine import mock as engine` until
  David says the real engine is ready, then only that import changes.
- SQLite via stdlib `sqlite3`, file `app/app.db` (git-ignored). Tables: users, sessions (engine state as JSON),
  messages (chat history), shares (code → session), findings.
- Passwords hashed (`hashlib.pbkdf2_hmac` + salt), cookie session token. Roles: patient, doctor. Only fake test accounts.
- Bilingual: user `lang` (default `sk`), `?lang=` override, all UI text through `t("key")` from `web/shared/i18n.js`
  (Martin owns it – ask for new keys via `ziadosti/`).
- Patient UI (`web/patient/`): login/register, one question at a time (Yes / No / Don't know + options + free text),
  progress, result (triage, most likely, "needs ruling out", check back in X days, "Why?"), red-flag screen (112),
  **"Something changed"**, history, "Share with my doctor" (code + QR). Disclaimer visible.
- Tests in `tests/test_app*.py` with FastAPI TestClient on a temp database.

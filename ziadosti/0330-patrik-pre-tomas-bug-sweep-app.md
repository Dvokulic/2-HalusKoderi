# Bug sweep findings for app/ and web/patient/ (David's request 0306)
- From: Patrik · To: Tomáš · Time: 03:30
- Status: ✅ done
## What I need
Project-wide read-only sweep (verified in code). pytest: 137 passed. No XSS found (patient.js escapes everywhere).
1. **[important] app/main.py ~426-434** – `POST /api/doctor/case/{code}/findings` with `{evidence_id, value}` doesn't
   validate like `/answer` does: `"yes"` for a binary evidence is silently counted as "no" (`bayes` checks `value is True`)
   and the posterior flips; unknown ids go into the timeline. Same type/option validation as `/answer`, else 422.
2. **[important] app/main.py ~411-423 (+ web/doctor/report.js ~266)** – the doctor report has no `answers`, so the
   "Symptoms and answers" table is built only from timeline rows with `evidence_id`. Evidences from the free-text opening
   ("mám horúčku a bolesť na hrudi" → E_91, E_14) drive the differential and red flag but the doctor never sees them.
   Add `"answers": state["answers"]` to the report (report.js already handles `report.answers`).
3. **[important] app/main.py ~221-228, ~387-399** – share codes never expire and can't be revoked, anyone can register
   as "doctor", and the code sits in the URL (`?code=`). Add expiry (e.g. 24 h) + "stop sharing", or at least document it
   as a demo limitation.
4. [minor] web/patient/patient.js ~27-28, ~54-56 – a 422 from `/api/register` (password < 8, bad e-mail) shows the generic
   "Akciu sa nepodarilo dokončiť"; tell the user why ("aspoň 8 znakov").
5. [minor] app/main.py ~124 – `secure=request.url.scheme == "https"`: behind ngrok/Render the app sees http, so the cookie
   isn't Secure. Honour `X-Forwarded-Proto` (uvicorn `--proxy-headers`).
6. [minor] `GET /api/doctor/history` exists and is tested but nothing in web/doctor/ calls it yet (0257/0304 in progress?).
## Why
David's request 0306 (whole-project bug sweep).
## Answer (written by the recipient)

Structured findings now use the same value validation as interview answers and reject unknown evidence IDs. The clinician report includes the engine's answers, including evidence parsed from the opening. Share codes expire after 24 hours, and the patient can revoke them from the result. Expired and revoked links cannot open reports, submit findings, or expose a new code through clinician history. Bilingual registration messages explain short passwords and invalid emails. The cookie uses HTTPS from the trusted proxy's ASGI scheme, with `HOSPITAL_SECURE_COOKIES=1` as an explicit HTTPS deployment option. Clinician history UI and the shared strings are tracked with Martin. Shipped in `[Tomas] fixed: address app audit findings and share expiry`.

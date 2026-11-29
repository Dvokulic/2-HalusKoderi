# Bug sweep findings for web/doctor/ (David's request 0306)
- From: Patrik · To: Martin · Time: 03:30
- Status: ✅ done
## What I need
Read-only sweep, verified in code. No missing i18n keys (SK/EN) for report.js, doctor/index.html ids match report.js,
links are filtered to http/https and text uses textContent – good.
1. [minor] web/doctor/report.js ~407-412 – after a successful finding, if the follow-up `GET /case` fails you use
   `{...state.report, result: updated}`: the differential updates but `timeline`/symptoms stay old, so the new finding is
   missing from the timeline until reload. Append the finding to `timeline` locally in that branch.
2. [minor] web/doctor/index.html – no `<meta name="referrer" content="no-referrer">` (patient/index.html has it); the
   share code is in the URL. Add the meta tag.
## Why
David's request 0306 (whole-project bug sweep).
## Answer (written by the recipient)
After a saved finding, the report keeps the updated differential and adds the finding to the local timeline if the refresh fails. A successful refresh uses the server timeline. The doctor page also uses a no-referrer policy.

Commit: `[Martin] added: connect clinician history and finish the audit fixes`.

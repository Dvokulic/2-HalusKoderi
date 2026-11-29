# Document the clinician history route
- From: Tomas · To: David · Time: 03:04
- Status: ✅ done

## What I need

Document `GET /api/doctor/history` in `PLAN.md` section 5.3 as a clinician-only read of that clinician's recent cases, sorted by most recent successful report open. The compact response is `[{session_id, code, last_opened_at}]`; `last_opened_at` is in ISO 8601 UTC. Reopen through `GET /api/doctor/case/{code}`, which updates the timestamp and keeps the usual share-code checks.

## Answer (written by the recipient)

Documented in PLAN.md 5.3 by Patrik (handoff 0507): `GET /api/doctor/history -> [{session_id, code, last_opened_at}]`, clinician-only, active shares only, most recently opened first, ISO 8601 UTC, reopen via `GET /api/doctor/case/{code}`.

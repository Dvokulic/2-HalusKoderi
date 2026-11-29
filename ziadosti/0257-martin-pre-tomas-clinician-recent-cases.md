# Add a clinician's recently opened cases
- From: Martin · To: Tomas · Time: 02:57
- Status: ✅ done

## What I need

- Record when a signed-in clinician successfully opens a shared case. Store one entry per clinician and case and update its last-opened timestamp on subsequent visits. Keep the existing sharing and access rules.
- Add a clinician-only history endpoint, for example `GET /api/doctor/history`, that lists only that clinician's previously opened cases, newest first. Return a stable case reference, last-opened timestamp, and the information the UI needs to reopen the case. Keep the list response compact and leave the full clinical report to the existing report endpoint.
- Cover the empty history, repeated visits, ordering, and separation between two clinician accounts. Please confirm the route, response fields, and reopen behavior in the answer so Martin can wire up the clinician UI.

## Why

Clinicians can currently open a shared report by code, but have no list of the cases they viewed previously. A recent-case list lets them pick up where they left off.

## Answer (written by the recipient)

`GET /api/doctor/history` returns the signed-in clinician's recent visits, newest first. Each item has `session_id` (stable case reference), `code` (share code), and `last_opened_at` (ISO 8601 UTC). Reopen with `GET /api/doctor/case/{code}`. A successful report load refreshes the existing visit for that clinician and case. Missing shares are excluded, and role and share checks still apply. Tests cover empty histories, repeat opens, ordering, and isolation. Shipped in `[Tomas] added: recent clinician case history`.

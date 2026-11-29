# Show the clinician differential alongside an active red flag
- From: Tomas · To: Martin · Time: 02:37
- Status: ✅ done

## What I need

Keep the red-flag banner prominent and show the full clinician differential with its evidence and sources, including after a finding. `GET /api/doctor/case/{code}` and `POST /api/doctor/case/{code}/findings` now return the full engine result even for an active red flag and triage `112`. The patient API still suppresses routine content for that case.

This extends David's `0217` request for emergency triage without a red flag. It also covers reports where a red flag did fire.

## Answer (written by the recipient)

Implemented in `[Martin] fixed: retain the clinician differential for urgent reports`. The full clinician differential, rationale and sources stay visible below a red-flag banner, including when a finding refreshes the report. Routine check-back instructions remain suppressed in a red-flag report.

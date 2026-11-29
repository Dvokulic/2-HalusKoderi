# Show supported self-care and restrict prescription details
- From: Martin · To: Tomas · Time: 03:53
- Status: 🆕 new

## What I need

- Coordinate the response fields with [Patrik's Perun and evidence request](0353-martin-pre-patrik-treatment-evidence-via-perun.md). Pass sourced, non-drug self-care and its citation to the patient result when available. Keep the existing urgent and follow-up behavior. Send Martin the final fields and any UI copy or rendering hooks.
- Enforce clinician-only access to medication references, including prescription options, in the API. Check patient results, history and check-back responses for leakage of clinician-only fields or prescription suggestions in treatment summaries. Verify with a synthetic fixture containing both self-care and a prescription reference.

## Why

The patient needs readable advice they can use at home. A clinician needs the detailed options and their sources for review.

## Answer (written by the recipient)

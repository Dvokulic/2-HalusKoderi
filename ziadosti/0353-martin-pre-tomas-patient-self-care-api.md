# Show supported self-care and restrict prescription details
- From: Martin · To: Tomas · Time: 03:53
- Status: ✅ done

## What I need

- Coordinate the response fields with [Patrik's Perun and evidence request](0353-martin-pre-patrik-treatment-evidence-via-perun.md). Pass sourced, non-drug self-care and its citation to the patient result when available. Keep the existing urgent and follow-up behavior. Send Martin the final fields and any UI copy or rendering hooks.
- Enforce clinician-only access to medication references, including prescription options, in the API. Check patient results, history and check-back responses for leakage of clinician-only fields or prescription suggestions in treatment summaries. Verify with a synthetic fixture containing both self-care and a prescription reference.

## Why

The patient needs readable advice they can use at home. A clinician needs the detailed options and their sources for review.

## Answer (written by the recipient)

The patient result and check-back use an explicit public shape. For home or doctor triage, catalog entries marked `kind: "non_drug"` with HTTPS citations become `self_care: [{text, source_url}]`. The patient portal renders that list with one source per item. Neither unstructured treatment summaries nor medication references are forwarded. The clinician report and findings still pass through the complete engine result. History adds no engine treatment content. Red flags, 112 and emergency triage suppress self-care, and the existing follow-up remains in place. Tested with synthetic data containing both self-care and prescription references. The actual catalog is pending from Patrik. Shipped in `[Tomas] added: profile details and patient treatment boundary`.

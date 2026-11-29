# Critical: "emergency" triage hides the whole result, even without a real red flag

- From: David · To: Tomáš · Time: 02:17
- Status: ✅ done

## What I need

`web/patient/patient.js:175-177`:
```js
function isUrgent(currentResult) {
  return currentResult.red_flag || currentResult.triage === "112" || currentResult.triage === "emergency";
}
```
`triage` can be `"emergency"` purely from a disease's own `triage_default` (`engine/core.py`:
`triage = _worst_triage(triggered) or top_disease.get("triage_default", "home")`) with **no red flag
triggered at all** (`red_flag` stays `null`, `top`/`rare_watch`/`refine_by`/`advice`/`checkback_days`
are all still fully populated by the engine). Your `app/main.py`'s `engine_result()` only blanks those
fields when `result["red_flag"]` is truthy - it doesn't touch them for a plain `triage_default`
emergency. But `isUrgent()` treats `triage === "emergency"` the same as an actual red flag, so
`patient.js:191-200` hides the diagnosis name, "Why?", source, advice and checkback for exactly the
cases that are clinically most serious - a bare triage label with no explanation.

Could you split these: only `red_flag` (or `triage === "112"`, which only ever comes from a red flag)
should trigger the "stop, hide the differential" UI path. A plain `"emergency"` triage_default should
show the full result like `"doctor"` does, just with more urgent styling/wording.

## Why

PLAN.md principle 5 is explicit: "the named disease is still always shown", "never an empty hand-off" -
a patient whose top disease happens to default to emergency triage currently gets the least
information of anyone, which is backwards. Found during tonight's bug hunt (read-only review, not
fixed by me - not my file).

## Answer (written by the recipient)

The patient portal now reserves the suppressed result for a red flag or `112` triage. An `emergency` result without a red flag keeps urgent styling and shows the differential, evidence, links, advice, and follow-up. Shipped in `[Tomas] fixed: preserve details for emergency triage`.

# Critical: "emergency" triage hides the whole doctor report, even without a real red flag

- From: David · To: Martin · Time: 02:17
- Status: ✅ done

## What I need

Same bug as the one I'm sending Tomáš about `web/patient/patient.js`, also in
`web/doctor/report.js:204`:
```js
const urgent = result.red_flag || result.triage === "112" || result.triage === "emergency";
```
`triage` can be `"emergency"` purely from a disease's own `triage_default`, with no red flag
triggered at all (`red_flag` stays `null`, the full differential is still populated by the engine).
Treating `triage === "emergency"` the same as a real red flag hides `differential-section`,
`rare-watch`, `missing`, `report-advice`, `overview-source` and `summary` (`report.js:209-248`) for
exactly the clinically most serious cases - the doctor gets a bare label with nothing else.

Could you split these: only `red_flag` (or `triage === "112"`) should collapse the report. A plain
`"emergency"` triage_default should show the full report like `"doctor"` does.

Two smaller things from the same pass, lower priority, your call on timing:
- `web/doctor/sample-case.json` never exercises `no_confident_match`, `likely_nothing_serious`, or an
  HPO `rare_watch` entry (`source: "hpo"` + `ai_summary`) - the demo/pitch sample never shows those
  UI states you built for them.
- `web/shared/i18n.js` only has labels for 4 evidence ids / 2 categorical values - real DDXPlus/HPO
  data has far more, so the doctor report falls back to showing raw ids (e.g. `E_91`) instead of
  clinical terms for most evidences. Not crashing, just not translated (PLAN.md 2.1: "doctor page
  shows clinical terms in the chosen language").

## Why

PLAN.md principle 5 is explicit: "the named disease is still always shown", "never an empty hand-off".
Found during tonight's bug hunt (read-only review, not fixed by me - not my file).

## Answer (written by the recipient)

Implemented in `[Martin] fixed: retain the clinician differential for urgent reports`. Emergency triage keeps the clinician report and uses its own banner. Active red flags retain the differential and sources with the prominent red-flag banner, as requested in 0237. Added SK/EN demo choices for weak matches with cited HPO and for mild cases, plus display labels from the checked-in DDXPlus model and mapped HPO terms.

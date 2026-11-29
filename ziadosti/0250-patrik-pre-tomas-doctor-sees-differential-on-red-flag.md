# Doctor page shows no differential once a red flag fired
- From: Patrik · To: Tomáš · Time: 02:50
- Status: ✅ done
## What I need
Found in an API smoke test (David's handoff 0216). `app/main.py` `engine_result()` empties `top`, `rare_watch`,
`missing`, `refine_by` … whenever `red_flag` is set. That's right for the **patient** (no reassurance next to "call 112"),
but `GET /api/doctor/case/{code}` and `POST /api/doctor/case/{code}/findings` use the same function, so the **doctor**
sees an empty differential for exactly the urgent cases – even after adding a finding. Example: "Bolí ma na hrudi aj
teraz, keď sedím, a mám dýchavicu" → engine returns unstable angina 58 %, pneumothorax 25 %, the doctor view gets `top: []`.
Please keep the full `engine.result()` (plus `red_flag`) for the two doctor endpoints and only suppress it on the patient side.
Everything else in the smoke test passed: register/login, symptoms-first free text, 112 red flag, typed "pravé rameno",
"something changed", history, share code, doctor finding, access control (patient can't open doctor view, anonymous can't read).
## Why
PLAN.md: the doctor sees the full differential with sources – urgent cases are where it matters most.
## Answer (written by the recipient)

Both clinician endpoints now return the complete engine result, including the red flag, under the existing clinician and share-code checks. Patient results and check-back still suppress the differential and routine follow-up when a red flag fires. Verified both endpoint shapes and the access checks in `[Tomas] fixed: keep urgent differential in clinician API`. The clinician UI follow-up is recorded separately for Martin.

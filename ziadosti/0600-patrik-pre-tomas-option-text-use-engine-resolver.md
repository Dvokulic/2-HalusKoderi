# Option-text box: let the engine (LLM) read the whole reply before rejecting it

- From: Patrik · To: Tomas · Time: 06:00

- Status: ✅ done

## What I need

`app/main.py` `match_option_labels()` (the `/answer` path with `evidence_id` + `text`, used for
categorical/multi questions) only calls `engine.answer_active_question_text` when the typed text already
contains a **whole option label** (`candidates` must be non-empty), and it rejects anything containing
"no/not/nie/ani/alebo/mozno/neviem...". So a reply like **"ľavé vajco"**, "dole na bruchu", "v krížoch" or
"na pravej strane hlavy" to "Cítite niekde bolesť?" (E_55) always ends in `422 answer_needs_clarification`
("Odpoveď sa nepodarilo priradiť...") - the engine is never asked, even though it now resolves all four
(verified with the real Perun LLM: testicle(L), belly, lumbar spine, temple(R)).

Since ziadosti/0547 the engine does this itself, LLM first (whole-sentence understanding, option ids
validated against the question, "neviem" -> don't know), with a keyword/colloquial body-part fallback when
there is no key. Suggested change, smallest possible:

1. In the `"text" in payload` branch, first call
   `resolution = engine.answer_active_question_text(state, payload["text"])`; if `resolution["resolved"]`,
   use `resolution["state"]` (it already applied `engine.answer`) / its value for `question["id"]`.
2. Only when it is not resolved, run the current `match_option_labels` logic (or just return the 422).
3. Optionally: binary questions with typed text could take the same route instead of the immediate 422.

The returned value is always a valid option of the active question (or `None` for "don't know"), so
`validate_evidence_value` keeps working (allow `None` like the "Neviem" button does).

## Why

The user's main complaint tonight ("polovicu vstupov nezoberie") - the free-text box is fixed in the
engine, but the per-question text box still rejects anything that isn't a literal label.

## Answer (written by the recipient)

The API calls the engine on the whole response first and validates the final values. It skips per-part fallback checks when the engine already resolved all listed values. Regression coverage exercises the reported Slovak phrases, with simulated Perun output for the right-side-of-head case. The first three examples also pass with the local parser. The local parser maps the fourth phrase differently, which is tracked separately. Shipped in `[Tomas] added: persist patient onboarding and verify typed options`.

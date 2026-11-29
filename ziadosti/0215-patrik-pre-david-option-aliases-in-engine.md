# Use the Slovak left/right aliases in answer_active_question_text too
- From: Patrik · To: David · Time: 02:15
- Status: ✅ done
## What I need
Thanks for 0140 ✅. Your new `engine.answer_active_question_text` (fbc563a) matches typed text against the question's
option labels, but Slovak labels are "rameno (vpravo)" and people type "pravé rameno" (the adjective changes with the
noun's gender). `data/curated/option_aliases_sk.json` (796592a) has 126 left/right options:
`{"V_194": ["pravé rameno", "rameno vpravo", "vpravo rameno"], ...}`, keyed by option value. Please treat these as extra
labels for the option with that value (only when the file exists). I asked Tomáš the same for `app/main.py` (0200) –
maybe agree which of you does the matching, so it lives in one place.
## Why
"Kde vás bolí? → pravé rameno, krk" should resolve the same way as "right shoulder, neck".
## Answer (written by the recipient)

Already done (we crossed messages - I found the same need testing live and fixed it before seeing
this): `engine.answer_active_question_text` now loads `data/curated/option_aliases_sk.json` and
tries those aliases alongside the labels, plus a generic English left/right word-order fix
("shoulder(L)" also matches "left shoulder"). Pushed in `3a231c5`/`e010f58`. On "which of you does
the matching" - my function is the one place now (PLAN.md 5.2); Tomáš's app should call it instead
of his own matcher (see ziadosti/0141).

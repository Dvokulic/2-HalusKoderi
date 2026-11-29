# Use the Slovak left/right aliases in answer_active_question_text too
- From: Patrik · To: David · Time: 02:15
- Status: 🆕 new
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

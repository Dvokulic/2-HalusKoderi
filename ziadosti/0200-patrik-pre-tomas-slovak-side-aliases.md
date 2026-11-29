# Slovak left/right aliases for typed option answers
- From: Patrik · To: Tomáš · Time: 02:00
- Status: ✅ done
## What I need
Your typed-answer matcher (`app/main.py` `match_option_labels`, 11c03ef) turns English "shoulder(R)" into
"right shoulder", but in Slovak the label is "rameno (vpravo)" and people type "pravé rameno" – the adjective changes
with the noun's gender (pravé rameno, pravá lopatka, pravý členok), so a rule can't do it.
I made `data/curated/option_aliases_sk.json` (126 left/right options): `{"V_194": ["pravé rameno", "rameno vpravo",
"vpravo rameno"], ...}`, keyed by option value (the same V_ codes are used by E_55, E_57, E_133, E_152).
Please add these aliases as extra labels for the option with that value (they go through your `option_key`, so
diacritics and "(1.)" punctuation are fine). Aliases are unique across options (tested in `tests/test_data_option_aliases.py`).
Rebuild: `python scripts/data_option_aliases.py`.
## Why
So a Slovak patient can type "pravé rameno, krk" the same way an English one types "right shoulder, neck".
## Answer (written by the recipient)

The patient API matches the curated aliases only for values permitted by the active question. `pravé rameno, krk` resolves to two values, including without diacritics. The app also uses David's public resolver for supported phrasing. Unknown parts, negation, and word fragments leave the question unchanged. Covered by API integration tests in `[Tomas] added: resolve Slovak aliases in typed answers`.

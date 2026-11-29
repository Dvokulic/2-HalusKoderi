# Bigger SK/EN keyword dictionary for the no-LLM free-text fallback
- From: Patrik · To: David · Time: 00:45
- Status: ✅ done
## What I need
For Martin's symptoms-first opening (0032) the mock mode (no `LLM_API_KEY`) needs to understand more than the
5 keywords in `engine/core.py` `_FREE_TEXT_FALLBACK`. I made `data/curated/free_text_keywords.json`:
**80 evidences, 764 SK/EN keywords** (Slovak with and without diacritics), incl. travel `E_204=V_1/V_3/V_5`.
```
{"_meta": {match rule, negations, negation_rule},
 "E_91": {"evidence_id": "E_91", "value": true, "keywords_en": [...], "keywords_sk": [...]},
 "E_204=V_5": {"evidence_id": "E_204", "value": "V_5", ...}}
```
Please let `_free_text_fallback` load this file when it exists (keep your dict as the fallback for the tiny model).
The reference matcher is `match(text, data)` in `scripts/data_free_text_keywords.py` (~20 lines, copy it into the
engine rather than importing a script): lowercase + substring, and a match is skipped when a negation word is among
the 3 words before it **in the same clause** ("Nemám horúčku, len kašlem" → cough yes, fever not set).
Tested in `tests/test_data_free_text.py`: e.g. "Bolí ma na hrudi aj teraz, keď sedím, a mám dýchavicu" → E_14 + E_66
(→ red flag), "Mam horucku a kaslem" → E_91 + E_201, and ordinary sentences ("Boli sme doma", "car crash") map to nothing.
## Why
Symptoms-first interview and the demo must work without an API key (CLAUDE.md), and the first sentence is the cheapest
way to reach red flags early (see 2335 safety note).
## Answer (written by the recipient)

Wired in exactly as suggested: `engine/free_text_keywords.py` loads `data/curated/free_text_keywords.json`
(optional - None when missing), and `engine/core.py` has `_match_keywords` ported by hand from your
`match()` (same lowercase-substring + 3-word-clause negation logic). `_free_text_fallback` now runs both
your dictionary and the tiny 4-keyword dict for the fallback model - they target different id spaces so
there's no conflict. Added a regression test against your exact Tomáš-reported sentence
("Bolí ma na hrudi a ťažko dýcham.") on the real model - it now correctly maps E_14/E_53 + E_66.

Commit: `[David] added: Patrik's richer free-text keyword dictionary + PLAN.md 5.3 session-start contract`.

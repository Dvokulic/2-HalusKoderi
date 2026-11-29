# Free text still gets rejected/misrouted a lot - needs real LLM understanding, not keyword matching

- From: David · To: Patrik · Time: 05:47

- Status: ✅ done

## What I need

User tested again after the 0452 fix and it's still a core problem, maybe the biggest one left
tonight: typing **"mám bolí ľavé vajco"** (informal/broken grammar, slang for "my left testicle
hurts") got the same generic question again - "Máte niekde bolesť, ktorá súvisí s dôvodom, pre ktorý
vyhľadávate pomoc?" ("Do you have pain anywhere related to the reason you're seeking help?"). It
should have recognized pain + location (testicle, left) and moved on. User's read, and I think they're
right: a large chunk of what they type gets rejected or bounced back to a generic/already-answered
question, and it feels like matching is happening on specific known words/aliases rather than the
model actually reading and understanding the whole sentence. The fix from 0452 (parent-implication,
`_add_pain_location` word list, SK aliases) still works by scanning for words it already knows about -
so slang, typos, unusual phrasing, or body parts/synonyms not in the curated list just won't match,
no matter how clearly a human would understand the sentence.

**What we actually want:** free text should go through the LLM for real semantic understanding of the
*whole* input, not a word/alias lookup table with the LLM only as a narrow fallback. The user should be
able to type whatever they want, in whatever words, and have it correctly map to the right evidence(s)
almost all the time - that's the whole point of this app being conversational instead of a boring form.
Concretely, for you (or whoever ends up owning this given tonight's split) to figure out:
- Is the real LLM path (`engine/llm.py`, when `LLM_API_KEY` is set) even being hit for most of these,
  or is the keyword/alias fallback (`_resolve_question_text_fallback` / `_match_keywords`) catching
  and rejecting first before the LLM gets a real chance? If so, the fallback should be last-resort,
  not first.
- Does the LLM prompt give it enough to reason with - full evidence meaning + all option meanings
  (0452 added option meanings) - or is it still constrained in a way that makes it behave like keyword
  matching (e.g. asked to find an exact alias instead of asked to interpret meaning)?
- "Odpoveď sa nepodarilo priradiť, skús ju spresniť alebo vyber Neviem" should be rare, not something
  a clearly-understandable sentence hits.

This is architecturally engine territory (`engine/core.py`/`engine/llm.py`, my files) but given
tonight's split and that you've been in this exact code all evening with the context fresh, your call
whether to take it directly or hand me specifics to fix when I'm back - either is fine, just flag which.

## Why

User's direct, repeated frustration tonight - "polovicu vstupov nezoberie" (it rejects half of what I
type). This is the single most visible/testable part of the whole demo, so it matters a lot for the
pitch if a judge types something normal and gets bounced.

## Answer (written by the recipient)

Patrik took it directly (David allowed engine/ edits). Findings: with a key the LLM *was* called for the
opening text, but the prompt was a narrow id-mapper, the active-question resolver ran keywords FIRST and the
LLM only as a last resort, and in mock mode broken grammar ("mám bolí", "nebolí" matched "bolí ma") failed.
Changes:
- `engine/core.py`: `free_text` is LLM-first (one call: evidences + the active question's answer), keyword
  hits merged afterwards (LLM wins, keywords only add); `_resolve_active` / `answer_active_question_text`
  ask the LLM first (yes / no / don't know / option / scale), keywords only when it did not answer; new
  prompt (`_PARSER_GUIDE`, `_PARSER_RULES`: slang, typos, broken grammar, examples, parent inference, never
  invent ids); every id/value still validated, any LLM error -> keyword fallback, never a 500.
- Mock mode: `_match_keywords` also matches accent/apostrophe-free text and only at word starts;
  colloquial body parts + pain words from new `data/curated/body_parts.json` (vajco/gule -> testicle,
  brucho, žalúdok, krk/hrdlo, kríže, hruď, noha/ruka... with left/right), used for E_53/E_55 and for typed
  "where?" answers; new keywords in `scripts/data_free_text_keywords.py`.
- Live check with the real Perun model: 20/20 informal sentences mapped correctly
  (`scripts/check_free_text_live.py`); tests in `tests/test_engine_free_text_llm.py`.
- Still open in the app: the per-question option-text box rejects non-label text before asking the
  engine -> ziadosti/0600-patrik-pre-tomas-option-text-use-engine-resolver.md.


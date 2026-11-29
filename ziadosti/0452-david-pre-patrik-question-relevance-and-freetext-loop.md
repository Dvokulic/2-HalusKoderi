# Questions not making sense + free-text loop that never advances

- From: David · To: Patrik · Time: 04:52
- Status: 🆕 new

## What I need

User tested live just now and hit two real problems, please poke around with random inputs yourself
and fix what you find (not just these two repros):

1. **Questions repeat information the patient already gave.** User typed "bolí ma penis" (free text,
   opening description) and the next question was "Máte niekde bolesť, ktorá súvisí s dôvodom, pre
   ktorý vyhľadávate pomoc?" ("Do you have pain anywhere related to the reason you're seeking help?")
   - nonsensical, since pain was literally just stated. Looks like the opening free text isn't being
     used to settle/skip an evidence that's basically already answered by it, so the engine asks for
     it again almost verbatim. Might be a question-selection issue (`next_question` picking something
     already implied) or a free-text-to-evidence mapping gap (the opening text sets a different/more
     specific evidence than the generic "do you have pain" one, so the generic one still looks
     unanswered) - worth checking both.
2. **Free-text loop that never progresses.** On "Vyžaruje (šíri sa) bolesť aj na iné miesto?" user
   typed a free-text answer and got "Odpoveď sa nepodarilo priradiť. Skús ju spresniť alebo vyber
   Neviem." ("Couldn't match that answer...") - then the next question shown was "Cítite niekde
   bolesť?" ("Do you feel pain anywhere?", a different/more generic question than the one just asked).
   Answering "Neviem" (don't know) there led into a loop: it came back around to "Popíšte, aká je
   vaša bolesť" (describe your pain) again, never reaching a result. So: free text failing to resolve
   shouldn't dead-end into a question cycle, and "don't know" should always actually move the
   interview forward (skip the evidence), never send it back to an earlier/related question.
3. **Related, probably the real fix for both:** the user's point is that answering in free text
   should be enough to advance on its own - it shouldn't be forcing a fallback to yes/no almost every
   time. The yes/no quick-reply should be a secondary helper shown only for some questions, not a gate
   that free text constantly fails and falls back to.

This is squarely `engine/core.py` territory (my file) - most likely in `answer_active_question_text` /
`_resolve_question_text_fallback` (free text → option matching) and/or `next_question` (not
recognizing an evidence as settled). Given tonight's situation, go ahead and fix directly if it's
faster for you (same as the red-flag fix you're already doing in the engine) - or just file exactly
what you find back to me and I'll take it when I'm back. Either way works, your call.

## Why

Live user testing, 04:52 - this is the core interaction loop, so a patient getting stuck in it (point
2) is worse than almost any other bug tonight.

## Answer (written by the recipient)

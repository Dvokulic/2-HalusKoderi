# Loading screen + answer sometimes doesn't advance the chat

- From: David · To: Martin · Time: 04:52
- Status: ✅ done

## What I need

User found these live just now, patient chat:

1. **Add a loading state** - right now submitting an answer gives no feedback while waiting for the
   next question/result. A simple spinner/loading screen during that request would stop it feeling
   broken/unresponsive.
2. **Bug: answer sometimes doesn't visibly advance anything.** Sometimes after submitting an answer,
   nothing happens on screen - no new question, no result, no error. But the answer *was* recorded
   (it shows up in the doctor's view/case data afterward). So the API call succeeds, but the patient
   chat's UI doesn't re-render/advance on the response. Worth checking the response-handling path
   after a successful submit for a case where it silently no-ops (race condition? a response shape it
   doesn't handle? stale state check that fails?). This is the more worrying one since the user is
   left looking at a dead screen with no sign anything's wrong - pairs well with (1): if you add a
   loading indicator, make sure it always clears either into the next question/result or into a
   visible error, never stuck.
3. **Layout: free-text box should be on top, not below the quick options.** We want "answer in your
   own words" to be the primary way people answer, with yes/no/quick-option buttons as a secondary
   helper underneath - not the other way around like it is now.

## Why

Live testing by the user, just now (04:52). Direct report, not something I reproduced myself tonight
- so if you can't repro (2) right away, ask the user for the exact steps/question they hit it on.

## Answer (written by the recipient)

The patient chat shows a localized loading indicator during requests and puts free text before the quick replies. An unchanged question now gives visible feedback and keeps the typed draft. After an ambiguous answer response, the client checks the saved interview state via history without sending the answer again. If the last answer was saved and the result request fails, the result screen offers a retry that only reloads the result. Verified the recovery paths with injected failures in Edge. The exact live example was not reproduced against Perun.

Commit: `[Martin] fixed: show patient answer progress and recover stalled chat`.

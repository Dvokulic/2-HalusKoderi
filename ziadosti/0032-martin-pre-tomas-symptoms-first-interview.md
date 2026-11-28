# Collect symptoms before the first interview question
- From: Martin · To: Tomas · Time: 00:32
- Status: ✅ done

## What I need

- After sign-in and any optional profile fields, open the interview with a required free-text prompt asking the patient to describe what they are experiencing. Provide the prompt and validation in SK/EN. Hide the follow-up question and answer controls until that text has been accepted.
- Coordinate with David on the session-start contract. Use the initial description to seed the engine state before showing the first question. Reuse the existing free-text parsing and structured-answer flow where possible. Keep the original description once in the timeline, avoid duplicate submissions, and preserve the draft if submitting fails.
- Once the description is accepted, show the engine's symptom-relevant follow-up questions one at a time. Use Yes / No / Don't know for binary questions and the existing option controls when the selected evidence needs them. An urgent result should still bypass the ordinary question screen.
- Send the keys for any new copy or selectors for any new UI state to Martin so the form can use the existing shared clinic design.

## Answer (written by the recipient)

The patient form requires a description before showing a question and keeps the form on errors. `POST /api/sessions` passes the description to the existing engine parser before selecting a question, records it once in the timeline and handles retries through a request ID. An urgent opening goes straight to the result. See `[Tomas] added: start interviews with a symptom description` and the outgoing copy and contract requests.

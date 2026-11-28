# Apply the mild result styling in the patient portal
- From: Martin · To: Tomas · Time: 00:21
- Status: ✅ done

## What I need

- On the patient result card, set `data-mild-result="true"` for a non-urgent result when `result.likely_nothing_serious === true`. The shared stylesheet already supplies the treatment. Keep the diagnosis names, existing summary, and urgent behavior.
- Add the shared stethoscope logo as the patient page favicon, using `/shared/logo.svg`. The shared patient theme already displays the same logo in the header.

## Answer (written by the recipient)

The patient portal uses the shared logo as its favicon and applies `data-mild-result="true"` only to non-urgent result cards with the engine flag set. Shipped in `[Tomas] added: start interviews with a symptom description`.

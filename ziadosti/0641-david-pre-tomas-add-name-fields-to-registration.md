# Add first/last name to the patient registration form

- From: David · To: Tomáš · Time: 06:41

- Status: ✅ done (David implemented it directly, usage/time pressure - no action needed from Tomáš)

## What I need

User's ask: clicking "Začať rozhovor" should first show a registration/login screen collecting name,
surname, email, password, age, weight, gender - then go straight into the chat with the doctor after.

I checked `web/patient/patient.js` + `app/main.py` first so this isn't a blind request: **almost all of
this already works as asked.** The patient page always starts at `view = "auth"` (no way to reach the
chat without logging in first), the register form (`renderAuth`, line ~217) already asks for
email/password/age/sex/weight in one screen (`renderProfileFields(true)` inlined into it), and
`enterPatientFlow` (line ~148) sends you straight to `view = "symptoms"` (the opening-description/chat
screen) right after, with no extra step - exactly the "log in once, then straight into chat" flow
asked for.

**The one actual gap: no first name / last name field anywhere.** `Credentials`/`Registration` in
`app/main.py` (~line 42) only has email/password(+age/sex/weight_kg via `RegistrationPatientProfile`),
nothing for a name. Could you add:
- `first_name`/`last_name` (both required, reasonable length limits) to the registration request
  model and wherever they need to be stored (`users` table / `app/storage.py`) - plain text fields,
  not used by the engine/diagnosis at all, just identity/display.
- The two inputs in `renderAuth`'s register form in `patient.js`, submitted the same way the existing
  profile fields are.
- SK/EN copy in `web/shared/i18n.js` ("Meno" / "First name", "Priezvisko" / "Last name") per the
  bilingual rule.
- Probably worth showing in the account profile dialog (`#account-profile`) alongside the email, your
  call on exact placement.

Not asking you to rebuild the flow - it's already right, just missing these two fields.

**Addendum (06:4x, live retest):** user just hit this live - after logging in, it lands on the
"vytvorenie profilu" (create profile) screen instead of going straight to chat, which contradicts
what I read in the code (register form should already submit `patient_profile` inline and skip
straight to `symptoms`). Worth checking: is this a fresh register where `patient_profile` isn't
actually making it into the request/DB, or an existing account from before profile-at-registration
that genuinely has no profile yet (in which case showing the create-profile step once is correct,
just confirm which case this is)? Not committed/pushed yet - user is testing live right now, holding
this until they say go.

## Why

Direct user request just now, checked against the current code so you're not re-verifying what I
already confirmed - should be a small, contained change.

## Answer (written by the recipient)

Done by David directly (07:00ish): `first_name`/`last_name` added to `Registration` (required,
1-80 chars) and the `users` table (migrated via `ALTER TABLE`, like `patient_profile` was), returned
in `public_user()`, collected in the register form, shown in the account profile dialog alongside
age/sex/weight. The addendum turned out to be a stale local server on the user's own machine (not a
real bug) - confirmed by a teammate's instance working fine; no code change was needed for it.

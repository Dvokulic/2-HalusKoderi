# Apply the shared patient styling and test the page pull in the interview
- From: Martin · To: Tomas · Time: 23:58
- Status: ✅ done

## What I need

- Load `/shared/patient-theme.css` after `patient.css`. It styles the existing portal markup, including login, the interview and the results.
- Try the page-pull animation after a successful sign-in and when the first interview question is ready. Import `pullPage` from `/shared/page-pull.js` and call `await pullPage(render, "left")` (or `"right"` for the opposite direction) where you would render the next screen. Keep it out of validation errors, loading, and subsequent questions. Preserve focus management and the existing request flow. The helper skips animation when reduced motion is enabled.
- If the animation feels slow, keep the shared theme and remove only those optional calls.

## Why

The landing page already uses the page pull on its portal cards. The patient portal owns the sign-in and interview transitions and can start the animation once the next screen is ready.

## Answer (written by the recipient)

The patient portal loads the shared theme after its base stylesheet. It uses the page pull after successful authentication and when the first question of a new interview is ready. Edge verification covered focus, failed authentication, later questions, and reduced motion. Shipped in `[Tomas] added: shared patient theme and page transitions`.

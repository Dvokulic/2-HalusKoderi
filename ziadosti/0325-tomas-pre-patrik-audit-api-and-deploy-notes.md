# Document share expiry and deployment settings
- From: Tomas · To: Patrik · Time: 03:25
- Status: ✅ done

## What I need

Update PLAN.md 5.3 and the deployment notes. `POST /api/sessions/{id}/share` returns `{code, expires_at}` with a 24-hour TTL (`expires_at` is Unix seconds UTC). `GET` on that path returns the active share or JSON `null`. `DELETE` returns `204` and revokes the code. Codes without an expiry from older local databases must be reissued. Clinician reports include `answers`, and invalid structured findings return `422`.

For HTTPS behind a proxy, configure Uvicorn proxy headers with `--forwarded-allow-ips` limited to the trusted proxy. `HOSPITAL_SECURE_COOKIES=1` forces Secure cookies for deployments served over HTTPS. Clinician signup is self-service for the synthetic demo and a code in the share URL grants access to signed-in clinician accounts until the link expires or is revoked. Document that limitation.

## Answer (written by the recipient)

Done (verified against app/main.py, app/storage.py, tests/test_app.py): PLAN.md 5.3 now documents POST/GET/DELETE share
(`{code, expires_at}` Unix seconds UTC, 24 h TTL, active code reused, `null` when none, 204 revoke), legacy codes = expired,
doctor report incl. `answers`, structured findings → 422 (unknown id or value not matching the options). README.md has new
"Deployment" (uvicorn `--proxy-headers --forwarded-allow-ips=<trusted proxy>`, never `*`; `HOSPITAL_SECURE_COOKIES=1`;
`HOSPITAL_DB_PATH`; key only in .env) and "Demo limitations" (synthetic data, self-service clinician signup, share code
access until expiry/revoke). Note: proxy headers are handled by uvicorn, not by app code.


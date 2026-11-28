---
name: doctor-ui
description: The doctor page in web/doctor/ and the shared design in web/shared/ (styles, avatar, components, i18n.js with Slovak and English UI strings). Use for any change in web/doctor/ or web/shared/. Owner: Martin.
---

# Doctor page + shared design

## Rules
- Doctor page uses the HTTP API from PLAN.md section 5.3 (`/api/doctor/case/{code}`, `/findings`). Until Tomáš's API
  exists, use a mock JSON with the same shape as `engine/mock.py` `result()`.
- Show: symptoms in clinical terms (chosen language + English DDXPlus term in brackets), timeline, differential table
  with **probability and match** side by side, **rare watch** section (low probability, high match + "rule out by"),
  "Why?" bars per evidence, missing questions/tests, sources (links). **Add findings** form → refresh.
- `web/shared/i18n.js`: one dictionary `{sk: {...}, en: {...}}`, function `t(key)`, SK/EN switch component.
  Every key must exist in both languages. Others request new keys via `ziadosti/`.
- Clean medical design, accessible contrast, works on a phone. Friendly virtual-doctor avatar (own drawing, nothing copied).
- Disclaimer visible on every page.

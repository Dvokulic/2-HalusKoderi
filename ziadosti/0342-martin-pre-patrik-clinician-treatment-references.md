# Add clinician treatment references and profile checks
- From: Martin · To: Patrik · Time: 03:42
- Status: ✅ done

## What I need

- Please take the data work and David's engine portion for this feature. Start with a small, clearly labeled set of existing demo conditions. Curate Slovak and English summaries of usual care and, where sourced, named treatment options for clinician review. Record the indication, source link and revision date. Use a clinical guideline for the treatment option and the official product information for product-specific restrictions. [ŠÚKL product information](https://www.sukl.sk/pre-verejnost-pacientov-a-media/uzitocne-informacie/slovnik-farmaceutickych-pojmov/suhrn-charakteristickych-vlastnosti-lieku) and [EMA SmPC guidance](https://www.ema.europa.eu/en/human-regulatory-overview/marketing-authorisation/product-information-requirements/how-prepare-review-summary-product-characteristics) are starting points.
- Store reviewed indication mappings and product records in a separate, refreshable dataset. Check the registry's supported access and reuse terms. A dated local import or a small reviewed snapshot can run offline in the demo. Keep product names, clinical restrictions and dispensing categories in the data and out of UI code, prompts and per-condition engine branches. Look up references by condition and join to the exact registered Slovak product or package by registry ID. Document how to refresh the catalog.
- Read the dispensing category for that exact product or package from the [ŠÚKL medicines register](https://www.sukl.sk/pre-verejnost-pacientov-a-media/sluzby-pre-verejnost/vyhladavanie-liekov-a-zdravotnickych-pomocok). Return prescription required, non-prescription, or unknown, with any verified special dispensing restriction and a registry source. Preserve unknown if there is no exact or current match.
- In the engine, use the session age, weight in kg and reported pregnancy status to flag whether a reference applies or needs clinician review. Use weight only where the source defines a relevant restriction. Keep missing weight and unknown pregnancy distinct from a negative answer. If the source, clinical confirmation or relevant safety details are missing, show what needs checking instead of clearing an option. The differential remains provisional and urgent triage takes precedence.
- Return structured clinician-only references with the condition, sources, dispensing category, and SK/EN reasons for each profile check. Avoid LLM-generated medication recommendations, patient-specific doses, prescriptions, and claims that an option is safe based on the profile alone. Patient-facing advice can retain its existing general guidance and suggest discussing treatment with a clinician.
- Coordinate the profile and response contract with Tomáš. Give Martin a documented response shape and synthetic examples for age/weight restrictions, pregnancy yes/no/unknown, missing data, dispensing status and urgent triage. Add tests for those branches and for a condition with no reviewed entry.

## Why

For a demo case, the doctor should be able to see which treatment references are relevant and which patient details need verification before deciding.

## Answer (written by the recipient)

Scoped with the user (05:00, 3 h before freeze): **minimal, safe version done**, the rest planned after the hackathon.
- Done (3e3faba, 3e90459): clinician-only `treatment_references` for 7 common diseases with 4 non-prescription
  substances (paracetamol, ibuprofen, oxymetazoline, cetirizine) – INN only (no brands: advertising rules for Rx),
  no doses (CLAUDE.md), for_whom / not_for / cautions / side effects with NHS/MedlinePlus sources, dispensing category
  from the ŠÚKL register by exact registry code (snapshot 2026-11-02, refresh script `scripts/data_otc_refs.py`).
  Profile checks never clear an option: pregnancy other than a reported "no" → needs_clinician_check, missing weight →
  unknown; `urgent_first` on red flag / 112 / emergency. Patient side: `self_care` = sourced non-drug advice only.
- Not done (stated in the data as `not_covered`): prescription treatments, guideline-based usual care, SmPC-based
  age/weight/pregnancy restrictions. Reasons: medical-device rules (EU MDR rule 11), Rx advertising law, every claim
  needs manual source verification, David offline. Pitch line: "next step: guideline-verified treatment references
  for clinicians".

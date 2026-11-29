# Find treatment evidence via Perun
- From: Martin · To: Patrik · Time: 03:53
- Status: 🔄 partly done (rest after the hackathon)

## What I need

This follows up on [the treatment catalog and profile checks](0342-martin-pre-patrik-clinician-treatment-references.md). Please handle both the data and engine work, including David's engine portion.

- Use Perun through `engine/llm.py` to help find and summarize evidence during catalog refresh. If the configured Perun endpoint cannot search directly, retrieve results from trusted sources and pass the retrieved evidence to Perun. Search by condition and intervention. Keep patient profiles and free text out of the search and refresh flow.
- Prioritize current clinical guidelines and relevant systematic reviews. Verify each citation against the original source and confirm it supports the intervention, population and claim. Store the exact link, date, evidence type and a brief SK/EN summary of what the source supports, including any stated uncertainty. Keep unverified findings out of the reviewed catalog. [PubMed](https://pubmed.ncbi.nlm.nih.gov/about/) and [Cochrane](https://www.cochrane.org/evidence) are starting points. Keep the reviewed snapshot usable when Perun is unavailable.
- Return supported, low-risk, non-drug self-care in SK/EN for patient results when triage and the available details support it. Give simple comfort measures with a source and label symptom relief as such. If no suitable advice is available, use the existing triage and follow-up guidance. Keep the urgent flow first.
- Keep prescription medication names and treatment references in the authorized clinician report, with the verified dispensing status and citations. Keep the existing clinician review path for other medication references. Send Tomáš and Martin the final patient and clinician response shapes, including an example of each and an urgent example.

## Why

A clinician can check the evidence behind treatment options, and a patient can read supported self-care advice in plain language.

## Answer (written by the recipient)

Partly done, see 0342 answer: patient `self_care` (sourced, non-drug, only home/doctor triage without red flag) and
clinician-only OTC references are live. The Perun-assisted evidence search (PubMed/Cochrane, citation verification)
is postponed: no API key on this machine to test it, and unverified medical citations must not enter the catalog.

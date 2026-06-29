---
id: "KB-OUT-MGMT-BRIEF"
title: "Management Brief Output Guidance"
source_name: "PRD GESI Review Suite"
source_year: ""
last_reviewed: "2026-06-25"
volatile: true
applies_to:
  dimensions: ["sex-and-gender", "age", "disability"]
  outputs: ["management-brief"]
  use_cases: ["equity-gap-review", "baseline-midline-endline"]
scope: "global"
summary: "The Management Brief is a concise output designed for programme managers and senior staff — typically 1–3 pages presenting the key GESI findings, equity gaps, and prioritised recommendations in accessible, actionable language. It is derived from the full review analysis and prioritises decision-relevant information. Requires schema-valid JSON source model before rendering. starter; source validation pending"
when_to_use: "When senior programme management needs a concise summary of GESI findings for programme adaptation decisions; when a programme review has been completed and findings need to be communicated internally without the full report; when a management team meeting needs a decision-support document"
how_to_use: "Generate from the full review JSON source model, selecting the most decision-relevant findings; prioritise equity gaps with the greatest programme adaptation implications; use clear, jargon-free language accessible to programme staff without GESI specialisation; include a clear 3–5 priority recommendation table with responsible parties"
cautions:
  - "starter; source validation pending"
  - "Never generate without a schema-valid JSON source model"
  - "Never generate before QA passes"
  - "Management briefs are internal documents but may become donor-shared — avoid including sensitive findings (GBV details, small cells) without specialist review"
do_not_use_for:
  - "Generating without a schema-valid JSON source model"
  - "Generating before QA passes"
  - "External publication without additional review for sensitive content"
related_fragments: ["KB-OUT-FULL-REVIEW", "KB-LANG-RECS", "KB-LANG-DONOR-TONE"]
status: "starter"
---

# Management Brief Output Guidance

The Management Brief is a concise, actionable output designed for programme managers and senior staff who need to make programme adaptation decisions based on GESI evidence. Unlike the full review report, the management brief does not present all evidence — it synthesises the most important findings and focuses on what management needs to know and do.

A well-structured management brief includes: the GESI situation in a short paragraph (who is the programme reaching and who is being missed); the 3–5 most significant equity gaps with their likely causes; the 3–5 priority recommendations with responsible parties, urgency rating, and monitoring indicators; and a statement of data limitations that affect decision-making confidence. The total length should be 1–3 pages — not a full report in miniature.

Language in the management brief should be clear, direct, and free of technical jargon. Recommendations should be specific and actionable: not "improve gender mainstreaming" but "revise session scheduling to offer afternoon options for women with morning care responsibilities." The brief is always marked "Draft for human review" and should be reviewed by a GESI specialist before being shared with senior management or external partners.

> **CAUTION:** This fragment is a starter. Source validation against the original standard/document is required before treating this summary as authoritative.

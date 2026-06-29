---
id: "KB-OUT-DONOR-ANNEX"
title: "Donor Inclusion Annex Output Guidance"
source_name: "PRD GESI Review Suite"
source_year: ""
last_reviewed: "2026-06-25"
volatile: true
applies_to:
  dimensions: ["sex-and-gender", "age", "disability"]
  outputs: ["donor-annex"]
  use_cases: ["donor-reporting"]
scope: "global"
summary: "The Donor Inclusion Annex is a structured output designed for submission with donor progress or final reports. It presents key GESI findings — reach disaggregation, participation equity, outcome evidence, and recommendations — in a concise format aligned with common donor reporting requirements. Requires schema-valid JSON source model before rendering. starter; source validation pending"
when_to_use: "When preparing donor reporting that requires a GESI or inclusion section or annex; when a donor requires sex-disaggregated data and a gender narrative summary; when the full review report is too lengthy for direct submission and a focused annex is needed"
how_to_use: "Generate the donor annex from the full review JSON source model, selecting only the sections relevant to the donor's reporting requirements; confirm annex format requirements with the specific donor framework; ensure the annex includes all required disaggregation tables and a brief gender narrative; do not generate without a schema-valid JSON source model"
cautions:
  - "starter; source validation pending"
  - "Donor annexes must align with the specific donor's reporting requirements — a generic annex may not meet specific format expectations"
  - "Never generate donor annex outputs without a schema-valid JSON source model"
  - "Never generate before QA passes"
  - "Sensitive findings (GBV, small cells) must be reviewed before inclusion"
do_not_use_for:
  - "Generating outputs without a schema-valid JSON source model"
  - "Generating before QA passes"
  - "Substituting a generic annex for a donor-specific required format without checking compatibility"
related_fragments: ["KB-OUT-FULL-REVIEW", "KB-DON-GENERIC", "KB-DON-EU-INTPA", "KB-DON-USAID"]
status: "starter"
---

# Donor Inclusion Annex Output Guidance

The Donor Inclusion Annex is a structured, concise output designed to accompany donor progress reports or final reports. It presents key GESI findings in a format appropriate for donor consumption — typically 2–5 pages including a narrative summary, key disaggregated tables, and prioritised recommendations. The annex is derived from the full GESI review analysis and must be consistent with the full review report where both exist.

The annex structure typically includes: a one-paragraph programme GESI context statement; key reach and participation data disaggregated by sex, age, and disability at minimum; a brief narrative gender analysis identifying equity gaps and their causes; key outcome evidence with appropriate caveats; and 3–5 prioritised recommendations linked to findings. Donor-specific format requirements (table structure, indicator naming, narrative length) take precedence where specified.

Generating the donor annex from a schema-valid JSON source model ensures that the tables and findings in the annex are consistent with the analysis. Manual copying from analysis to report is error-prone and creates version control risks. The annex is always marked "Draft for human review" — the reporting officer must review and approve before submission.

> **CAUTION:** This fragment is a starter. Source validation against the original standard/document is required before treating this summary as authoritative.

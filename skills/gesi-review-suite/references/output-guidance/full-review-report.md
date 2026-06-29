---
id: "KB-OUT-FULL-REVIEW"
title: "Full GESI Review Report Output Guidance"
source_name: "PRD GESI Review Suite"
source_year: ""
last_reviewed: "2026-06-25"
volatile: true
applies_to:
  dimensions: ["sex-and-gender", "age", "disability", "location"]
  outputs: ["full-review-report"]
  use_cases: ["baseline-midline-endline", "equity-gap-review", "donor-reporting"]
scope: "global"
summary: "The Full GESI Review Report is the comprehensive output format for a complete GESI review, covering all dimensions, indicators, and evidence types. It is the basis for all other output formats. It requires a schema-valid JSON source model before rendering. starter; source validation pending"
when_to_use: "When conducting a full, multi-dimensional GESI review for a programme; when all input data has been processed and analysed; when a donor or programme requires a comprehensive GESI evidence document"
how_to_use: "Do not generate a full review report without a completed schema-valid JSON source model (full_review_report.schema.json); ensure QA passes before rendering to DOCX or PDF; include all required sections: executive summary, methodology, findings by dimension, intersectional analysis, recommendations, limitations, and human review checklist"
cautions:
  - "starter; source validation pending"
  - "Never generate outputs without a schema-valid JSON source model"
  - "Never generate outputs before QA passes"
  - "All generated outputs must be marked 'Draft for human review' — this marking cannot be removed"
  - "Sensitive findings (GBV, small cells) must be reviewed before inclusion and may require internal-only classification"
do_not_use_for:
  - "Generating outputs without a schema-valid JSON source model"
  - "Generating outputs before QA passes"
  - "Publishing outputs without human review sign-off"
related_fragments: ["KB-OUT-DONOR-ANNEX", "KB-OUT-MGMT-BRIEF", "KB-IND-REACH", "KB-LANG-SAFE-CLAIMS"]
status: "starter"
---

# Full GESI Review Report Output Guidance

The Full GESI Review Report is the primary output of a comprehensive GESI review. It synthesises all available evidence across GESI dimensions, indicators, and data types into a coherent, structured document suitable for programmatic use, donor reporting, or evaluation records. All other GESI output formats (donor annex, management brief, proposal pack) are derived from or consistent with the full review report.

The full review report structure includes: executive summary (key findings, one-page accessible summary); methodology and data limitations section; findings by GESI dimension (reach, participation, access, outcomes, leadership, safety, accountability); intersectional analysis (key intersecting vulnerabilities and equity gaps); recommendations (linked to findings, with responsible parties, urgency, and monitoring indicators); data quality and limitations; and a human review checklist.

The report must be generated from a schema-valid JSON source model. This ensures that findings, claims, and evidence references are traceable and that the rendering process does not introduce errors or unsupported content. Every generated output is marked "Draft for human review" as a non-removable label — this label signals to readers that the document requires expert review before it is treated as authoritative.

> **CAUTION:** This fragment is a starter. Source validation against the original standard/document is required before treating this summary as authoritative.

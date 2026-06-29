---
id: "KB-OUT-DATA-COLL"
title: "Data Collection Improvement Note Output Guidance"
source_name: "PRD GESI Review Suite"
source_year: ""
last_reviewed: "2026-06-25"
volatile: true
applies_to:
  dimensions: ["disability", "sex-and-gender", "age"]
  outputs: ["data-collection-improvement-note"]
  use_cases: ["data-collection-improvement"]
scope: "global"
summary: "The Data Collection Improvement Note is a concise output recommending specific improvements to a programme's data collection instruments and processes to enable better GESI disaggregation and analysis in future data cycles. It is the appropriate output when the primary GESI limitation is missing disaggregation data. Requires schema-valid JSON source model. starter; source validation pending"
when_to_use: "When the primary finding from a GESI review is that key disaggregation data (disability, age bands, location) was not collected; when advising a programme team on how to improve data collection instruments; when preparing recommendations for the next monitoring cycle"
how_to_use: "Summarise the current data quality gaps; provide specific, actionable recommendations for instrument changes (e.g., add WG-SS questions for disability, add location field to beneficiary register); prioritise recommendations by impact and feasibility; reference validated tools and standards where appropriate"
cautions:
  - "starter; source validation pending"
  - "Never generate without a schema-valid JSON source model"
  - "Never generate before QA passes"
  - "Data collection recommendations must be feasible given programme capacity and context — do not recommend complex tools without considering implementation capacity"
do_not_use_for:
  - "Generating without a schema-valid JSON source model"
  - "Generating before QA passes"
  - "Recommending data collection tools that are not validated or appropriate for the programme context"
related_fragments: ["KB-STD-WGSS", "KB-IND-DATAQUAL", "KB-LANG-CAVEATS"]
status: "starter"
---

# Data Collection Improvement Note Output Guidance

The Data Collection Improvement Note is the appropriate output when the primary finding of a GESI review is that key disaggregation data was not collected, making comprehensive equity analysis impossible. Rather than producing a full review report with extensive caveats about missing data, this output focuses on what needs to change in data collection for the next programme cycle and provides a prioritised, actionable set of recommendations.

A well-structured data collection improvement note includes: a brief summary of what data is currently available and what key gaps exist; a prioritised list of specific instrument changes (which questions to add, which tools to use, which fields to make mandatory in the database); resource and capacity implications of the recommended changes; implementation timeline recommendations; and a note on what GESI analysis will be possible once the improved data collection is operational.

The note should reference validated measurement tools where relevant — specifically recommending the Washington Group Short Set for disability measurement, appropriate age band frameworks, and validated income or wealth assessment approaches. Recommendations that are technically correct but operationally infeasible given programme capacity are not useful — the note should assess feasibility and prioritise the highest-impact, most-achievable improvements first.

> **CAUTION:** This fragment is a starter. Source validation against the original standard/document is required before treating this summary as authoritative.

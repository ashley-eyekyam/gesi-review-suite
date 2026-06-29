---
id: "KB-IND-DATAQUAL"
title: "Data Quality Indicators"
source_name: "PRD GESI Review Suite — synthesised from USAID DQA standards, OECD DAC evaluation criteria, MEASURE Evaluation"
source_year: ""
last_reviewed: "2026-06-25"
volatile: true
applies_to:
  dimensions: ["sex-and-gender", "disability", "age"]
  outputs: ["full-review-report", "data-collection-improvement-note", "management-brief"]
  use_cases: ["baseline-midline-endline", "data-collection-improvement", "equity-gap-review"]
scope: "global"
summary: "Data quality indicators assess the validity, reliability, completeness, timeliness, and integrity of programme monitoring data across GESI dimensions. GESI reviews depend on data quality — poor data quality must be acknowledged and findings must be caveat appropriately. Missing disaggregation is the most common GESI data quality issue. starter; source validation pending"
when_to_use: "When assessing the quality of programme monitoring data before conducting GESI analysis; when reviewing completeness of sex, age, disability, and other GESI disaggregation; when preparing data collection improvement recommendations"
how_to_use: "Assess data completeness rates by GESI dimension (what percentage of records have complete sex, age, disability data?); check consistency of disaggregation categories across data sources and time periods; flag where missing data exceeds 10% for key disaggregation dimensions; document all data quality limitations in findings caveats; do not compute exact figures — use pandas scripts for all calculations"
cautions:
  - "starter; source validation pending"
  - "Missing GESI disaggregation is not the same as missing data — it specifically means that the data was not collected or recorded at the required disaggregation level"
  - "Data completeness rates must be calculated from the denominator of all records, not just complete records"
  - "Data quality limitations must be disclosed in all analysis findings — incomplete data used without disclosure misleads the reader"
  - "Self-reported data (sex, disability, income) has different quality characteristics from administrative data — both types require quality assessment"
do_not_use_for:
  - "Computing exact figures — use pandas scripts for all calculations"
  - "Omitting data quality caveats from findings because they make the analysis look weaker"
  - "Treating data quality as a minor note rather than a central finding when data quality is poor"
related_fragments: ["KB-IND-REACH", "KB-DIM-DISABILITY", "KB-LANG-CAVEATS", "KB-LANG-SAFE-CLAIMS"]
status: "starter"
---

# Data Quality Indicators

Data quality is the foundation on which GESI analysis rests. Before drawing any conclusions about who was reached, who participated, or what outcomes were achieved, the reviewer must assess whether the data is valid, reliable, complete, and consistently collected. Poor data quality does not mean the review cannot proceed, but it must shape what conclusions can legitimately be drawn.

The most common GESI data quality issue is missing disaggregation — data that exists in aggregate but was never collected or recorded at the level needed for equity analysis. Missing sex disaggregation on outcome indicators, missing disability data across the dataset, or age categorisation that only distinguishes adults from children rather than tracking meaningful age bands are all data quality gaps that limit what the review can say with confidence.

Data quality assessment should cover: completeness rates for each disaggregation dimension (what percentage of records have complete sex, age, disability data?); consistency of category definitions across data sources and time periods; validity of the measurement instruments used (was the Washington Group Short Set used for disability, or a non-standard proxy?); and timeliness of data recording (is monitoring data collected close to events, or retrospectively?). All data quality limitations must be disclosed in findings caveats.

> **CAUTION:** This fragment is a starter. Source validation against the original standard/document is required before treating this summary as authoritative.

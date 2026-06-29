---
id: "KB-LANG-CAVEATS"
title: "Caveat Bank — Standard Caveat Templates for Data and Context Limitations"
source_name: "PRD GESI Review Suite — synthesised from good-practice GESI reporting examples"
source_year: ""
last_reviewed: "2026-06-25"
volatile: true
applies_to:
  dimensions: ["disability", "sex-and-gender", "age", "poverty-income-vulnerability", "caste-tribe-ethnicity-race", "migration-and-displacement"]
  outputs: ["full-review-report", "donor-annex", "management-brief", "data-collection-improvement-note"]
  use_cases: ["donor-reporting", "equity-gap-review", "baseline-midline-endline"]
scope: "global"
summary: "The Caveat Bank provides reusable caveat phrases for common GESI data limitations — missing disaggregation, small samples, attribution risk, measurement uncertainty, contextual limitations, and suppressed cells. Data caveats are script-generated and never removable (D-10). Context caveats are model-generated and additive only. This fragment distinguishes between the two types and provides templates for each. Phase 5 implementation complete."
when_to_use: "When drafting GESI findings that are limited by data quality, sample size, measurement uncertainty, or attribution risk; when reviewing output text for missing caveats before finalising; when selecting appropriate limitation language for specific data gaps"
how_to_use: "Select relevant caveat phrases from this bank and adapt to the specific programme context; include all applicable caveats in the limitations section and in-line where findings are presented; do not remove data caveats even if they weaken the apparent strength of the findings"
cautions:
  - "Caveats are mandatory where they apply — the GESI suite must not generate outputs without appropriate caveats"
  - "Caveats should be integrated into findings, not buried in appendices — a finding without its caveat is misleading"
  - "Over-caveating (adding unnecessary qualifications to well-supported findings) is also a quality problem — be proportionate"
  - "Data caveats (D-10) are script-generated and NEVER removable. Context caveats are additive only — do not remove existing context caveats that still apply."
do_not_use_for:
  - "Removing or omitting caveats because they appear to weaken findings — caveats reflect evidence integrity"
  - "Using caveats to avoid making findings at all when the evidence is sufficient"
  - "Treating context caveats as optional when the context was explicitly provided by the programme team"
related_fragments: ["KB-LANG-SAFE-CLAIMS", "KB-LANG-UNSAFE-CLAIMS", "KB-IND-DATAQUAL", "KB-LANG-NO-STIGMA"]
status: "Phase 5 implementation complete"
---

# Caveat Bank — Standard Caveat Templates for Data and Context Limitations

Caveats are essential components of honest GESI reporting. They signal the confidence level of findings and protect readers from over-interpreting evidence that is limited by data quality, sample size, measurement approach, or attribution risk. The phrases below are starting points — adapt to the specific programme context and always ensure the caveat accurately reflects the actual limitation.

**Critical distinction:**
- **Data caveats (D-10)** — Script-generated from deterministic data checks. These are **never removable**. They are attached by `finding_builder.py` based on sample size, completeness, self-reporting status, and suppression status.
- **Context caveats** — Model-generated during narrative drafting. These are **additive only** — the model must never remove existing data or context caveats.

---

## Data Caveats (D-10 — Script-Generated, Never Removable)

### Small Sample Size Caveats

**n < 30:**
"This finding is based on [X] individuals; the subgroup is too small for reliable analysis. Figures are indicative only and should not be used for programme decisions without additional data collection."

**n between 30 and 99:**
"The [group] subgroup ([n]=[X]) is moderate in size; findings should be interpreted with caution and validated with larger samples where possible."

**Specific dimension small sample:**
"[Dimension] data was available for [n]=[X] participants only. Equity findings for this dimension are preliminary and require larger sample sizes for confirmation."

### High Missingness Caveats

**Completeness < 80%:**
"[X]% of records had missing [dimension] data. Findings are based on the [remaining percentage]% with complete records and may not be representative of all participants."

**Completeness between 80% and 90%:**
"[X]% of records had missing [dimension] data. Findings should be interpreted with the understanding that up to [X]% of participant data is missing for this dimension."

**Dimension-level missingness:**
"The [dimension] dimension had a completeness score of [X]%, which is below the 80% threshold for reliable disaggregation. Equity analysis for this dimension is limited by the amount of missing data."

### Self-Reported Data Caveats

"Data on [indicator] was self-reported and may be subject to social desirability bias, recall error, or misunderstanding of survey questions. Findings should be treated as indicative rather than precise."

"Self-reported data on [sensitive topic] may under-report due to stigma or privacy concerns. Actual prevalence may be higher than reported."

### Suppressed Cell Caveats

"Intersection cell suppressed — too few individuals in this group to report without risk of re-identification. [Dimension] × [Dimension] intersection data for [group] is not available."

"Cell suppressed to protect participant privacy. The count in this cell fell below the minimum reporting threshold ([threshold] individuals)."

### General Data Quality Caveats

"Data quality assessment indicated [specific issue] in [X]% of records. Findings should be interpreted with this limitation in mind."

"The data available for this analysis was administrative programme data, collected for monitoring purposes, not for independent evaluation. Limitations inherent in routine data collection apply."

---

## Context Caveats (Model-Generated, Additive Only)

### Seasonal and Timing Caveats

"Data was collected during [season/period], which may affect [specific indicator] patterns. Results may differ in other seasons."

"The programme period covered [timeframe]. Findings reflect conditions during this period and may not be generalisable to other phases or years."

"Post-intervention data was collected [X] months after the programme ended. Sustainability of outcomes beyond this period is not assessed."

### Geographic and Contextual Caveats

"Findings reflect the [specific geographic context] context. Applicability to other regions or programme areas may be limited by differing [contextual factors: economic, cultural, environmental]."

"The programme operates in [context type: conflict-affected, post-disaster, urban informal settlement]. Findings should be interpreted within this specific operational context."

### Cultural and Social Context Caveats

"Cultural norms regarding [dimension] in the programme area may influence [specific behaviour/outcome] in ways that the available quantitative data does not capture."

"Community consultation data suggests that [specific cultural factor] may affect [indicator], but the quantitative data alone cannot confirm this relationship."

### Programme Context Caveats

"The analysis is based on data from a single programme [cycle/year]. Findings should not be generalised to other programme phases without additional evidence."

"Multiple concurrent programmes operated in the target area during the review period. Where outcomes are reported, they reflect the combined effect of all interventions, not programme activities alone."

---

## Sample Size Caveats (Threshold-Based)

**Very small (n < 10):**
"Sample size is too small for any statistical analysis. Numbers shown are raw counts only and must not be presented as percentages or rates."

**Small (n between 10 and 29):**
"Sample size is small (n=[X]). Figures shown should be treated as indicative. The margin of error on percentage calculations is large."

**Moderate (n between 30 and 99):**
"Sample size is moderate (n=[X]). Point estimates are shown but confidence intervals are wide. Additional data collection is recommended to confirm these patterns."

---

## Missingness Caveats (Threshold-Based)

**Completeness < 60% (critical):**
"Completeness for [dimension] was [X]% — more data is missing than available. Findings for this dimension cannot be considered representative of the programme population."

**Completeness between 60% and 79% (high):**
"High missingness for [dimension] ([X]% complete). Findings should be treated with caution and validated against other data sources where possible."

**Completeness between 80% and 89% (moderate):**
"Moderate missingness for [dimension] ([X]% complete). Findings are broadly representative but may be affected by systematic differences between participants with and without data."

---

## Self-Reported Data Caveats

"Findings are based on self-reported data, which may differ from objectively measured outcomes. Respondents may over-report socially desirable behaviours or under-report sensitive experiences."

"Recall bias may affect data on [indicator], particularly where respondents were asked to recall events from more than [time period] ago."

---

## Suppressed Cell Caveats

"Data suppressed under small-cell policy (minimum threshold: [n]) to prevent re-identification of individuals in small groups."

"Complementary suppression applied to prevent calculation of suppressed cell values from marginal totals. [X] additional cells suppressed to protect primary suppressed cells."

---

## Context Unavailable Caveats (D-19)

"Programme context was not provided for this finding. The observed pattern may reflect programme barriers, data collection patterns, or external factors — interpretation is limited."

"This finding is presented without programme context. Confidence in the interpretation is capped at 'low' because the reasons behind the pattern could not be assessed against programme implementation factors."

"Context was not available for [X] finding(s) in this analysis. These findings should be reviewed with someone familiar with programme implementation before use in external reports."

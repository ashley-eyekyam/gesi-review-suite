---
id: "KB-IND-PARTIC"
title: "Participation Indicators"
source_name: "PRD GESI Review Suite — synthesised from common development sector M&E frameworks"
source_year: ""
last_reviewed: "2026-06-25"
volatile: true
applies_to:
  dimensions: ["sex-and-gender", "age", "disability"]
  outputs: ["full-review-report", "donor-annex", "management-brief"]
  use_cases: ["donor-reporting", "equity-gap-review", "baseline-midline-endline"]
scope: "global"
summary: "Participation indicators measure active engagement in programme activities — attendance rates, completion rates, meeting attendance, training completion. Disaggregated by GESI dimensions, participation indicators reveal whether enrolled participants engage equitably and whether dropout patterns are gender or age differentiated. starter; source validation pending"
when_to_use: "When reviewing whether disaggregated groups complete programme activities at similar rates; when assessing dropout patterns by GESI dimension; when comparing male and female attendance or completion rates"
how_to_use: "Calculate participation and completion rates separately for each GESI dimension group; compare rates across groups; identify where differential dropout or non-attendance suggests programmatic barriers; do not compute exact figures — use pandas scripts for all calculations"
cautions:
  - "starter; source validation pending"
  - "Low female participation rates may reflect programme design barriers (scheduling, location, child care) rather than lack of interest — always investigate causes before drawing conclusions"
  - "Attendance records may have data quality issues (proxy attendance, recording errors) — validate against other data sources where possible"
  - "Completion rates require a clear definition of programme completion — ensure this is consistent across the dataset"
do_not_use_for:
  - "Computing exact figures — use pandas scripts for all calculations"
  - "Attributing low participation to community or cultural norms without programme design review"
related_fragments: ["KB-IND-REACH", "KB-IND-ACCESS", "KB-DIM-SEX-GENDER"]
status: "starter"
---

# Participation Indicators

Participation indicators go beyond headcount reach to measure the quality and depth of engagement. Being counted as reached may mean receiving one communication or attending one session; participation indicators capture whether people engaged meaningfully with programme activities — attended regularly, completed modules, contributed to discussions, or progressed through stages.

Disaggregated participation indicators reveal important equity patterns. If women are enrolled at 45% but complete programmes at only 25%, there is a gender dropout gap that requires investigation. Common causes include: session scheduling that conflicts with care responsibilities, distance and mobility constraints, male family member objections, content that does not meet women's priorities, or lack of culturally appropriate facilities. The gap itself is a finding; the cause requires qualitative investigation.

Participation data quality problems are common: attendance records may contain proxy attendees (someone signing in on behalf of an absent participant), data entry errors, or inconsistent application of attendance thresholds. Before computing participation rates, the reviewer should check whether the attendance dataset is consistent in its recording methodology across sites and time periods.

> **CAUTION:** This fragment is a starter. Source validation against the original standard/document is required before treating this summary as authoritative.

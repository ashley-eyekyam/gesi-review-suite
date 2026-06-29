---
id: "KB-IND-REACH"
title: "Reach Indicators"
source_name: "PRD GESI Review Suite — synthesised from common development sector M&E frameworks"
source_year: ""
last_reviewed: "2026-06-25"
volatile: true
applies_to:
  dimensions: ["sex-and-gender", "age", "disability", "location"]
  outputs: ["full-review-report", "donor-annex", "management-brief", "proposal-evidence-pack"]
  use_cases: ["donor-reporting", "baseline-midline-endline", "equity-gap-review"]
scope: "global"
summary: "Reach indicators measure the number of people directly or indirectly reached by a programme, typically disaggregated by sex, age, disability, and location at minimum. They are the most commonly reported GESI metric but also the most frequently misinterpreted — reach does not imply equal access, participation, or outcomes. starter; source validation pending"
when_to_use: "When reviewing output-level disaggregated headcount data; when assessing whether reach targets were met across GESI dimensions; when identifying equity gaps in who the programme reached"
how_to_use: "Count unique individuals reached, disaggregated by key GESI dimensions; compare reach rates against target population shares (not absolute numbers alone); identify under-represented groups; distinguish between direct reach (programme participants) and indirect reach (household or community-level); do not compute exact figures — use pandas scripts for all calculations"
cautions:
  - "starter; source validation pending"
  - "Reach is a headcount metric only — it does not indicate quality of service, depth of engagement, or outcomes for those reached"
  - "Indirect reach estimates (e.g., household multipliers) must be clearly labelled as estimates and methodologically justified"
  - "Reaching 50% women does not mean the programme has achieved gender equality — it means women were present, not that their needs were met equitably"
  - "Deduplication of reach counts across activities is important — the same person counted multiple times inflates apparent reach"
do_not_use_for:
  - "Computing exact figures — use pandas scripts for all calculations"
  - "Inferring outcomes or impact from reach data alone"
  - "Claiming gender balance from a 50% female reach rate without assessing participation quality or outcomes"
related_fragments: ["KB-IND-PARTIC", "KB-IND-ACCESS", "KB-IND-OUTCOME", "KB-DIM-SEX-GENDER"]
status: "starter"
---

# Reach Indicators

Reach indicators measure how many people a programme has directly or indirectly served or exposed to programme activities. They are the foundation of GESI reporting: before assessing whether women, girls, persons with disabilities, or other groups benefited equitably, the reviewer must first establish whether they were reached at all.

Standard reach disaggregation at minimum covers sex and age. Many donors now also require disability and location disaggregation. The reviewer should compare reach by GESI dimension against the expected population share — if the target community is 50% women but only 30% of participants are women, that is a reach equity gap requiring explanation and potentially corrective action.

Common data quality issues with reach indicators include double-counting (the same person appearing in multiple activity records without deduplication), unclear definition of what constitutes being "reached" (attendance at one session versus completing a programme), and inconsistent sex categorisation across data sources. Any reach analysis should document the deduplication approach and the minimum engagement threshold used to count someone as reached.

> **CAUTION:** This fragment is a starter. Source validation against the original standard/document is required before treating this summary as authoritative.

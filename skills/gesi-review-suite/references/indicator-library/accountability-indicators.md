---
id: "KB-IND-ACCOUNT"
title: "Accountability Indicators"
source_name: "PRD GESI Review Suite — synthesised from CHS, IASC AAP, Sphere accountability frameworks"
source_year: ""
last_reviewed: "2026-06-25"
volatile: true
applies_to:
  dimensions: ["sex-and-gender", "disability", "age", "migration-displacement"]
  outputs: ["full-review-report", "donor-annex", "management-brief"]
  use_cases: ["equity-gap-review", "humanitarian-donor-reporting", "baseline-midline-endline"]
scope: "global"
summary: "Accountability indicators measure whether affected populations — particularly marginalised groups — can access information about the programme, provide feedback, and have complaints resolved. Disaggregated accountability data reveals whether feedback mechanisms are equitably accessible. starter; source validation pending"
when_to_use: "When reviewing whether programme feedback and complaint mechanisms are accessible to all groups; when assessing whether complaints from women, persons with disabilities, or other marginalised groups are resolved proportionately; when reviewing donor requirements for accountability to affected populations"
how_to_use: "Check whether feedback mechanism data is disaggregated by sex, age, and disability; assess whether complaint volume and resolution rates differ by GESI dimension; review whether the feedback mechanism design considered accessibility barriers (literacy, language, mobility, cultural safety); do not compute exact figures — use pandas scripts for all calculations"
cautions:
  - "starter; source validation pending"
  - "Low complaint volume from a specific group does not mean satisfaction — it may mean that group cannot safely or practically access the complaint mechanism"
  - "GBV complaints require specialist handling and must never be included in routine accountability analysis without expert review"
  - "Disaggregated feedback data requires careful anonymisation before sharing — even aggregated feedback from small groups can identify individuals"
do_not_use_for:
  - "Computing exact figures — use pandas scripts for all calculations"
  - "Interpreting low complaint volume from marginalised groups as evidence of satisfaction"
  - "Including individual complaint data in external reports"
related_fragments: ["KB-IND-SAFETY-DIG", "KB-STD-CHS2024", "KB-STD-SPHERE", "KB-DIM-GBV-PROT"]
status: "starter"
---

# Accountability Indicators

Accountability indicators measure the systems and outcomes of accountability to affected populations — the mechanisms through which beneficiaries and community members can receive information, provide feedback, make complaints, and have those complaints acted upon. For GESI purposes, the key question is not just whether accountability mechanisms exist, but whether all population groups can access them equitably.

Disaggregated accountability data may reveal: that women submit significantly fewer formal complaints than men, suggesting the complaint mechanism is not culturally accessible to women; that persons with disabilities never appear in feedback records, suggesting physical or communication barriers; or that complaints from certain groups are resolved less quickly or less satisfactorily than complaints from others. These patterns are equity findings that should be reported and addressed.

A common misreading of accountability data is to interpret low complaint volume from marginalised groups as evidence of satisfaction. This is almost always incorrect. Low complaints from women, persons with disabilities, or minority groups typically reflect barriers to accessing the mechanism — fear of retaliation, lack of literacy in the complaint form's language, lack of knowledge that the mechanism exists, or previous experience of complaint dismissal.

> **CAUTION:** This fragment is a starter. Source validation against the original standard/document is required before treating this summary as authoritative.

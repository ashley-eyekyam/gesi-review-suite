---
id: "KB-IND-ACCESS"
title: "Access Indicators"
source_name: "PRD GESI Review Suite — synthesised from common development sector M&E frameworks"
source_year: ""
last_reviewed: "2026-06-25"
volatile: true
applies_to:
  dimensions: ["disability", "location", "poverty-income-vulnerability", "sex-and-gender"]
  outputs: ["full-review-report", "donor-annex", "data-collection-improvement-note"]
  use_cases: ["equity-gap-review", "baseline-midline-endline"]
scope: "global"
summary: "Access indicators measure whether target groups can actually reach and use programme services — physical accessibility, information accessibility, affordability, and social or legal enablers of access. Access is distinct from reach (which measures who was served) and from outcomes (which measure what changed). starter; source validation pending"
when_to_use: "When reviewing whether specific groups face barriers to accessing programme services; when assessing physical, informational, or social access dimensions for women, persons with disabilities, or other groups; when advising on data collection improvement for access measurement"
how_to_use: "Check whether access barriers were assessed as part of programme design; review whether accessibility data was collected (physical access audits, language accessibility, cost barrier surveys); assess whether access indicator disaggregation reveals differential patterns by GESI dimension; do not compute exact figures — use pandas scripts for all calculations"
cautions:
  - "starter; source validation pending"
  - "Access is often unmeasured in programme data — absence of access data does not mean all groups had equal access"
  - "Physical accessibility for persons with disabilities requires specialist assessment — wheelchair access, sign language, braille, etc."
  - "Information access requires language and literacy considerations that programme data rarely captures"
do_not_use_for:
  - "Computing exact figures — use pandas scripts for all calculations"
  - "Inferring access from reach data — someone reached may have faced significant barriers to get there"
related_fragments: ["KB-IND-REACH", "KB-IND-PARTIC", "KB-DIM-DISABILITY", "KB-DIM-LOCATION"]
status: "starter"
---

# Access Indicators

Access indicators measure whether members of target groups can actually reach, enter, and use programme services — and whether barriers prevent some groups from doing so even when they nominally qualify. Access has multiple dimensions: physical (is the facility wheelchair-accessible, close enough, safe to travel to?), informational (is programme information available in languages people understand, and in accessible formats?), economic (can people afford transport, opportunity costs, or user fees?), and social (are social norms or legal barriers preventing specific groups from participating?).

Access is often the missing link between reach and outcomes. A programme may have high overall reach numbers while specific groups face systematic access barriers — persons with disabilities who cannot enter programme facilities, women who cannot travel without male accompaniment, older persons who cannot participate because sessions require physical activities they cannot manage. These access barriers typically do not appear in standard monitoring data.

Reviewing access requires both quantitative data (where available) and qualitative evidence from staff, community consultations, or feedback mechanism records. When access data is absent, the reviewer should note this gap and recommend specific access assessment approaches for future programme monitoring — including disability access audits, language accessibility mapping, and analysis of who is NOT applying or enrolling even in areas where the programme operates.

> **CAUTION:** This fragment is a starter. Source validation against the original standard/document is required before treating this summary as authoritative.

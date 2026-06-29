---
id: "KB-LANG-RECS"
title: "Recommendations Language — Active, Responsible, Measurable, Evidence-Linked"
source_name: "PRD GESI Review Suite — synthesised from evaluation good practice and D-28/D-31 requirements"
source_year: ""
last_reviewed: "2026-06-25"
volatile: true
applies_to:
  dimensions: ["sex-and-gender", "age", "disability", "caste-tribe-ethnicity-race", "poverty-income-vulnerability", "migration-and-displacement"]
  outputs: ["full-review-report", "donor-annex", "management-brief", "proposal-evidence-pack"]
  use_cases: ["equity-gap-review", "donor-reporting", "baseline-midline-endline"]
scope: "global"
summary: "GESI recommendations should be active, responsible, measurable, evidence-linked, and risk-aware. Vague recommendations that repeat the problem without specifying action are not useful. This fragment provides guidance on structuring effective GESI recommendations with active voice, responsible roles, measurable actions, evidence linkage (D-31), and data collection improvement patterns (D-21). Phase 5 implementation complete."
when_to_use: "When drafting recommendations sections of GESI outputs; when reviewing recommendations for vagueness, missing ownership, or lack of measurement; when preparing action matrix tables"
how_to_use: "Structure each recommendation with: the specific action (what to do, not just what problem exists); the responsible party (who will do it); a timeline or urgency (immediate, next cycle, medium-term); the evidence basis (which finding this addresses, per D-31); and a monitoring indicator (how will we know it was done and had effect)"
cautions:
  - "Recommendations must be feasible given programme context and capacity — ambitious but unachievable recommendations are not useful"
  - "Recommendations about sensitive findings (GBV, safeguarding) should be reviewed by a specialist before finalising"
  - "Avoid recommendations that are so generic they could apply to any programme — specificity is a quality marker"
  - "Every recommendation must cite the specific finding it addresses (D-31: 'Linked to finding [id]: [one-line summary]')"
do_not_use_for:
  - "Generating vague recommendations that merely restate the problem without specifying action"
  - "Making recommendations that require resources or capacity the programme clearly does not have"
  - "Generating substantive programme recommendations for weak or absent evidence — data collection recommendations should be made instead (D-20)"
related_fragments: ["KB-LANG-SAFE-CLAIMS", "KB-LANG-DONOR-TONE", "KB-IND-ACCOUNT", "KB-LANG-CAVEATS"]
status: "Phase 5 implementation complete"
---

# Recommendations Language — Active, Responsible, Measurable, Evidence-Linked

Effective GESI recommendations are specific, actionable, owned, and linked to the findings they address. A recommendation that says "the programme should improve gender mainstreaming" is not useful — it restates the problem without telling anyone what to do, by when, or how success will be measured. The patterns below illustrate the difference between weak and strong recommendation language.

**Structure for each recommendation:**
1. **Action:** What specifically should happen? (Start with an active verb: revise, add, introduce, establish, train, redesign)
2. **Responsible party:** Who will do this? (Programme manager, M&E officer, implementing partner, donor)
3. **Timeline:** When should this be done? (Before next data collection, within 3 months, in next programme design)
4. **Evidence basis (D-31):** Which finding does this address? Format: "Linked to finding [finding_id]: [one-line summary]"
5. **Monitoring indicator:** How will we know it was done and had effect?

## Active Voice Patterns

**Active verbs to start recommendations:**

| Ineffective (weak/descriptive) | Effective (active/specific) |
|--------------------------------|----------------------------|
| "The programme should consider improving..." | "Revise the outreach strategy to include..." |
| "Efforts should be made to address..." | "Introduce a referral pathway between..." |
| "Attention should be paid to..." | "Establish quarterly data completeness checks for..." |
| "It is recommended that the programme..." | "Train all field staff on disability-inclusive facilitation..." |
| "There is a need to strengthen..." | "Add three disability-disaggregated outcome indicators to the M&E framework..." |
| "Consideration should be given to..." | "Conduct a safeguarding risk assessment for [activity] in [location]..." |

**Examples:**
- ❌ "The programme should do more to reach women with disabilities."
- ✅ "Revise the venue selection criteria for all training activities to require physical accessibility assessment before booking."
- ❌ "Attention should be paid to data quality."
- ✅ "Integrate the Washington Group Short Set (WG-SS) questions into all registration and survey instruments to enable disability-disaggregated analysis."
- ❌ "Efforts should be made to improve gender equity."
- ✅ "Revise programme targeting criteria to ensure equal outreach to female-headed households in [district], where current participation data shows a [X] percentage-point gap."

## Responsible Role Patterns

Each recommendation must name a specific responsible party — not "the programme" or "management" but a specific role:

| Recommendation Type | Responsible Role |
|---------------------|-----------------|
| Programme adaptation | Programme manager |
| Data collection improvement | MEAL/M&E officer |
| Staffing and capacity | HR/training lead |
| Partnership | Partnerships coordinator |
| Safeguarding | Safeguarding focal point |
| Monitoring and evaluation | MEAL/M&E officer |
| Further investigation | Research lead |
| Donor reporting caveats | Programme manager |
| Specialist review | GESI specialist |

**Examples:**
- "Review and adapt programme outreach strategy to address the identified sex equity gap in participation. (Responsible: Programme Manager)"
- "Revise the M&E framework to include age-disaggregated outcome indicators for all programme components. (Responsible: MEAL/M&E officer)"
- "Engage a GBV specialist to assess findings related to suppressed intersection data and advise on safe reporting. (Responsible: GESI specialist / Safeguarding focal point)"

## Measurable Action Patterns

Recommendations should include specific indicators and targets — not just what to do, but how to know it worked:

- ❌ "Improve data collection on disability."
- ✅ "Integrate Washington Group Short Set questions into all registration forms and survey instruments, and achieve ≥80% completeness on each disability domain by the next data collection round."
- ❌ "Increase women's participation."
- ✅ "Revise outreach approach for women in [district] and achieve a parity ratio of ≥0.80 for sex-disaggregated participation by the next programme cycle."
- ❌ "Strengthen M&E."
- ✅ "Add three GESI-specific outcome indicators to the M&E framework, including at least one indicator per GESI dimension with a measurable target and data source specified."

**Monitoring indicator format:**
- "Parity ratio for [dimension] [indicator] at next assessment"
- "Disaggregation completeness score for [dimension] at next data collection round"
- "[X]% of [target] achieving [outcome] by [timeframe]"
- "Number of [specific action] completed: [X] of [Y] target"

## Evidence-Linked Recommendation Patterns (D-31)

Every recommendation must begin its `evidence_basis` field with the standard D-31 format:

**Format:** "Linked to finding [finding_id]: [one-line summary of finding]"

**Examples:**
- "Linked to finding F-003: sex=female participation was 42% compared to sex=male at 77%, gap severity moderate, parity ratio 0.55"
- "Linked to finding F-008: disability data completeness was 45%, below the 80% threshold for reliable disaggregation"
- "Linked to finding F-012: sex×district intersection data was suppressed due to cell count below threshold"

**Specialist review addition:** If the recommendation is `specialist_review` type, append:
"[Triggered by Phase 3 SAFE-08: sensitive intersection with blocked visibility]"

**Further investigation addition:** If the recommendation is `further_investigation` type, append:
"[Data suppressed — further investigation needed to assess this dimension]"

**Credit:**
- One recommendation per finding by default (D-30 1:1 rule)
- Merged recommendations (many:1) carry all `linked_finding_ids` in an array
- Split recommendations (1:many) for severe findings each carry the same `finding_id` with a different rationale

## Data Collection Improvement Patterns (D-21)

When a finding has weak or absent evidence strength (D-20), the recommendation must be a data collection improvement recommendation. This has a distinct structure:

**Fields:**
- `recommendation_type`: `data_collection_improvement`
- `action`: "Improve [dimension]-disaggregated data collection for [indicator] to enable meaningful equity analysis in the next reporting cycle"
- `what_data_is_missing`: "[dimension] disaggregation for [indicator]"
- `current_completeness`: Current completeness score (from intake or analysis)
- `target_completeness`: 80%
- `suggested_collection_method`: Dimension-specific method
- `suggested_question_wording`: Specific question text for survey instruments
- `responsible_role`: "MEAL/M&E officer"
- `urgency`: "short_term"
- `evidence_basis`: Standard D-31 format (see above)
- `monitoring_indicator`: "Disaggregation completeness score at next data collection round"

**Examples by dimension:**

**Sex:**
"Improve sex-disaggregated data collection for programme registration. Suggested method: Include sex field in registration forms with options: Male / Female / Non-binary / Prefer not to say. Responsible: MEAL/M&E officer. Urgency: short_term."

**Age:**
"Improve age-disaggregated data collection for participation tracking. Suggested method: Collect date of birth (DD/MM/YYYY) at registration rather than adult/child binary. Responsible: MEAL/M&E officer. Urgency: short_term."

**Disability:**
"Improve disability-disaggregated data collection for programme outcomes. Suggested method: Integrate the six Washington Group Short Set (WG-SS) questions on functional difficulty into all survey instruments. Suggested wording: 'Do you have difficulty seeing, even if wearing glasses? (No difficulty / Some difficulty / A lot of difficulty / Cannot do at all)' [repeat for hearing, walking, remembering, self-care, communicating]. Responsible: MEAL/M&E officer. Urgency: short_term."

**Caste/Ethnicity:**
"Improve caste- and ethnicity-disaggregated data collection for participation and outcome indicators. Suggested method: Develop culturally appropriate self-identification categories through community consultation. Ensure categories align with national census classifications where appropriate and acceptable. Responsible: MEAL/M&E officer. Urgency: short_term."

**Location:**
"Improve location-disaggregated data collection for coverage analysis. Suggested method: Collect geo-coded household data or at minimum district/village of residence at registration. Responsible: MEAL/M&E officer. Urgency: short_term."

**Migration/Displacement:**
"Improve migration and displacement status data collection. Suggested method: Include a standard question on displacement status: 'Are you currently displaced from your place of origin? (Yes, internally displaced / Yes, refugee/asylum seeker / No / Prefer not to say)'. Responsible: MEAL/M&E officer. Urgency: short_term."

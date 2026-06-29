# Recommendation Patterns

**Status: Phase 5 implementation complete.**

This file defines the recommendation pattern library used by the action planner to generate structured GESI recommendations. Each pattern provides a template recommendation structure for a specific type of GESI finding, including example action text, urgency band, responsible role, monitoring indicator type, and the finding type it applies to. Patterns are not scripts to follow verbatim — they are structured starting points that the model adapts to the specific programme context from intake.

All 9 D-28 categories are covered: `programme_adaptation`, `data_collection_improvement`, `staffing_and_capacity`, `partnership`, `safeguarding`, `monitoring_and_evaluation`, `further_investigation`, `donor_reporting_caveats`, `specialist_review`.

## Programme Adaptation Pattern

**Applies to:** `equity_gap` findings (participation, access, benefit, outcome gaps)

**Template:** "Review and adapt [programme component] to address identified [dimension] equity gaps in [indicator]"

**Sub-categories (action text variants):**
- **Outreach:** "Revise outreach strategy for [group] in [location] to address [X]% participation gap, using [specific approach] channels"
- **Accessibility:** "Adapt venue selection and timing to reduce barriers for [group]: consider [specific barrier solutions]"
- **Timing:** "Adjust programme schedule to accommodate [group] care responsibilities / working hours / seasonal constraints"
- **Location:** "Decentralise service delivery points to reach [group] in underserved [areas/districts]"
- **Targeting:** "Review targeting criteria to ensure [group] is not inadvertently excluded by [current criteria]"

**Urgency:** Derived from severity: severe → immediate, moderate → short_term, marginal → medium_term

**Responsible role:** Programme manager

**Monitoring indicator:** "[Group] [indicator] parity ratio at next assessment"

**Example recommendation:**
"Revise outreach strategy for women in Remote_District to address the 35% participation gap compared to men, using female community mobilisers and timing sessions to accommodate care responsibilities. (Responsible: Programme Manager; Urgency: short_term; Evidence: Linked to finding F-003: sex=female participation was 42% compared to sex=male at 77%, gap severity moderate, parity ratio 0.55)"

## Data Collection Improvement Pattern (D-21)

**Applies to:** `data_quality_gap` findings, weak/absent evidence findings (D-20)

**Template:** "Improve [dimension]-disaggregated data collection for [indicator] to enable meaningful equity analysis in the next reporting cycle"

**Fields (D-21 structure):**
- `what_data_is_missing`: "[dimension] disaggregation for [indicator]"
- `current_completeness`: Current completeness score
- `target_completeness`: 80% default
- `suggested_collection_method`: Dimension-specific method (e.g., Washington Group Short Set for disability, date-of-birth field for age, self-identification question for caste/ethnicity)
- `suggested_question_wording`: Template wording for the data collection instrument
- `responsible_role`: "MEAL/M&E officer"
- `urgency`: "short_term" (before next data collection round)
- `monitoring_indicator`: "Disaggregation completeness score at next data collection round"

**Example recommendation:**
"Improve disability-disaggregated data collection for programme participation. Current completeness: 45%. Target completeness: 80%. Suggested method: Integrate Washington Group Short Set (WG-SS) questions into registration forms. Question wording: 'Do you have any difficulty seeing, even if wearing glasses? (No difficulty / Some difficulty / A lot of difficulty / Cannot do at all)' (Responsible: MEAL/M&E officer; Urgency: short_term; Evidence: Linked to finding F-008: disability data is unavailable for disaggregation)"

## Staffing and Capacity Pattern

**Applies to:** Findings where staff capacity gaps contribute to equity issues

**Template:** "Build staff capacity on [dimension]-sensitive programme delivery and monitoring"

**Action text variants:**
- "Train [X] field staff on [dimension]-inclusive facilitation techniques"
- "Recruit [dimension]-specialist staff for [programme component]"
- "Develop [dimension] awareness modules for partner organisation staff"
- "Establish [dimension] focal points at each programme site"

**Urgency:** Derived from severity (moderate gaps → short_term, marginal gaps → medium_term)

**Responsible role:** HR/training lead

**Monitoring indicator:** "Staff trained on [dimension] inclusion, [X]% target by [timeframe]"

**Example recommendation:**
"Train all field staff on disability-inclusive facilitation techniques, including accessible communication and venue accessibility requirements. (Responsible: HR/training lead; Urgency: medium_term; Evidence: Linked to finding F-005: persons with disabilities were under-represented in programme activities)"

## Partnership Pattern

**Applies to:** Findings where partner coordination or referrals affect equity

**Template:** "Establish or strengthen partnerships with [dimension]-focused organisations to improve reach and quality of services for [group]"

**Action text variants:**
- "Form referral pathways with [type] organisations for [group] support"
- "Strengthen sub-grantee capacity on [dimension]-sensitive M&E"
- "Establish coordination mechanisms with [government/donor] stakeholders for [dimension] data sharing"
- "Partner with [community-based organisations] representing [group] for outreach and feedback"

**Urgency:** medium_term (partnerships take time to establish)

**Responsible role:** Partnerships coordinator

**Monitoring indicator:** "Number of active [dimension]-focused partnerships with documented referral pathways"

**Example recommendation:**
"Establish formal referral pathways with organisations of persons with disabilities (OPDs) in [district] to improve programme reach and accessibility feedback. (Responsible: Partnerships coordinator; Urgency: medium_term; Evidence: Linked to finding F-005: persons with disabilities were under-represented in programme registration data)"

## Safeguarding Pattern

**Applies to:** GBV-related findings, protection-sensitive contexts, findings involving risk of harm

**Template:** "Review safeguarding protocols for [dimension]-related risks identified in the analysis"

**Action text variants:**
- "Conduct safeguarding risk assessment for [group] participation in [programme activity]"
- "Establish confidential reporting mechanisms for [GBV/safeguarding] concerns"
- "Train staff on GBV risk mitigation and survivor-centred referral pathways"
- "Review programme activities for potential [harm type] risks to [group]"

**Urgency:** immediate (safeguarding is always time-sensitive)

**Responsible role:** Safeguarding focal point

**Review required:** Always True

**Monitoring indicator:** "Safeguarding risk assessment completed; reporting mechanism established and functional"

**Example recommendation:**
"Conduct a safeguarding risk assessment for women's participation in [programme activity] in [location], and establish confidential reporting mechanisms for any GBV-related concerns identified during implementation. (Responsible: Safeguarding focal point; Urgency: immediate; Review: required; Evidence: Linked to finding F-012: suppressed intersection data on sex×GBV status in certain districts)"

## Monitoring and Evaluation Pattern

**Applies to:** Findings where indicators or targets need revision for equity responsiveness

**Template:** "Update M&E framework to include [dimension]-specific indicators and regular disaggregation checks"

**Action text variants:**
- "Revise [indicator] targets to reflect equity goals across [dimensions]"
- "Add [dimension]-disaggregated outcome indicators to the M&E plan"
- "Include regular disaggregation completeness checks in quarterly reporting"
- "Update the programme's theory of change to explicitly address [dimension] equity pathways"

**Urgency:** short_term or medium_term (depends on whether M&E revision is urgent for reporting)

**Responsible role:** MEAL/M&E officer

**Monitoring indicator:** "M&E plan updated with [dimension]-specific indicators; disaggregation completeness score at next round"

**Example recommendation:**
"Add disability-disaggregated participation and retention indicators to the M&E framework, and include quarterly completeness checks using Washington Group Short Set questions. (Responsible: MEAL/M&E officer; Urgency: short_term; Evidence: Linked to finding F-008: disability data was not collected in this programme cycle)"

## Further Investigation Pattern

**Applies to:** `intersection` findings that are suppressed (insufficient data for analysis), unexpected patterns needing qualitative follow-up

**Template:** "Commission targeted further investigation into [dimension] [indicator] patterns using qualitative methods"

**Action text variants:**
- "Conduct qualitative research (focus groups, key informant interviews) on [dimension] barriers in [location]"
- "Investigate [group] patterns of non-participation using community consultation methods"
- "Commission participatory action research with [group] to understand [indicator] barriers"
- "Follow up suppressed intersection cells with targeted data collection in [dimension×dimension]"

**Urgency:** medium_term or long_term (investigation takes planning)

**Responsible role:** Research lead

**Monitoring indicator:** "Qualitative investigation report completed with actionable findings"

**Example recommendation:**
"Commission qualitative research in [districts] to understand the barriers driving lower participation among [group], using focus group discussions and key informant interviews with community members and frontline staff. (Responsible: Research lead; Urgency: medium_term; Evidence: Linked to finding F-010: intersection data for sex×district was suppressed due to cell count below threshold — further investigation needed)"

## Donor Reporting Caveats Pattern

**Applies to:** Findings where data quality or evidence strength limits what can be reported to donors

**Template:** "Include caveats in donor reporting about limitations of [dimension] data and analysis confidence"

**Action text variants:**
- "In the next donor report, note that [dimension] findings are based on data with [specific limitation] and should be interpreted with [caveat]"
- "Flag in the narrative that [finding] has limited evidence strength and requires further validation"
- "Include a data limitations annex noting [dimension] completeness gaps and their impact on findings"

**Urgency:** short_term (next reporting cycle)

**Responsible role:** Programme manager

**Review required:** True (donor-facing caveats affect programme representation)

**Example recommendation:**
"In the next donor report, include a caveat that disability-disaggregated data was not collected using a validated measure (WG-SS). Findings on disability equity are limited to [X] records and should be treated as indicative rather than representative. (Responsible: Programme manager; Urgency: short_term; Evidence: Linked to finding F-008: disability data completeness was 45%, below 80% threshold)"

## Specialist Review Pattern

**Applies to:** Blocked findings (SAFE-08 trigger), sensitive intersections, GBV-related findings, child protection contexts

**Template:** "Engage a [dimension]-specialist reviewer to assess sensitive findings and advise on safe reporting"

**Action text variants:**
- "Commission a GBV specialist review of findings related to [specific intersection/dimension] to assess safe reporting options"
- "Engage a child protection specialist to review [finding] and recommend appropriate handling"
- "Refer blocked intersection findings to the [safeguarding/GESI/MEAL] team for specialist assessment"
- "Request specialist medical/health ethics review for health-related sensitive findings"

**Urgency:** immediate (blocked findings hold up downstream workflows)

**Responsible role:** GESI specialist

**Review required:** Always True

**Specialist review required:** Always True

**Evidence basis note:** In addition to the standard "Linked to finding [id]" citation, add: "[Triggered by Phase 3 SAFE-08: sensitive intersection with blocked visibility]"

**Example recommendation:**
"Engage a GESI specialist to review findings related to caste×religion intersection (blocked visibility) and advise on safe reporting options, including whether any external-facing claims can be made or whether the finding should remain internal-only. (Responsible: GESI specialist; Urgency: immediate; Review: required; Specialist review: required; Evidence: Linked to finding F-015: caste×religion intersection has blocked visibility per Phase 3 SAFE-08)"

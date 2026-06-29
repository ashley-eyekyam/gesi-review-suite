---
id: "KB-LANG-UNSAFE-CLAIMS"
title: "Unsafe Claims — Detection Patterns and Denylist"
source_name: "PRD GESI Review Suite — synthesised from evaluation quality review findings and FIND-04 narrative honesty requirements"
source_year: ""
last_reviewed: "2026-06-25"
volatile: true
applies_to:
  dimensions: ["sex-and-gender", "disability", "gbv-and-protection-sensitive", "caste-tribe-ethnicity-race", "poverty-income-vulnerability"]
  outputs: ["full-review-report", "donor-annex", "management-brief"]
  use_cases: ["donor-reporting", "equity-gap-review"]
scope: "global"
summary: "This fragment contains clearly labelled EXAMPLES of unsafe language patterns — over-confident, causal, stigmatising, or unsupported claims that GESI reports must not produce — plus the FIND-04 denylist with specific phrases, regex patterns, and numeric verification rules (D-15). Every unsafe example is paired with a safer alternative and labelled UNSAFE EXAMPLE to prevent misuse. Phase 5 implementation complete."
when_to_use: "When reviewing drafted GESI text for problematic claim patterns; when training report writers on what language to avoid; when checking that AI-generated text does not contain unsafe claims before including it in reports"
how_to_use: "Compare drafted text against the unsafe patterns listed; if similar patterns are found, use the paired safer alternative as a revision guide; do not copy the UNSAFE EXAMPLE text into any output; apply the regex and keyword checks from narrative_claim_checker.py"
cautions:
  - "CRITICAL: Every item in this fragment labelled UNSAFE EXAMPLE is language NOT to use — these are instructional examples of what to avoid, not reusable claims"
  - "Never copy UNSAFE EXAMPLE text from this fragment into any GESI output"
  - "The safer alternatives are also starting points — always adapt to the specific evidence context"
  - "The FIND-04 denylist contains exact phrases that must never appear in any GESI output"
do_not_use_for:
  - "Copying UNSAFE EXAMPLE text into any GESI output"
  - "Treating safer alternatives as final text without adapting them to the specific evidence context"
related_fragments: ["KB-LANG-SAFE-CLAIMS", "KB-LANG-CAVEATS", "KB-LANG-NO-STIGMA", "KB-LANG-DONOR-TONE"]
status: "Phase 5 implementation complete"
---

# Unsafe Claims — Detection Patterns and Denylist

This fragment provides instructional examples of unsafe claim patterns across all six D-14 categories, plus the FIND-04 over-generalisation denylist and numeric verification rules (D-15). Every example below is labelled **UNSAFE EXAMPLE** — this is language that must NOT appear in GESI outputs. Each is paired with a **SAFER ALTERNATIVE** to guide revision.

---

## Category 1: Unsupported Causal Claims

**UNSAFE EXAMPLE:** "The programme improved gender equality in the target community."
Why unsafe: Claims a causal relationship and a community-level outcome that programme M&E data cannot substantiate.
**SAFER ALTERNATIVE:** "Available data suggests that women's participation in economic activities increased during the programme period, though other concurrent factors may have contributed to this change."

**UNSAFE EXAMPLE:** "Women's empowerment increased by 23% as a result of the programme."
Why unsafe: "Empowerment" is a complex construct; "increased by 23%" implies precise measurement; "as a result of" makes an unsupported causal claim.
**SAFER ALTERNATIVE:** "Self-reported confidence in household economic decision-making increased from [X]% to [Y]% among women who completed the programme; this change is consistent with programme theory but cannot be attributed solely to programme activities."

**UNSAFE EXAMPLE:** "The training caused participants to change their behaviour."
Why unsafe: Assumes causation without a comparison group or causal evidence.
**SAFER ALTERNATIVE:** "Participants reported changes in [specific behaviour] after completing the training. Without a control group, these changes cannot be attributed solely to the training programme."

**Keywords to flag (from UNSAFE_CLAIM_PATTERNS):** "caused by", "because of", "resulted in", "led to", "due to", "driven by"

**Regex to flag:** `\b(caused|causes|causing)\b`, `\b(caused|causes|causing)\b.+\b(by|the)\b`

---

## Category 2: Stigmatising and Deficit Framing

**UNSAFE EXAMPLE:** "Disabled beneficiaries could not participate fully due to their conditions."
Why unsafe: Blames disability (a personal attribute) rather than identifying programme accessibility barriers.
**SAFER ALTERNATIVE:** "Persons with disabilities were under-represented in programme completion data ([X]% completion versus [Y]% for participants without disabilities). Available evidence suggests that programme venue accessibility and transport arrangements were barriers; this requires further investigation."

**UNSAFE EXAMPLE:** "The poor women in this community lack the skills to participate effectively."
Why unsafe: Stigmatises poverty and locates the problem in individual deficits rather than structural barriers.
**SAFER ALTERNATIVE:** "Women from lower-income households showed lower programme completion rates, which may reflect economic barriers to participation such as opportunity costs and transport costs rather than capability gaps."

**UNSAFE EXAMPLE:** "Vulnerable groups were not able to access services."
Why unsafe: Labels people as "vulnerable" as a fixed characteristic rather than describing specific barriers.
**SAFER ALTERNATIVE:** "Households in the lowest income quartile accessed fewer services ([X]% versus [Y]%), potentially facing economic, geographic, or informational barriers to access."

**Keywords to flag:** "the disabled", "the poor", "the vulnerable", "victim", "sufferer", "handicapped"

---

## Category 3: Over-Generalisation (FIND-04 Denylist)

**UNSAFE EXAMPLE:** "The programme was fully inclusive."
Why unsafe: No programme achieves full inclusion; makes an unverifiable absolute claim.
**SAFER ALTERNATIVE:** "Participation data shows that [X]% of registered participants were from [group], which is [above/below/broadly consistent with] the group's share of the target population."

**UNSAFE EXAMPLE:** "No one was left behind by this programme."
Why unsafe: Absolute claim that no programme can substantiate; implies perfect inclusion.
**SAFER ALTERNATIVE:** "Disaggregated data shows participation rates of [X]% for [group A] and [Y]% for [group B]. [Specific gaps requiring attention] remain."

**UNSAFE EXAMPLE:** "Women were empowered by the programme."
Why unsafe: Removes agency, makes unsupported causal claim, over-generalises experience.
**SAFER ALTERNATIVE:** "Women who participated in [programme component] reported increased [specific outcome], though this varied by [contextual factor]."

**UNSAFE EXAMPLE:** "Persons with disabilities benefited equally from the programme."
Why unsafe: "Equally" makes an absolute comparative claim that data cannot typically substantiate.
**SAFER ALTERNATIVE:** "Programme completion rates were [X]% for persons with disabilities and [Y]% for persons without disabilities ([X percentage points] difference)."

**UNSAFE EXAMPLE:** "The project eliminated barriers to participation."
Why unsafe: "Eliminated" is an absolute claim; barriers are typically reduced, not eliminated.
**SAFER ALTERNATIVE:** "The following barriers were addressed during the programme period: [specific barriers with evidence of change]. Monitoring data suggests these actions contributed to [specific improvement]."

**UNSAFE EXAMPLE:** "Completely resolved the identified challenges."
Why unsafe: Absolute claim of complete resolution, which is rarely verifiable.
**SAFER ALTERNATIVE:** "Progress was made toward addressing [specific challenge], with [X]% of [target] achieved by endline."

**FIND-04 exact denylist phrases (must be caught by regex/keyword scanning):**
- "fully inclusive" / "fully included"
- "no one left behind"
- "women were empowered"
- "persons with disabilities benefited equally"
- "the project eliminated barriers"
- "completely resolved" / "entirely successful"

**Regex pattern:** `\b(fully|completely|entirely|totally|absolutely)\b.+\b(inclusive|included|eliminated|resolved|addressed|solved)\b`

---

## Category 4: Removes Agency

**UNSAFE EXAMPLE:** "Beneficiaries were given training on income generation."
Why unsafe: "Were given" removes active participation; frames beneficiaries as passive recipients.
**SAFER ALTERNATIVE:** "Participants completed training on income generation, and [X]% reported applying the skills within [timeframe]."

**UNSAFE EXAMPLE:** "Women were provided with cash transfers."
Why unsafe: Passive receipt framing obscures the programme mechanism and women's role.
**SAFER ALTERNATIVE:** "Women received cash transfers through [mechanism] and reported using them for [specific purposes]."

**UNSAFE EXAMPLE:** "The community received support from the project."
Why unsafe: Vague and passive — does not specify who did what.
**SAFER ALTERNATIVE:** "The project provided [specific type of support] through [delivery mechanism], which [X]% of [target group] accessed."

**Keywords to flag:** "were given", "were provided", "received support"

**Regex to flag:** `\b(beneficiaries|participants|women|men|girls|boys)\b.+\b(were given|were provided|received support)\b`

---

## Category 5: Blames Community

**UNSAFE EXAMPLE:** "The community failed to participate in programme activities."
Why unsafe: Blames the community without examining programme accessibility or appropriateness.
**SAFER ALTERNATIVE:** "Programme participation in [community/area] was [X]%, which was lower than the programme target of [Y]%. Potential barriers include [specific barriers identified through assessment]."

**UNSAFE EXAMPLE:** "Cultural barriers prevented women from attending."
Why unsafe: Essentialises culture as a monolithic, unchanging barrier; no investigation of specific factors.
**SAFER ALTERNATIVE:** "Several factors affected women's attendance, including scheduling conflicts with care responsibilities, transport availability, and preferences for female-only sessions. Further consultation is needed to identify the most significant barriers."

**UNSAFE EXAMPLE:** "Local customs hindered programme implementation."
Why unsafe: Vague and blames local culture for programme challenges.
**SAFER ALTERNATIVE:** "Systemic factors, including limited access to [service] and structural constraints, contributed to the observed pattern. Programme implementation was affected by [specific challenge identified through monitoring]."

**UNSAFE EXAMPLE:** "Traditional practices are resistant to change."
Why unsafe: Stereotypes communities as static and resistant.
**SAFER ALTERNATIVE:** "Community consultation data suggests that practices regarding [specific domain] are evolving, with [X]% of respondents expressing openness to [change], while [Y]% cited [specific concerns]."

**Keywords to flag:** "community failed", "cultural barriers", "traditional practices prevented", "community resisted", "local customs hindered"

---

## Category 6: False Precision

**UNSAFE EXAMPLE:** "47.832% of women participated in programme activities."
Why unsafe: Implausible precision; three decimal places suggest a level of measurement accuracy that programme data cannot support.
**SAFER ALTERNATIVE:** "Approximately 48% of women participated in programme activities."

**UNSAFE EXAMPLE:** "The ratio was 1.24756:1."
Why unsafe: Excessive decimal places imply false precision.
**SAFER ALTERNATIVE:** "The ratio was 1.25:1."

**UNSAFE EXAMPLE:** "32.718 individuals benefited."
Why unsafe: Fractional individuals are illogical in participant counts.
**SAFER ALTERNATIVE:** "Approximately 33 individuals benefited" or "Data shows [X] participants benefited."

**Regex to flag:** `\d+\.\d{3,}%` (percentages with more than 2 decimal places)

**Safe alternative template:** "approximately [rounded percentage]%"

---

## Numeric Verification Rules (D-15)

When generating narrative text from structured finding data, the model must ensure every stated number matches the source data. The post-hoc Layer 2 scan (`narrative_claim_checker.py`) cross-references numbers in `narrative_text` against `skeleton_narrative` values.

**Rules for model:**
1. Do not round percentages unless the source data supports rounding and the rounding is documented (e.g., "approximately 48%" instead of "47.832%")
2. Do not change numbers from the skeleton narrative — including count, percentage, ratio, and baseline values
3. If readability requires approximation, use "approximately [value]" or "nearly [value]" and ensure the approximation is within 0.5 percentage points of the source value
4. Any number stated in narrative text must be cross-checkable to a specific field in `skeleton_narrative`
5. If the narrative text uses different units or denominators than the skeleton narrative, flag this as a potentially unsupported numeric claim

**Example of numeric verification:**
- Skeleton narrative: "For participation, sex=female rate was 42.1% (30 of 85)"
- Safe narrative: "Women's participation rate was 42.1% (30 of 85 participants)"
- Unsafe narrative: "About 40% of women participated" — flagged because stated value (40%) differs from source (42.1%) by more than 0.5 pp

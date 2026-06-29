# Interpretation Rules

**Status: Phase 5 implementation complete.**

This file defines the rules for converting quantitative findings into safe narrative interpretations. These rules govern what language constructs are permitted, what evidence basis is required before a finding can be stated, how confidence levels are assigned to interpretations, and what contextual factors must be acknowledged when generating programme-context findings from limited data.

## Permitted Language Constructs

The following language constructs are permitted when drafting narrative text for findings:

**Descriptive (preferred for most findings):**
- "Data shows that [X]% of [group] [indicator] was [value]."
- "Available data indicates [pattern] for [dimension]."
- "The analysis found that [finding] among [group]."

**Comparative (use when contrasting groups):**
- "[Group A] had a [X]% [indicator] rate compared to [Group B] at [Y]%."
- "[Group A] participated at a lower rate than [Group B]: [X]% versus [Y]%."
- "The difference between [Group A] and [Group B] was [X percentage points]."

**Conditional (use when interpretation depends on context):**
- "If this pattern holds across the programme area, it suggests [interpretation]."
- "Based on available data, [claim] is consistent with programme theory."
- "Under the assumption that [context factor], the finding indicates [interpretation]."

**Tentative (use for weak/moderate evidence):**
- "The data suggests that [finding], though further investigation is needed."
- "This pattern is consistent with [interpretation], but alternative explanations are possible."
- "Preliminary evidence indicates [finding]. This should be treated with caution."

**Hedging verbs (preferred):** "suggests", "indicates", "is consistent with", "data shows", "the analysis found", "the available evidence points to"

## Prohibited Language Constructs

The following language constructs must never appear in interpretation narrative text:

**Causal without evidence:**
- ❌ "caused by", "because of" (without direct evidence), "resulted in", "led to", "due to [the programme]"
- ❌ "Women did not attend because..." — implies causation without evidence
- ❌ "The programme improved [outcome]" — causal claim requiring comparison group
- ✅ "Data shows attendance was [X]% for women, compared to [Y]% for men. These findings are consistent with known barriers but the cause is not determined from available data."

**Absolute qualifiers (over-claiming):**
- ❌ "fully inclusive", "completely resolved", "entirely successful", "totally addressed"
- ❌ "proves that", "definitively shows", "demonstrates conclusively"
- ❌ "eliminated barriers", "solved the problem"
- ✅ "progress toward inclusion indicators was observed, though gaps remain and further assessment is needed"

**Attribution without basis:**
- ❌ "Men are more likely to..." as a generalisation about inherent characteristics
- ❌ "Women lack..." — deficit framing
- ❌ "Community failed to..." — blame assignment
- ❌ "Beneficiaries were empowered" — removes agency and makes unsupported causal claim

**Stigmatising language:**
- ❌ "the disabled", "the poor", "the vulnerable" as group nouns
- ❌ "victim", "sufferer", "handicapped"
- ❌ "illegal migrants", "illegal immigrants"
- ✅ "persons with disabilities", "households experiencing poverty", "individuals in vulnerable situations"

## Evidence Basis Requirements

- Every narrative claim must trace to a specific `finding_id` with corresponding `skeleton_narrative` data
- Percentage-point differences must meet minimum magnitude threshold (≥5 percentage points) before being stated as a substantive finding in narrative text. Smaller differences should be noted as marginal or not significant.
- Parity ratios below 0.80 are a pattern warranting narrative attention; ratios between 0.80 and 0.94 are marginal and should be described as such
- Every claim must reference the source of its data: "analysis of registration data", "from the endline survey", "based on programme monitoring data"
- Claims without explicit source references are not permitted

## Confidence Level Assignment Rules (D-08)

The model assigns confidence based on `evidence_strength` plus assessment of programme context, data collection approach, and alternative explanations. Script enforces the ceiling.

| evidence_strength | Max Confidence | Typical Context Boosts |
|-------------------|----------------|----------------------|
| strong | high | Well-documented programme context, validated measurement tools, consistent with external benchmarks |
| moderate | medium | Good programme context, standard measurement approach, plausible given sector knowledge |
| weak | low | Limited context available, single data source, known collection challenges |
| absent | low | Cell suppressed or dimension blocked — narrative explains data gap, not substantive finding |

**Cap enforcement rules:**
- `strong` evidence_strength allows `high`, `medium`, or `low` confidence
- `moderate` evidence_strength allows `medium` or `low` — never `high`
- `weak` evidence_strength allows only `low` — never `medium` or `high`
- `absent` evidence_strength allows only `low`
- If context is unavailable (D-19), confidence is capped at `low` regardless of evidence_strength

**Confidence must be downgraded when:**
- Data is self-reported without verification
- Sample size is borderline for the dimension
- Multiple alternative explanations exist that the data cannot rule out
- Programme context was declined (D-19)

## Contextual Acknowledgement Requirements (D-19)

Every interpretation must acknowledge sector, geography, and programme type from intake as context qualifiers:

- Always include context qualifier: "In this [sector] programme in [geography], analysis shows..."
- If context was declined by user: "The programme context was not provided for this finding. The observed pattern may reflect programme barriers, data collection patterns, or external factors — interpretation is limited."
- When `context_unavailable = True`: confidence must be capped at `low`
- Acknowledge data limitations inline: "Based on available data, which has [caveats], the finding indicates..."

## Skeleton Narrative Format (D-07)

The script-generated skeleton narrative follows this format — the model never changes it:

**Standard gap finding:**
"For [indicator], [group] [rate_type] was [X]% ([n] of [N]), compared to [baseline_group] at [Y]% ([m] of [M]). Gap severity: [severity]. Parity ratio: [ratio]."

**No-gap finding:**
"For [indicator], [group] [rate_type] was [X]%, parity ratio [ratio] — no significant gap detected."

**Suppressed/blocked finding:**
"Data on [dimension] is unavailable for disaggregation. Status: [status]. Completeness: [score]."

**Intersection suppressed:**
"Insufficient data to report on [dim1]×[dim2] intersection ([group1] × [group2]) — cell suppressed."

## Evidence Strength Derivation Rules (D-06)

Evidence strength is script-derived from three factors. The model should be aware of these rules but never calculates them directly:

1. **Sample size:** Large (≥100), medium (30–99), small (<30)
2. **Completeness:** High (≥0.90), moderate (0.80–0.89), low (<0.80)
3. **Gap magnitude:** Large (parity < 0.50), moderate (0.50–0.79), small (≥0.80)

**Combined outcome:**
- **strong:** Large sample + high completeness + large gap
- **moderate:** Medium sample OR moderate completeness
- **weak:** Small sample OR low completeness
- **absent:** Cell suppressed (parity_ratio is None)

The model can only upgrade evidence_strength (e.g., from moderate to strong based on external benchmarks), never downgrade. Upgrades must be logged with reason.

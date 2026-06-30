---
name: gesi-action-planner
description: Generates evidence-linked, actionable programme recommendations from the interpretation stage findings.
phase: "5"
disable-model-invocation: true
user-invocable: false
---

# GESI Action Planner — Internal Stage Skill

Internal stage skill — loaded by the orchestrator via relative path; not a top-level skill.

## Purpose

Generates evidence-linked, actionable programme recommendations connected to the findings from the interpretation stage. Every recommendation includes a responsible role, urgency level, evidence basis citing the specific finding, associated risk notes, monitoring indicators, and human review requirement flags.

This stage is the boundary between deterministic template matching (handled by `scripts/recommendation_builder.py`) and model contextualisation. The script matches findings to recommendation templates and pre-fills deterministic fields; the model drafts action text, assigns responsible roles, assesses risks, and tailors monitoring indicators to programme context.

## Stage

Recommendation and action planning — runs after context interpretation (finding shells + model narrative), before output generation (Phase 6 DOCX/PDF/PPTX/HTML rendering).

## Inputs Expected

- `stage-outputs/findings.json` — full findings with `finding_id`, `finding_type`, `dimension`, `indicator`, `severity`, `evidence_strength`, `narrative_text`, `visibility`, `caveats[]`
- `stage-outputs/safe_claim_bank.json` — verified safe claims with `claim_status`
- `handoffs/analysis.json` — Phase 4 analysis handoff with equity gap magnitudes for prioritisation
- `intake.json` — programme context, sector, audience, and output format requests
- `scripts/recommendation_builder.py` — deterministic template matching (D-29), evidence basis building (D-31), 1:1/many:1 cardinality (D-30), data collection recommendation structure (D-21)
- `internal-skills/gesi-action-planner/recommendation-patterns.md` — 9-category template library (D-28)
- `internal-skills/gesi-action-planner/action-matrix-rules.md` — column structure, ordering, grouping, export rules

## Outputs Produced

- `stage-outputs/recommendations.json` — structured recommendations each with: `recommendation_id`, `recommendation_type`, `action`, `responsible_role`, `urgency`, `evidence_basis`, `risks[]`, `monitoring_indicators[]`, `review_required`, `specialist_review_required`, `linked_finding_ids[]`
- `stage-outputs/action_matrix.json` — summary table of all recommendations for the action matrix output, ordered by urgency and grouped by recommendation type
- `handoffs/interpretation.json` — stage handoff updated with recommendation results, including `next_stage_recommendation` for Phase 6

## Safety Requirements

- **D-31: Every recommendation must have linked_finding_ids** — no recommendation exists without a documented evidence basis citing specific finding IDs
- **D-20: Weak/absent evidence → data collection improvement only** — findings with evidence_strength `weak` or `absent` generate data collection improvement recommendations, not substantive programme recommendations
- **Specialist review required for sensitive intersections** — any recommendation involving blocked visibility, GBV-related findings, or sensitive dimensions (from Phase 3 `sensitive-fields.yaml` and `restricted_fields.json`) must have `specialist_review_required = True` (SAFE-08 trigger)
- **Access-harm risk flag** — if a recommended change could inadvertently reduce access for any group (e.g., raising eligibility criteria or moving service locations), flag this with a risk note and ensure `review_required = True`
- **Must not recommend changes without evidence** — recommendations must not suggest programme redesign or additional investment unless a specific finding supports the need
- **Over-urgency prevention** — urgency must not be overstated without evidence of harm. Only findings with `severity = severe` get `immediate` urgency. Other severity levels map to proportionally lower urgency

## Loading Notes

Loaded by the orchestrator at runtime using:

```
internal-skills/gesi-action-planner/SKILL.md
```

The model generates recommendation content using `recommendation-patterns.md` for template starting points and `action-matrix-rules.md` for structured output guidance. The `scripts/recommendation_builder.py` handles deterministic template matching, evidence basis construction, and prioritisation.

## Recommendation Generation Workflow

When the model receives the recommendation generation task from `interpretation_hook.py`:

1. **Read findings:** Review each finding's `finding_id`, `finding_type` (gap/intersection/data_quality_gap), `dimension`, `indicator`, `severity`, and `evidence_strength`.
2. **Apply D-20 filter:** For findings with `evidence_strength` in ("weak", "absent"), generate a data collection improvement recommendation only (use `recommendation-patterns.md` Data Collection Improvement pattern). Do NOT generate substantive programme recommendations for these findings.
3. **Apply D-29 template matching:** For findings with sufficient evidence (moderate or strong), match the `finding_type` to the primary recommendation type:
   - `equity_gap` → `programme_adaptation`
   - `data_quality_gap` → `data_collection_improvement`
   - `intersection` (blocked) → `specialist_review`
   - `intersection` (non-blocked, suppressed) → `further_investigation`
   - `data_readiness_insufficient` → `data_collection_improvement`
4. **Draft action text:** Using the template from `recommendation-patterns.md` for the matched type, draft context-specific action text. Be specific — include the dimension and indicator from the finding. Use active voice: "Revise venue selection criteria..." not "Venue selection should be reviewed."
5. **Assign responsible role:** Choose the most appropriate role for the recommendation type (programme manager, MEAL officer, safeguarding focal point, GESI specialist, etc.). Be specific about who is responsible.
6. **Derive urgency:** Use the finding's severity to determine appropriate urgency level — not all moderate gaps need immediate action.
7. **Build evidence basis (D-31):** Format as: "Linked to finding [finding_id]: [one-line summary of finding]"
8. **Assess risks:** Consider whether the recommendation could inadvertently reduce access for any group. If so, add a risk note and flag `review_required`.
9. **Select monitoring indicators:** Choose indicators that are specific, measurable, and tied to the finding's dimension.
10. **Flag review requirements:** Set `specialist_review_required = True` for sensitive dimensions, blocked findings, or GBV-related contexts.

## Urgency Classification Rules

| Severity | Urgency | When to Use | Example |
|----------|---------|-------------|---------|
| severe | immediate | Evidence of active harm, significant equity gap requiring urgent correction | Parity ratio < 0.50; GBV risk identified; complete exclusion of a group |
| moderate | short_term | Gap exceeds threshold but no immediate harm | Parity ratio 0.50–0.79; data quality blocking analysis |
| marginal | medium_term | Systematic improvement needed, no acute gap | Parity ratio 0.80–0.94; moderate missingness |
| none / not enough data | long_term | Background improvements, capacity building | No gap detected; insufficient data to assess |

## Finding-to-Recommendation Linkage (D-30)

**Default: 1:1 —** Every finding produces exactly one recommendation.

**Many:1 merge —** The model can merge related findings into a single recommendation when they address the same root cause. The resulting recommendation carries all `linked_finding_ids` in an array. Example: multiple age-disaggregated gaps related to the same accessibility barrier can be merged into one "venue accessibility" recommendation.

**1:many split —** Severe findings can produce multiple recommendations across different categories. Example: a GBV-related finding with blocked visibility generates both a "safeguarding" recommendation (immediate) and a "specialist_review" recommendation.

## Access-Harm Risk Flag

Before finalising any recommendation, check whether the recommended change could:

- Require documentation that excludes certain groups (e.g., ID cards, proof of address)
- Move service locations that are accessible only to certain groups
- Raise eligibility criteria that disproportionately affect marginalised groups
- Create costs (time, transport, fees) that exclude lower-income participants
- Use communication channels that do not reach all groups (e.g., digital-only, language-restricted)

If any of these risks apply:
1. Add a specific risk note to the recommendation
2. Set `review_required = True`
3. Suggest mitigation in the action text (e.g., "If relocating services, ensure new location is accessible by public transport from all target communities")

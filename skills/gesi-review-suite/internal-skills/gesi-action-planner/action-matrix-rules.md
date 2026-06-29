# Action Matrix Rules

**Status: Phase 5 implementation complete.**

This file defines the rules for constructing the action matrix output from the structured recommendations produced by the action planner. These rules specify the action matrix table structure, how recommendations are ordered and grouped, what information appears in each column, and how the matrix is exported.

## Action Matrix Column Structure

Each action matrix entry (row) has the following columns:

| Column | Type | Description | Required | Example |
|--------|------|-------------|----------|---------|
| `recommendation_id` | string | Unique identifier for the recommendation | Yes | `rec-001` |
| `type` | string | D-28 recommendation type from controlled vocabulary | Yes | `programme_adaptation` |
| `action` | string | Specific actionable text | Yes | "Revise outreach strategy for women in District X" |
| `responsible_role` | string | The person or team responsible for implementation | Yes | "Programme Manager" |
| `urgency` | string | One of: immediate, short_term, medium_term, long_term | Yes | `short_term` |
| `evidence_basis` | string | D-31: "Linked to finding [id]: [one-line summary]" | Yes | "Linked to finding F-003:..." |
| `risks` | array of strings | Risks associated with implementing (or not implementing) the recommendation | Yes | ["Without outreach revision, gender equity gap may persist"] |
| `monitoring_indicators` | array of strings | How progress or completion will be measured | Yes | ["Women's participation parity ratio at next assessment"] |
| `review_required` | boolean | Whether a human review is required before the recommendation proceeds | Yes | `false` |
| `specialist_review_required` | boolean | Whether a specialist (GESI, GBV, protection) must review | Yes | `false` |
| `linked_finding_ids` | array of strings | D-30: finding IDs linked to this recommendation | Yes | `["F-003"]` |
| `target_date` | string or null | Optional target date or timeframe for completion | No | "2026-Q3" |

## Ordering Rules

Recommendations in the action matrix must be ordered as follows:

1. **Primary sort: urgency** — most urgent first:
   - `immediate` first (active risk of harm or blocked downstream workflows)
   - `short_term` second (next programme cycle, 1–3 months)
   - `medium_term` third (6–12 months)
   - `long_term` last (next programme phase)

2. **Secondary sort: evidence strength** — within the same urgency level, order by evidence strength:
   - `strong` before `moderate` before `weak` before `absent`
   - This ensures recommendations with the strongest evidence basis appear first within each urgency band

3. **Tertiary sort (tiebreaker):** By severity within same urgency+evidence tier:
   - `severe` before `moderate` before `marginal` before `none`

## Grouping Rules

Within the ordered matrix, group recommendations by common characteristics for readability:

1. **Primary grouping: recommendation_type** — All recommendations of the same type appear together within their urgency band. For example, all `programme_adaptation` recommendations are grouped, then all `data_collection_improvement` recommendations within the same urgency.

2. **Secondary grouping: dimension** — Within a recommendation_type group, order by dimension alphabetically:
   - age, caste, disability, ethnicity, location, migration_status, religion, sex
   - For intersectional recommendations, use the first dimension in the pair

3. **Cross-reference grouping:** When multiple recommendations from different types address the same dimension, add a cross-reference note in the action text: "See also [other recommendation type] recommendation for [same dimension]."

## Export Rules

The action matrix is exported in two formats:

**1. JSON format (primary — written to `stage-outputs/action_matrix.json`):**
- Full structured array of recommendation entries with all columns
- Ordered per ordering rules above
- Grouped markers included as `group_type` and `group_dimension` fields

**2. Markdown table (generated at render time — for management briefs and annexes):**
- Simplified columns: Action | Responsible Role | Urgency | Evidence Basis | Monitoring Indicator
- Full detail columns (for internal use): All 12 columns above

**Output structure:**
```json
{
  "session_id": "...",
  "recommendations": [
    {
      "recommendation_id": "...",
      "type": "...",
      "action": "...",
      "responsible_role": "...",
      "urgency": "...",
      "evidence_basis": "...",
      "risks": ["..."],
      "monitoring_indicators": ["..."],
      "review_required": false,
      "specialist_review_required": false,
      "linked_finding_ids": ["..."],
      "target_date": null,
      "group_type": "programme_adaptation",
      "group_dimension": "sex"
    }
  ],
  "ordering_applied": "urgency:evidence_strength:severity",
  "grouping_applied": "recommendation_type:dimension"
}
```

## Review Requirement Flag Rules

The following rules determine when `review_required` and `specialist_review_required` are set to `True`:

**`review_required = True` when:**
- The recommendation type is `safeguarding` or `specialist_review` — always
- The recommendation affects donor-facing outputs (type `donor_reporting_caveats`) — always
- The linked finding has `visibility = blocked` — the recommendation must be reviewed before proceeding
- `access_harm_risk` is flagged — the recommendation could inadvertently reduce access for a group
- The linked finding involves GBV, child protection, or protection-sensitive dimensions

**`specialist_review_required = True` when:**
- The recommendation type is `specialist_review` — always (by definition)
- The linked finding is an intersection with `blocked` visibility due to two highly_sensitive dimensions (SAFE-08 trigger)
- The linked finding involves GBV, safeguarding, or child protection contexts
- The linked finding dimension is identified as `highly_sensitive` in Phase 3 `sensitive-fields.yaml`

**Specialist type notation:**
When `specialist_review_required = True`, the `evidence_basis` must additionally cite the Phase 3 SAFE-08 trigger:
"[Triggered by Phase 3 SAFE-08: sensitive intersection with blocked visibility]"

**Responsible role for review-required recommendations:**
- `review_required` but not `specialist_review_required`: Programme manager or MEAL lead reviews
- `specialist_review_required`: Designated GESI specialist, GBV specialist, or protection focal point reviews

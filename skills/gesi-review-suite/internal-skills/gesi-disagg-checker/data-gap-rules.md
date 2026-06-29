# Data Gap Rules

**Status: implemented Phase 4. Defines classification and response rules for data gaps identified by the disaggregation checker.**

## Gap Type Classification

### Not Collected (absent)
**Condition:** Column not present in the dataset, or column exists but has zero non-null values.
**Response language:** "This dimension was not collected in the current dataset. Absence of data does not confirm or deny inclusion — the dimension may have been collected in other programme instruments or intentionally excluded."
**Improvement recommendation:** "Add `[dimension]` field to data collection instruments for future rounds — this dimension is absent from the current dataset."

### Sparse Collection (blocked)
**Condition:** Column present but completeness below 80% threshold per D-01.
**Response language:** "Insufficient data for disaggregated reporting on `[dimension]`. Data collection improvement is recommended for future rounds — current completeness is `[score]%`, below the 80% threshold for reliable equity analysis."
**Improvement recommendation:** "Improve data collection for `[dimension]` — current completeness is `[score]%`, below the 80% threshold (D-01). Target at least 80% non-null rate in future data collection rounds."

### Suppressed (blocked — delegated to privacy guard)
**Condition:** Column present and complete but all groups suppressed by Phase 3 privacy guard. The disagg checker does not directly detect suppression — this gap type is identified by the equity analyser when it receives blocked dimensions from suppression_policy.json.
**Response language:** Not applicable at the disagg checker level — suppression gaps emerge in equity analysis, not completeness checking.

## Response per Status

| Status | Response Template |
|--------|------------------|
| `reportable` | "Dimension `[dim]` is `[score]%` complete — safe for equity analysis with standard caveats." |
| `blocked` | "Dimension `[dim]` is only `[score]%` complete — below the 80% threshold for equity analysis. Consider improving data collection for this dimension in future rounds." |
| `absent` | "Dimension `[dim]` has no usable records in this dataset. Data collection for this dimension is absent or entirely missing." |

## Escalation Rule

When **more than 3 default dimensions** (sex, age, disability, location) are missing or blocked, flag as a **systemic data collection gap** and recommend a full data collection review. This indicates a structural issue with the data collection instrument or process, not just isolated gaps.

## Minimum Viable Disaggregation Rule

If **sex/gender AND at least one other dimension** are reportable (≥80%), the review can proceed with those dimensions. If only sex/gender is available with all other dimensions blocked or absent, prominently note the limitation: "Only sex/gender disaggregation is available — all other dimensions are below the 80% completeness threshold or absent. Broader intersectional and equity gap analysis is not possible with current data."

## Data Collection Improvement Note Trigger

Per the PRD: dimensions with ≥80% missingness (<20% completeness) must produce a data collection improvement note finding. This is triggered by the `absent` and `blocked` statuses, which both produce `data_collection_recommendations` entries in `disagg_review.json`.

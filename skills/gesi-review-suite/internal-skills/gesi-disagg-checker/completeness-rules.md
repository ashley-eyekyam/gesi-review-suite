# Completeness Rules

**Status: implemented Phase 4. Defines the completeness assessment rules for the disaggregation checker per D-01 through D-04.**

## Completeness Threshold Bands

| Status | Threshold | Description |
|--------|-----------|-------------|
| **reportable** | completeness ≥ 0.80 (80%) | Safe for equity analysis with standard caveats. Dimension proceeds to group counts, parity ratios, and gap calculation. |
| **blocked** | 0.01 ≤ completeness < 0.80 | Below the 80% threshold per D-01. Dimension receives a data collection improvement recommendation. Excluded from equity gap analysis. |
| **absent** | completeness = 0.0 | No non-null values present, or column does not exist in the dataset. Dimension is listed as absent with a recommendation to add to data collection instruments. |

## Completeness Scoring Formula

```
completeness_score = non_null_count / total_rows

Where:
  non_null_count = len(df[dimension].dropna())
  total_rows     = len(df)
```

Per D-02: this is the non-null rate only. No additional factors (category coverage, known/unknown ratio, value validity) are folded into the score. The score is calculated per-dimension, per indicator. Results are rounded to 4 decimal places.

## Default Dimensions

The disagg checker always assesses these four standard GESI dimensions regardless of completeness:
- **sex** (or gender, mapped to standard concept by field mapper)
- **age** (or age_group, age_band)
- **disability** (or disability_functioning, disability_status)
- **location** (or district, region, admin_unit)

User-selected dimensions from `intake.json` are added to this default set. The checker reports on every dimension present in the dataset that maps to a known GESI concept.

## Single-Dimension Warning Rule (D-04)

**Trigger:** exactly 1 dimension has status `reportable` (all others are `blocked` or `absent`).

**Warning text:** "Single-dimension reporting may mask intersectional patterns — intersectional analysis requires at least 2 reportable dimensions."

**Behaviour:** The warning is added to the `warnings` list. Equity analysis proceeds with the single reportable dimension. Intersectional analysis produces no results (needs ≥2 dimensions).

## Status Classification Table

| Condition | Status | Action |
|-----------|--------|--------|
| completeness ≥ 0.80 | `reportable` | Proceed to equity gap analysis with standard caveats |
| 0.01 ≤ completeness < 0.80 | `blocked` | Add data collection improvement recommendation; exclude from equity analysis |
| completeness = 0.0 | `absent` | Note dimension absence; recommend adding to future data collection instruments |
| Column not in dataset | `absent` | Note dimension absence; score set to 0.0 |

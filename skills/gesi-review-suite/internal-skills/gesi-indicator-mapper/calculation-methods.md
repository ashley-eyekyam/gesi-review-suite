# Calculation Methods

**Status: implemented in Phase 3.**

This file defines the calculation methods available for each indicator category. These methods specify the deterministic formula, the required input columns, the expected output columns, the applicable script in `scripts/`, and the caveat conditions that must accompany the result. All calculations that can be performed deterministically should use the specified script; model-level interpretation comes after script outputs are available.

## Count and Percentage

- **Script**: `group_counts.py` (Phase 4)
- **Inputs**: `[dimension_column, indicator_column]`
- **Outputs**: `[group, count, percent, denominator]`
- **Caveat**: Percentages based on suppressed cell counts inherit the suppression label.

## Parity Ratio

- **Script**: `equity_gap.py` (Phase 4)
- **Inputs**: `[reference_group_count, comparison_group_count]`
- **Outputs**: `[parity_ratio, gap_direction, gap_magnitude]`
- **Caveat**: Parity ratios are not calculable when either count is suppressed.

## Baseline-to-Endline Change

- **Script**: `equity_gap.py` (Phase 4)
- **Inputs**: `[baseline_score, endline_score, group_column]`
- **Outputs**: `[mean_change_by_group, significance_caveat]`
- **Caveat**: Small sample sizes require explicit caveats; significance is advisory.

## Missingness Rate

- **Script**: `missingness_profile.py`
- **Inputs**: `[column]`
- **Outputs**: `[missing_count, missing_percent, data_quality_flag]`
- **Caveat**: Rates above 30% for GESI dimension fields are flagged as critical.

## Suppression Application Rule

After all calculations, any group with a count below the configured threshold (default n<5) is suppressed before outputs are written. Labels from the suppression taxonomy (`privacy`, `small group size`, `internal review only`, `insufficient data`, `sensitive intersection`) propagate to derived percentages and charts.

## No Fabricated Standards

Calculation methods are generic descriptions — the mapper never specifies a precise formula, denominator, or donor standard that is not explicitly supported by available data and reference fragments. When a required input column or denominator is absent, the indicator is flagged with the appropriate MAP-07 uncertainty flag rather than assumed.

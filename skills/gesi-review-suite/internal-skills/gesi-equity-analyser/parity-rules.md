# Parity Rules

Defines parity ratio calculation rules used by the equity analyser per D-05 through D-08 and D-16.

## Parity Ratio Formula

```
parity_ratio = group_rate / baseline_rate

Where:
  group_rate    = group_count / total_count
  baseline_rate = baseline_count / total_count
```

- A parity ratio of 1.0 indicates the group's share of the total population matches the baseline group's share.
- A parity ratio below 1.0 indicates the group is under-represented relative to the baseline.
- A parity ratio above 1.0 indicates the group is over-represented relative to the baseline.

The formula always uses `total_count` as the denominator for both rates — this ensures the rates are comparable.

## Baseline Selection (D-05)

**Rule: largest group by count in each dimension.** The baseline is the group with the highest count value in the `groups` list. When multiple groups tie for the largest count, the first group encountered in iteration is used. The baseline group label is recorded in the equity analysis output and calculation log.

**Example:** For dimension `sex`, the groups might be `sex=female` (count=42) and `sex=male` (count=58). The baseline is `sex=male` because 58 > 42.

**Explicit override:** The `baseline_group` parameter to `calculate_equity_gaps()` overrides auto-detection. Use when the programme context or donor template dictates a specific reference group.

### D-07: Available Indicators Only

The equity analyser checks which indicator columns exist in the mapped data and calculates rates only for available indicators. If no satisfaction column exists, satisfaction parity is skipped — no false-zero flags.

## Zero-Baseline Guard (D-08)

Three conditions cause the parity ratio calculation to return `(None, error_string)`:

1. **total_count == 0** → `"skipped — no population data"`
2. **baseline_count == 0** → `"skipped — baseline group has zero count"`
3. **baseline_rate == 0** (baseline_count > 0 but total_count is 0) → `"skipped — baseline rate is zero"`

When any of these conditions apply, the entire dimension is skipped. No parity ratio is calculated, and the dimension name is added to `skipped_dimensions` in the output.

## Inline Denominator Requirement (D-16)

Every rate, percentage, and parity ratio in equity analysis output must carry its denominator and numerator inline. The format is:

```
denominator: "{count} of {total}"
numerator:   "{count}"
```

Example: "23% (34 of 148)" — the inline denominator `"34 of 148"` appears directly in the equity gap entry alongside the parity ratio. This satisfies the ANAL-04 explicit-denominator requirement at the point of reading, not just in the audit trail.

## Parity Ratio Display Rules

- Always show both the parity ratio and the underlying counts inline.
- Never present a parity ratio without its denominator string.
- Never present a parity ratio where the reference or comparison group count is below the suppression threshold.
- The `is_suppressed` flag on each group determines whether parity can be calculated — suppressed groups get gap_severity `"not enough data"` regardless of ratio per D-15.

## Caution Language for Interpretation

The host model must include this caveat when discussing parity ratios in findings or narratives:

> "Parity ratios describe the relative distribution of programme reach across groups. They do not independently establish inequality of opportunity, discrimination, or programme failure. Differences may reflect pre-existing structural inequalities, programme design choices (e.g., targeting specific groups), data collection patterns, seasonal factors, or external conditions beyond programme control. Interpretation must consider the full programme context."

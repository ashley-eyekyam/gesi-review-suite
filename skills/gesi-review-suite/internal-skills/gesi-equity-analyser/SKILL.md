---
name: gesi-equity-analyser
description: Calculates parity ratios and gap metrics across GESI dimensions, classifying equity findings by severity tier.
phase: "4"
disable-model-invocation: true
user-invocable: false
---

# GESI Equity Analyser — Internal Stage Skill

Internal stage skill — loaded by the orchestrator via relative path; not a top-level skill.

## Purpose

Calculates group counts, percentages, parity ratios, equity gaps, and gap severity classification for each reportable dimension using deterministic Python scripts. Applies Phase 3 suppression before producing output. Every calculation is logged with explicit inline denominators per D-16.

## Stage

analysis — runs after disagg_check confirms which dimensions are reportable. This is the second analysis stage in the Phase 4 pipeline.

## Belongs To

`gesi-orchestrator` — loaded as an internal stage skill at `internal-skills/gesi-equity-analyser/SKILL.md`.

## When to Activate

The orchestrator activates this stage when:
- `stage-outputs/disagg_review.json` exists with at least one `reportable` dimension
- The user's review purpose includes equity gap review, baseline/midline/endline review, or donor reporting
- Suppression policy is available from Phase 3 privacy guard

## Inputs Expected

- `stage-outputs/disagg_review.json` — reportable dimensions list (status == "reportable"), blocked dimensions to skip
- `handoffs/mapping.json` — mapped fields, indicator mappings, sensitive categories present
- `suppression_policy.json` — minimum cell size threshold from Phase 3
- `safety_review.json` — privacy guard decisions, output mode restrictions
- Normalised data tables in `normalised/` — CSV or JSON ready for analysis

## Outputs Produced

- `stage-outputs/equity_analysis.json` — equity gaps per dimension with parity ratios, gap severity, inline denominators, suppression status
- `stage-outputs/equity_calculation_log.json` — per D-13: every count, percentage, parity ratio, and gap classification logged with operation/inputs/formula/result/run_id/timestamp/human_readable
- `handoffs/analysis.json` — stage handoff with equity results written by `analysis_hook.py`

## Activation Notes

The deterministic scripts `scripts/group_counts.py` and `scripts/equity_gap.py` perform all calculations. The model interprets results and adds contextual caveats but does not perform arithmetic. The `analysis_hook.py` coordinator orchestrates: for each reportable dimension, it calls `group_counts.count_groups()` then `equity_gap.calculate_equity_gaps()`, writes the per-stage calculation log, and produces `equity_analysis.json`.

## Safety Notes

- Parity ratios are relative comparisons — they do not establish causation. Always caveat that observed gaps may reflect pre-existing structural inequalities, programme design choices, data collection patterns, or external factors.
- Results must include inline denominators per D-16: every rate, percentage, and parity ratio must show the count and total (e.g., "42 of 150"). Never present a rate or ratio without its underlying counts.
- Suppression is applied before output — no group with count < threshold may appear in `equity_analysis.json` with actual values. Suppressed cells receive gap_severity "not enough data" per D-15.
- Dimensions marked as blocked in disagg_review.json are skipped entirely — the equity analyser must not calculate gaps for dimensions below the 80% completeness threshold.
- The calculation log is append-only per D-13 — each run appends new entries, never overwrites originals.

## Parity Methodology (D-05 through D-08)

### D-05: Largest-Group Baseline

Default baseline = the group with the highest count in that dimension. No external census or target data required. The calculation log records which group was used as baseline for every parity calculation.

### D-06: Four-Tier Gap Severity

| Gap Severity | Parity Ratio Range |
|-------------|-------------------|
| none | ≥ 0.95 |
| marginal | 0.80 – 0.94 |
| moderate | 0.50 – 0.79 |
| severe | < 0.50 |

### D-07: Available Indicators Only

The equity analyser checks which indicator columns exist in the mapped data and calculates rates only for available indicators. If no satisfaction column exists, satisfaction parity is skipped — no false-zero flags.

### D-08: Zero-Baseline Skip

If the baseline group has count=0, or every group has count=0 for a dimension-indicator combination, parity calculation is skipped entirely. A "skipped — no population data" entry is written to the calculation log. Division by zero is never attempted.

## Suppression-Before-Output Rule

Every output must pass through Phase 3 `small_cell_suppression.suppress_table()` and `complementary_suppression.apply_complementary_suppression()` before writing to the workspace. This is enforced by `group_counts.py` which calls both suppression functions internally. The equity analyser never emits unsuppressed counts.

## Handoff Expectations

The equity analyser stage writes its output to `stage-outputs/equity_analysis.json`. The `analysis_hook.py` coordinator incorporates equity results into `handoffs/analysis.json`. The handoff carries: equity_gaps list with parity ratios and gap severity, baseline group identification, skipped dimensions per D-08, and analysis warnings.

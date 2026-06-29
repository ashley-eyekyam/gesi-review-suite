# Small Cell Warning

**Phase:** 3
**Status:** scaffolded; implementation belongs to Phase 3.
**Belongs to:** `internal-skills/gesi-privacy-guard/`

## Purpose

Warn the user and suppress outputs when group counts fall below the suppression threshold, preventing re-identification of individuals in small subgroups.

## When to Activate

When equity-analyser or disagg-checker identifies a subgroup with n < suppression threshold (default: 5) in any disaggregated output intended for external reporting.

## Inputs Expected

- `equity_analysis.json` or `disagg_review.json` with group counts
- Suppression threshold from safety settings (default n = 5)
- Output audience type from `intake.json`

## Outputs Produced

- Suppression decision recorded in `suppression_log.json` for each affected cell
- Suppressed cells in output tables replaced with "[suppressed — n < 5]" label
- User-facing warning explaining which groups were suppressed and why

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/safety/small-cell-warning.md`

This snippet is activated during both the pre-analysis pass (to identify suppression decisions) and the pre-output pass (to verify suppression was applied before output generation).

## Safety Notes

- Small cell suppression is mandatory for external outputs — it cannot be waived by user request
- Complementary suppression must also be checked: suppressing one cell must not allow reverse-calculation of another suppressed cell
- Internal-only outputs may include unsuppressed data but must be clearly marked internal

## Handoff Expectations

Suppression decisions are recorded in `suppression_log.json`. All downstream output scripts must read the suppression log before generating tables.

## TODO (Phase 3)

- [ ] Implement suppression detection via small_cell_suppression.py
- [ ] Implement complementary suppression check via complementary_suppression.py
- [ ] Implement user-facing warning template
- [ ] Implement suppression log writer: record suppressed cell, group, count, and threshold

# Equity Gap Review

**Phase:** 4
**Status:** scaffolded; implementation belongs to Phase 4.
**Belongs to:** `internal-skills/gesi-equity-analyser/`

## Purpose

Present the equity analysis results to the model for interpretation review, verify that all figures match the calculation log, and confirm which gaps meet the magnitude threshold for reporting as findings.

## When to Activate

After `equity_gap.py` and `group_counts.py` have run and produced `equity_analysis.json`, before passing results to the context interpreter.

## Inputs Expected

- `equity_analysis.json` (suppressed group-level counts, parity ratios, gaps)
- `calculation_log.json` (for numeric consistency verification)
- `disagg_review.json` (to confirm only eligible dimensions are included)

## Outputs Produced

- Verified equity gap list: which gaps meet the magnitude threshold for reporting as findings
- Any gaps below threshold noted as patterns (not findings) with appropriate language
- Updated `equity_analysis.json` with finding-eligible vs. pattern-only tags

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/analysis/equity-gap-review.md`

Loaded after equity analysis scripts complete. The model uses this snippet to verify results and tag findings before interpretation.

## Safety Notes

- All numeric figures must match `calculation_log.json` before being tagged as findings
- Suppressed cells must not appear in the gap review — verify suppression log before proceeding

## Handoff Expectations

After equity gap review, findings are tagged in `equity_analysis.json` and passed to the context interpreter. The gap list and suppression status are recorded in the stage handoff.

## TODO (Phase 4)

- [ ] Implement finding-eligible threshold check: minimum parity ratio difference and minimum sample size
- [ ] Implement numeric consistency check: compare equity_analysis.json figures against calculation_log.json
- [ ] Implement pattern vs. finding tagging in equity_analysis.json
- [ ] Wire to equity_gap.py output and analysis_hook.py

# Suppression Check

**Phase:** 7
**Status:** scaffolded; implementation belongs to Phase 7.
**Belongs to:** `internal-skills/gesi-quality-reviewer/`

## Purpose

Verify that all cells suppressed in `suppression_log.json` are correctly masked in all external output files, and that no suppressed value is recoverable through arithmetic from other published values.

## When to Activate

During the QA stage, after all output files are generated, as part of the suppression compliance checks in `qa_runner.py`.

## Inputs Expected

- Generated output files (DOCX, dashboard HTML, PPTX)
- `suppression_log.json` — complete list of suppressed cells
- `equity_analysis.json` — suppressed version (for cross-reference)

## Outputs Produced

- Suppression compliance check result in `qa_result.json`: list of any outputs where a suppressed value appears unmasked
- Hard fail flag if any suppressed value appears in an external output

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/qa/suppression-check.md`

The model uses this snippet to guide the suppression verification in `qa_runner.py`.

## Safety Notes

- An unsuppressed small-cell value in any external output is a hard fail with no override
- Complementary suppression must be re-verified: if a row total and one suppressed cell are both in the output, the other cell is recoverable

## Handoff Expectations

Suppression check results are recorded in `qa_result.json`. Hard fails block output delivery.

## TODO (Phase 7)

- [ ] Implement suppression compliance scan: check each entry in suppression_log.json against output tables
- [ ] Implement complementary suppression re-verification in output context
- [ ] Implement "[suppressed — n < 5]" label presence check in all output tables
- [ ] Wire to qa_runner.py suppression check module

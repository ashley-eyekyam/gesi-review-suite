# Calculation Check

**Phase:** 7
**Status:** scaffolded; implementation belongs to Phase 7.
**Belongs to:** `internal-skills/gesi-quality-reviewer/`

## Purpose

Verify that all numeric figures in findings and report outputs match the deterministic outputs recorded in `calculation_log.json`, ensuring no rounding, copy-paste, or rendering error has introduced inconsistency.

## When to Activate

During the QA stage, after all output files are generated, as part of the numeric consistency checks in `qa_runner.py`.

## Inputs Expected

- Generated output files (DOCX, Markdown, dashboard HTML)
- `calculation_log.json` — deterministic calculation records
- `equity_analysis.json` — source numeric figures

## Outputs Produced

- Calculation consistency check result in `qa_result.json`: list of mismatched figures with expected vs. found values
- Hard fail flag if any figure in an external output does not match the calculation log

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/qa/calculation-check.md`

The model coordinates `qa_runner.py` to extract numeric figures from output text and compare them to the calculation log.

## Safety Notes

- Any numeric figure in an external output that cannot be traced to `calculation_log.json` is a hard fail
- Rounding differences are acceptable only if the rounding rule is documented in the calculation log

## Handoff Expectations

Calculation check results are recorded in `qa_result.json`. Hard fails block output delivery.

## TODO (Phase 7)

- [ ] Implement numeric figure extraction from output text
- [ ] Implement calculation log comparison: match each extracted figure to its calculation_log.json entry
- [ ] Implement rounding tolerance rule: accept ±0.1% rounding if documented
- [ ] Wire to qa_runner.py numeric consistency check module

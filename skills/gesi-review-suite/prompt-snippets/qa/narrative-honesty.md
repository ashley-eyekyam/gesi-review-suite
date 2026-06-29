# Narrative Honesty

**Phase:** 7
**Status:** scaffolded; implementation belongs to Phase 7.
**Belongs to:** `internal-skills/gesi-quality-reviewer/`

## Purpose

Verify that all narrative text in report and deck outputs accurately represents the evidence, does not overstate findings beyond what the data supports, and includes required caveats throughout.

## When to Activate

During the QA stage, after all output files are generated, as part of the narrative honesty checks in `qa_runner.py`.

## Inputs Expected

- Generated output DOCX, PDF, and PPTX files
- `interpretation.json` (authoritative finding source)
- `safe_claim_bank.json` (verified claims)
- `calculation_log.json` (numeric figures reference)

## Outputs Produced

- Narrative honesty check result in `qa_result.json`: list of flagged claims with finding reference and issue description
- Hard fail flag if any strong unsupported claim is found

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/qa/narrative-honesty.md`

The model uses this snippet to guide the narrative review component of the QA process, checking claims against the interpretation.json finding IDs.

## Safety Notes

- Any claim without a finding reference in interpretation.json is a hard fail
- Any claim stronger than the confidence level assigned to the source finding is a hard fail

## Handoff Expectations

Narrative honesty check results are recorded in `qa_result.json`. Hard fails block output delivery.

## TODO (Phase 7)

- [ ] Implement narrative claim extraction from DOCX/PDF text
- [ ] Implement claim-to-finding matching: check each extracted claim references an interpretation.json finding_id
- [ ] Implement confidence level check: flag claims stronger than their source finding's confidence level
- [ ] Wire to qa_runner.py QA check sequence

# Source Check

**Phase:** 7
**Status:** scaffolded; implementation belongs to Phase 7.
**Belongs to:** `internal-skills/gesi-quality-reviewer/`

## Purpose

Verify that all reference citations and standard references used in outputs are correctly attributed and that no reference fragment marked as a starter or pending source validation is cited as an authoritative source.

## When to Activate

During the QA stage, when report outputs include citations to reference fragments from the `references/` library.

## Inputs Expected

- Generated output files (DOCX, Markdown)
- Reference fragments used in the session (from `references/` and asset_loader selection)
- Fragment status field (starter vs. validated)

## Outputs Produced

- Source check result in `qa_result.json`: list of any starter-status fragments cited as authoritative
- Advisory flag for any citation from a fragment with `status: starter`

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/qa/source-check.md`

The model checks that any reference fragment cited in outputs has been validated (not just a Phase 1 starter).

## Safety Notes

- Phase 1 starter fragments must not be cited as authoritative sources in external outputs
- Advisory flag is non-blocking but must appear in the QA summary for the user

## Handoff Expectations

Source check results are recorded in `qa_result.json`. Advisory flags are surfaced to the user before delivery but do not block output.

## TODO (Phase 7)

- [ ] Implement reference fragment status lookup: check fragment status field for all cited references
- [ ] Implement citation extraction from output text
- [ ] Implement advisory flag generation for starter-status citations
- [ ] Wire to qa_runner.py source check module

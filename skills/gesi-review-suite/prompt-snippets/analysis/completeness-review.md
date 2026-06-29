# Completeness Review

**Phase:** 4
**Status:** scaffolded; implementation belongs to Phase 4.
**Belongs to:** `internal-skills/gesi-disagg-checker/`

## Purpose

Present the disaggregation completeness results to the user and confirm how each dimension will be handled in the analysis (report, caveat, defer, or note absence).

## When to Activate

After `disagg_completeness.py` produces completeness scores for all dimensions, before equity analysis begins.

## Inputs Expected

- `disagg_review.json` from disagg_completeness.py (completeness scores per dimension)
- `intake.json` (user-selected dimensions from intake checkbox question)

## Outputs Produced

- User-facing completeness summary: table of dimensions with completeness percentage and proposed handling
- Confirmation of which dimensions will proceed to analysis and which will be noted as gaps

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/analysis/completeness-review.md`

This snippet is always loaded before analysis begins. The user must acknowledge the completeness review before the orchestrator runs equity analysis scripts.

## Safety Notes

- Do not proceed with disaggregated analysis for any dimension below the minimum completeness threshold
- Clearly communicate that absent data is not evidence of absence of inclusion gaps

## Handoff Expectations

After user acknowledgement, the orchestrator proceeds with equity analysis using only the dimensions confirmed as suitable for reporting. Data gaps are recorded in `disagg_review.json` for inclusion in the data limitations note.

## TODO (Phase 4)

- [ ] Implement completeness summary table rendering from disagg_review.json
- [ ] Implement dimension handling proposal: map completeness band to handling label
- [ ] Implement user acknowledgement prompt and response handling
- [ ] Wire to disagg_completeness.py output and analysis_hook.py

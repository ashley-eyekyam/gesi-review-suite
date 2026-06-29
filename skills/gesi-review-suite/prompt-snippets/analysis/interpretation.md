# Interpretation

**Phase:** 5
**Status:** scaffolded; implementation belongs to Phase 5.
**Belongs to:** `internal-skills/gesi-context-interpreter/`

## Purpose

Convert verified equity and intersectional findings into caveated, context-aware narrative findings, checking each claim against safe-language rules and populating the safe claim bank.

## When to Activate

After equity gap review and intersectional review are complete, when the orchestrator moves to the context interpretation stage.

## Inputs Expected

- Tagged `equity_analysis.json` (finding-eligible gaps with sample sizes and parity ratios)
- Tagged `intersection_review.json` (external-safe intersectional findings)
- `intake.json` (programme context, geography, sector)
- Reference fragments from `references/safe-language/` and `references/dimensions/`

## Outputs Produced

- `interpretation.json` with structured findings: safe claim text, evidence basis, confidence level, caveat text, audience tags
- `safe_claim_bank.json` with verified claims for use in outputs

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/analysis/interpretation.md`

The model generates interpretation using safe-language fragments as guardrails. `narrative_claim_checker.py` validates output text.

## Safety Notes

- No causal language without causal evidence
- No stigmatising language or blame assignment
- Every finding must have at least one caveat

## Handoff Expectations

`interpretation.json` and `safe_claim_bank.json` are complete in the workspace. The orchestrator proceeds to action planning and output generation.

## TODO (Phase 5)

- [ ] Implement safe claim generation using safe-claims.md and avoid-stigma.md patterns
- [ ] Implement narrative_claim_checker.py integration: scan generated text for prohibited language
- [ ] Implement confidence level assignment per finding
- [ ] Wire to interpretation_hook.py for pre/post processing

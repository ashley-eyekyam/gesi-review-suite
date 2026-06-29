# Proposal Pack Writer

**Phase:** 6
**Status:** scaffolded; implementation belongs to Phase 6.
**Belongs to:** `internal-skills/gesi-report-builder/`

## Purpose

Produce a proposal evidence and impact inclusion pack from reviewed GESI findings, providing a credible evidence base for programme proposals with safe claims, data limitations, and methodology credibility notes.

## When to Activate

When the review purpose in `intake.json` is `proposal_evidence_pack` or when the user requests a proposal evidence output.

## Inputs Expected

- `safe_claim_bank.json` — verified safe claims
- `interpretation.json` — supporting evidence
- `intake.json` for proposal context and audience

## Outputs Produced

- `proposal_pack.json` — structured proposal pack source model
- Rendered DOCX output using `templates/docx/proposal-evidence-pack.docx`

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/outputs/proposal-pack-writer.md`

The proposal pack focuses on safe claims — evidence statements that are well-supported, appropriately caveated, and safe for external use in funding applications.

## Safety Notes

- Only safe claims from `safe_claim_bank.json` may be used in the proposal pack — do not include findings below the evidence threshold
- All claims must include their evidence basis and confidence level

## Handoff Expectations

`proposal_pack.json` and rendered DOCX are recorded in the stage handoff outputs list.

## TODO (Phase 6)

- [ ] Implement safe claim selection for proposal context: filter by confidence level and external-safe tag
- [ ] Implement project rationale context section using intake programme description
- [ ] Implement data limitations and methodology credibility note sections
- [ ] Wire to render_docx.py with proposal-evidence-pack.docx template

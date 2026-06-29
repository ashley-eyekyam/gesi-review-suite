# Deck Writer

**Phase:** 6
**Status:** scaffolded; implementation belongs to Phase 6.
**Belongs to:** `internal-skills/gesi-deck-builder/`

## Purpose

Produce a structured PPTX presentation from the review findings using the appropriate deck template for the requested audience (client presentation, donor summary, management decision).

## When to Activate

When the user requests a PPTX output in intake, or when the review purpose maps to a presentation-focused workflow (client_presentation_pack).

## Inputs Expected

- `full_review_report.json` or equivalent
- `safety_review.json` (pre-output pass complete)
- `intake.json` for deck type and audience
- PPTX template from `templates/pptx/`

## Outputs Produced

- `deck_manifest.json` — structured deck definition
- Rendered PPTX output in `workspace/<session_id>/outputs/`

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/outputs/deck-writer.md`

The model selects the correct deck structure from `internal-skills/gesi-deck-builder/deck-structures.md` and coordinates render_pptx.py.

## Safety Notes

- Pre-output privacy guard pass must complete before deck rendering
- "Draft for human review" on title slide and in footer of every slide
- No internal-only findings in deck

## Handoff Expectations

`deck_manifest.json` and rendered PPTX are recorded in the stage handoff.

## TODO (Phase 6)

- [ ] Implement deck manifest generation: map report sections to slide content
- [ ] Implement audience-based deck structure selection
- [ ] Implement slide safety check before rendering
- [ ] Wire to render_pptx.py with appropriate template

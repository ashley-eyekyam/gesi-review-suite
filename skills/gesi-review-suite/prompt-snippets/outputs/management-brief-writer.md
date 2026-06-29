# Management Brief Writer

**Phase:** 6
**Status:** scaffolded; implementation belongs to Phase 6.
**Belongs to:** `internal-skills/gesi-report-builder/`

## Purpose

Produce a concise management brief highlighting the key message, top findings, priority recommendations, and required actions for programme management decision-making.

## When to Activate

When the review purpose in `intake.json` is `equity_gap_review` with a management audience, or when the user explicitly requests a management brief output.

## Inputs Expected

- `interpretation.json` — top findings
- `recommendations.json` — priority recommendations
- `intake.json` for audience context

## Outputs Produced

- `management_brief.json` — structured management brief source model
- Rendered DOCX output using `templates/docx/management-brief.docx`

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/outputs/management-brief-writer.md`

The management brief is short — typically 2-4 pages — focusing on decision-relevant findings and immediate actions.

## Safety Notes

- Management briefs are internal documents but may be shared — apply standard suppression rules
- Confidence caveats must be present even in the brief format — do not remove caveats for brevity

## Handoff Expectations

`management_brief.json` and rendered DOCX are recorded in the stage handoff outputs list.

## TODO (Phase 6)

- [ ] Implement management brief section selection: top 3 findings by gap magnitude, top 3 recommendations by urgency
- [ ] Implement data confidence note: include completeness scores for the dimensions cited
- [ ] Implement required actions table: immediate and short-term urgency recommendations
- [ ] Wire to render_docx.py with management-brief.docx template

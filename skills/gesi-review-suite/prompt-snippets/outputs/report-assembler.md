# Report Assembler

**Phase:** 6
**Status:** scaffolded; implementation belongs to Phase 6.
**Belongs to:** `internal-skills/gesi-report-builder/`

## Purpose

Assemble the complete report JSON from all upstream stage outputs and render it to the requested document format using Eyekyam-branded templates.

## When to Activate

After the pre-output privacy guard pass clears, when the orchestrator moves to report rendering for the full GESI review, donor annex, management brief, proposal pack, or data collection improvement note.

## Inputs Expected

- `interpretation.json`, `recommendations.json`, `equity_analysis.json` (suppressed), `intersection_review.json` (external-safe)
- `safety_review.json` (suppression log reference)
- `intake.json` (report type and audience)
- Report type template from `templates/docx/` or `templates/markdown/`

## Outputs Produced

- `full_review_report.json` (or report-type-specific JSON) — master report source model
- Rendered DOCX output in `workspace/<session_id>/outputs/`
- Markdown preview in `workspace/<session_id>/outputs/`

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/outputs/report-assembler.md`

The model selects the correct report structure from `internal-skills/gesi-report-builder/report-structures.md` and coordinates the rendering scripts.

## Safety Notes

- Pre-output privacy guard pass must complete before this snippet is activated
- "Draft for human review" must appear in every rendered output
- Internal-only findings must not appear in any external report output

## Handoff Expectations

Rendered output files are recorded in the stage handoff. The orchestrator proceeds to QA after report assembly.

## TODO (Phase 6)

- [ ] Implement report JSON assembly via report_json_builder.py
- [ ] Implement DOCX rendering via render_docx.py with brand settings
- [ ] Implement Markdown rendering via render_markdown.py
- [ ] Implement PDF rendering via render_pdf.py

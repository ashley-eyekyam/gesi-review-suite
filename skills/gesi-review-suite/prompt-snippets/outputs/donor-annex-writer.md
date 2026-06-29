# Donor Annex Writer

**Phase:** 6
**Status:** scaffolded; implementation belongs to Phase 6.
**Belongs to:** `internal-skills/gesi-report-builder/`

## Purpose

Produce a structured donor inclusion annex containing programme inclusion data, equity findings for donor-required dimensions, safe tables, and data limitations, formatted to align with common donor reporting requirements.

## When to Activate

When the review purpose in `intake.json` is `donor_reporting_inclusion_annex` or when the user explicitly requests a donor annex output alongside another output type.

## Inputs Expected

- `full_review_report.json` or equivalent upstream JSON
- Donor template from intake (if uploaded)
- `intake.json` for donor-specific dimension requirements

## Outputs Produced

- `donor_annex.json` — structured donor annex source model
- Rendered DOCX output using `templates/docx/donor-inclusion-annex.docx`

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/outputs/donor-annex-writer.md`

The model adapts the report JSON to the donor annex structure using `report-structures.md` donor annex section definition.

## Safety Notes

- Donor annexes are external outputs — all suppression rules apply
- Donor-required dimensions that are absent from the data must be explicitly noted rather than omitted silently

## Handoff Expectations

`donor_annex.json` and rendered DOCX are recorded in the stage handoff outputs list.

## TODO (Phase 6)

- [ ] Implement donor annex section mapping from report JSON
- [ ] Implement donor template incorporation if provided in intake
- [ ] Implement absent dimension notation in annex
- [ ] Wire to render_docx.py with donor-inclusion-annex.docx template

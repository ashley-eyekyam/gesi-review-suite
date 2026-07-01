---
name: gesi-report-builder
description: Renders the JSON source model into DOCX and PDF programme reports.
phase: "6"
disable-model-invocation: true
user-invocable: false
---

# GESI Report Builder — Internal Stage Skill

## Purpose

Assembles the structured report JSON from all upstream stage outputs and renders it to DOCX, PDF, and Markdown outputs using Eyekyam-branded templates, applying the required safety notes, method notes, limitations, and human review checklist.

## Stage

Report rendering — runs after privacy guard (pre-output pass) clears the output for generation, using all upstream stage outputs as source material.

## Inputs Expected

- `handoffs/interpretation.json` — findings and safe claims (Phase 5 handoff)
- `recommendations.json` — structured recommendations
- `equity_analysis.json` — quantitative findings (suppressed version)
- `intersection_review.json` — intersectional findings (external-safe tagged)
- `safety_review.json` — suppression log reference, safety notes
- `intake.json` — audience type, report format requested, donor template if provided
- `brand/custom-brand.yaml` — optional workspace brand override (org_name, logo_path, palette)

## Outputs Produced

- `workspace/<session_id>/stage-outputs/full_review_report.json` — master report source model
- `workspace/<session_id>/outputs/<report_title>.docx` — branded DOCX output
- `workspace/<session_id>/outputs/<report_title>.pdf` — rendered PDF (direct ReportLab)
- `workspace/<session_id>/outputs/<report_title>.md` — Markdown preview
- `workspace/<session_id>/stage-outputs/output_metadata.json` — output manifest
- `workspace/<session_id>/stage-outputs/suppression_log.json` — full suppression record
- `workspace/<session_id>/outputs/safe_tables_annex.md` — suppressed table set for external use

## Safety Requirements

- MUST apply privacy guard pre-output pass before writing any output file
- Draft marking is a universal rule — see `../../references/safe-language/global-invariants.md` (rule 1); every output document must include the "Draft for human review" marking.
- MUST include data limitations note and human review checklist in every report
- MUST NOT include any finding tagged internal-only in external report outputs
- MUST NOT render blocked findings in any output
- MUST preserve suppression labels (privacy, small group size, internal review only, insufficient data, sensitive intersection) in all rendered tables

## Implementation Workflow

When the orchestrator delegates report building to this stage, execute the following deterministic workflow:

### 1. Check Interpretation Handoff

Read `handoffs/interpretation.json` from the workspace. Block if absent or if `status` is `blocked`. The interpretation stage must have completed and produced findings with visibility tags before report assembly begins.

### 2. Load Brand Configuration

Call `brand_loader.load_brand(workspace_path)` to get the merged brand dict. This returns the package `brand/brand.yaml` values with any workspace `brand/custom-brand.yaml` overrides applied for `org_name`, `org_short_name`, `logo_path`, `primary_colour`, `secondary_colour`, and `accent_colour`. Non-overrideable fields (heading_font, body_font, table_font, chart_style) always come from the package.

### 3. Build Unified Report JSON

Call `report_json_builder.build_report_json(workspace_path, report_type)` to assemble the unified JSON source model. This script:

- Reads all stage handoffs (interpretation, analysis, intersection, safety, intake)
- Applies the visibility filter based on `report_type` (external-facing outputs → only `external-safe` findings; internal outputs → `external-safe` + `internal-only`; `blocked` findings never included)
- Assembles sections: executive summary, findings, recommendations, data limitations, safe claims bank, human review checklist, output metadata
- Returns a schema-valid unified model

### 4. Validate the Report JSON

Call `report_json_builder.validate_report_json(report_json)` to validate against `schemas/full_review_report.schema.json`. Halt with a schema error if validation fails — do not proceed to rendering with an invalid model.

### 5. Write Unified Model to Workspace

Write the validated report JSON to `workspace/<session_id>/stage-outputs/full_review_report.json`. This file is the single source of truth consumed by all renderers (DOCX, PDF, Markdown, PPTX, Dashboard).

### 6. Render DOCX

Call `render_docx.render(report_json, template_path=None, output_path)` to produce `workspace/<session_id>/outputs/<report_title>.docx`. The DOCX renderer builds the document programmatically from the report JSON using python-docx — no pre-existing template file required. Applies A4 page size (21.0 × 29.7 cm), 2.0 cm margins, Eyekyam branding from `brand_loader`, risk-coloured tables, cover page with primary colour fill, draft banner, and "Draft for human review" in running header and footer.

### 7. Render PDF

Call `render_pdf.render(report_json, output_path)` to produce `workspace/<session_id>/outputs/<report_title>.pdf`. The PDF renderer uses direct ReportLab from the same report JSON (D-01). Content parity with DOCX, not pixel parity. Applies Eyekyam branding with cover page, teal header bar, deep-teal footer, page numbers, and draft marker on every page.

### 8. Render Markdown

Call `render_markdown.render(report_json, output_path)` to produce `workspace/<session_id>/outputs/<report_title>.md`. The Markdown renderer generates a lightweight plain-text preview following the `MARKDOWN_SECTION_ORDER` from the renderer stub. Suitable for quick review and text-based workflows.

### 9. Run Output Safety Checks

Call `output_hook.py --workspace-path <workspace_path> --output-type report` before considering the stage complete. The output hook verifies: (1) "Draft for human review" marker present in all rendered outputs, (2) suppression markers intact in all tables, (3) no blocked finding content visible, (4) all caveats preserved, (5) human review checklist present.

### 10. Write Output Handoff

Call `handoff_store.write_handoff("output", result, workspace_path)` to persist the stage handoff at `handoffs/output.json`. The handoff includes: `handoff_metadata.stage` set to `"report_build"`, list of all rendered output files, report type, and any warnings.

## Loading Notes

Uses `scripts/report_json_builder.py` to assemble the master report JSON, then `scripts/render_docx.py`, `scripts/render_pdf.py`, and `scripts/render_markdown.py` for rendering. Uses `scripts/brand_loader.py` for brand configuration with workspace override support.

## Handoff Contract

When report building completes, `handoffs/output.json` must contain:

- `handoff_metadata.stage`: `"report_build"`
- `outputs_created`: list of all rendered output files
- `report_type`: the report type identifier
- `warnings`: any suppression notes, review requirements carried into output

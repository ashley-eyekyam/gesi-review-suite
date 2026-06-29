# Render Rules

**Status: scaffolded; implementation belongs to Phase 6.**

This file defines the rendering rules applied when converting the report JSON source model to DOCX, PDF, and Markdown outputs. When fully implemented, these rules specify how each JSON field maps to a document element (heading, paragraph, table, callout box), how Eyekyam brand settings from `brand/brand.yaml` are applied to each element type, and how safety markers (Draft for human review, suppression notes, review checklists) are inserted at the correct positions.

## TODO (Phase 6)

- [ ] Define JSON-to-DOCX mapping rules: heading levels, paragraph styles, table formatting, callout box styles — each mapped to the correct python-docx style name in the branded template
- [ ] Define brand application rules: apply primary_colour, heading_font, body_font from `brand/brand.yaml` to all elements; insert Eyekyam logo on cover page using logo_path from `brand/org-card.yaml`
- [ ] Define safety marker insertion rules: "Draft for human review" must appear on the cover page and in the document footer; suppression note must appear before any table with suppressed cells; human review checklist must appear as the final section
- [ ] Define PDF rendering rules: how the DOCX is converted to PDF (tool to use, quality settings, page size A4 from brand settings)
- [ ] Define Markdown rendering rules: how JSON sections map to Markdown headings and tables; how safety markers are represented in Markdown (bold callout blocks)

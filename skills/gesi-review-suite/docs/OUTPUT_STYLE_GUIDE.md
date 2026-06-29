# GESI Review Suite — Output Style Guide

**Version:** 1.0.0
**Prepared by:** Eyekyam Risk Resolutions
**Audience:** developer
**Diataxis type:** reference

---

This reference specifies the format, structure, and style requirements for all output types produced by the GESI Review Suite. All outputs must comply with these specifications. The output style is designed for the development sector context: UK English, evidence-based language, suppression-aware, and suitable for donor submission after human review.

---

## Common Requirements (All Outputs)

All GESI Review Suite outputs — regardless of format — must meet the following requirements:

- **"Draft for human review" marker present** on the cover page, in the header, and in the footer of every output file. The marker must not be removed before human review is complete.
- **Eyekyam Risk Resolutions branding** applied to all formatted outputs (DOCX, PDF, PPTX). The brand logo and name appear on the cover page and in headers.
- **UK English** throughout all copy, headings, and labels.
- **Suppression labels visible** wherever a cell has been suppressed. Suppressed cells never show a raw count — they show the suppression label in plain text.
- **Caveats and limitations section** present in every output. The section documents suppression events, data quality issues, completeness scores, and any findings flagged for specialist review.
- **Source references** present in all outputs. Each finding references the source data field or indicator that supports it.
- **No CDN assets** in any output. HTML dashboard contains no external CDN links. All CSS, JavaScript, and fonts are embedded inline or use web-safe fallbacks.
- **No personal identifiers** in any client-safe output. PII patterns are absent from all rendered text.

---

## DOCX Report

**Format:** A4 page size. Microsoft Word compatible (.docx) generated via python-docx.

**Cover page structure:**
- Eyekyam Risk Resolutions logo (top centre or top right)
- Document title (H1 style)
- Subtitle: "Draft for human review" in a prominent notice box
- Session ID
- Date (ISO 8601 format)
- Organisation name (from intake)
- Donor name (from intake, if applicable)

**Header and footer:**
- Header: organisation name left, document title right
- Footer: "Draft for human review — [organisation] — [date]" centre, page number right

**Heading hierarchy:**
- H1: document title (cover page title only)
- H2: major sections (Findings, Limitations, Annexes, etc.)
- H3: subsections within major sections

**Tables:**
- Analysis results in formatted tables with clear column headers
- Suppression label shown in italic text within the cell
- Table footnotes for suppressed cells referencing the suppression policy

**Annexes:**
- Raw count tables in a separate annex section
- Each annex table preceded by a note explaining the suppression policy

**Final review checklist:**
- The final review checklist produced by the QA stage is appended to the DOCX as the last pages

---

## PDF Report

**Format:** A4 page size. Generated directly via ReportLab (not converted from DOCX).

**Cover page:** Same structure as DOCX cover page. ReportLab-drawn elements include logo, title, draft notice, session ID, date, organisation, and donor.

**Structure:** Same as DOCX — findings, limitations, annexes, final checklist.

**Text escaping:** All dynamic text (finding values, participant counts, suppression labels) is passed through `rl_escape()` before rendering to prevent ReportLab special-character errors. No unescaped user data appears in the PDF.

**Table layout:** ReportLab Table objects with alternating row shading, clear headers, and footnote references.

**Header and footer:** Same as DOCX — running header with organisation and title, footer with draft notice and page number.

---

## Markdown Report

**Format:** Flat Markdown structure suitable for version control.

**Header:** First line is `"# [Title] — Draft for human review"`. The "Draft for human review" phrase must appear on the first line.

**Structure:**
```
# [Title] — Draft for human review

## Findings

## Limitations and Caveats

## Suppression Log

## Annex: Raw Counts
```

**Suppression labels:** Plain text suppression labels appear in parentheses: `(suppressed — group size below threshold)`. No numeric values for suppressed cells.

**Tables:** Standard Markdown pipe tables. Footnotes at the bottom of the table for suppressed cells.

**No embedded images:** The Markdown report contains text only. Charts and diagrams are not embedded — reference the HTML dashboard or DOCX for visual outputs.

---

## PPTX Deck

**Format:** Microsoft PowerPoint compatible (.pptx) generated via python-pptx.

**Slide types:**
- **Title slide:** Eyekyam Risk Resolutions logo, document title, "Draft for human review" notice, date
- **Agenda slide:** Overview of what the deck covers
- **Section slides:** One slide per analysis dimension (attendance, completion, leadership, etc.)
- **Summary slide:** Key findings summary with caveats

**Table shapes only:** Per Phase 6 design decision, PPTX uses `Table` shapes only. No `add_chart()` calls — charts are not embedded in the PPTX.

**Speaker notes:** Every slide includes speaker notes with additional context, caveats, and the suppression notice where applicable.

**Draft footer:** Every slide footer includes "Draft for human review" text.

**Suppression labels:** In table cells where a value has been suppressed, the cell text reads the suppression label. No numbers appear for suppressed cells.

---

## HTML Dashboard

**Format:** Standalone offline HTML file. No server required. No internet connection required.

**External dependencies:** None. No CDN links. No external fonts. Chart.js 4.4.7 embedded inline as a complete JavaScript module. All CSS and JavaScript embedded in the single HTML file.

**Client-safe filter:** Before embedding data into the dashboard, the output hook applies the client-safe filter. Internal-only findings and restricted field values are excluded from `DASHBOARD_DATA`. The dashboard never receives data it should not show.

**Panels:**
- Filter panel: disaggregation dimension filters (sex, age group, disability status, location)
- Chart area: bar charts for each disaggregation dimension
- Data table: counts, percentages, and parity indicators with suppression labels
- Methods panel: analytical approach, suppression threshold (n<5), data quality notes
- Caveats panel: suppression events, completeness scores, specialist review flags
- Safety panel: internal-only findings that must not appear in external outputs

**Print mode:** CSS print stylesheet produces a print-ready layout. No special JavaScript required — standard browser Print works.

**Presentation mode:** A toggle hides the filter panel and maximises the chart area for screen display.

---

## JSON Source Model

All output types are built from a single JSON source model: `full_review_report.schema.json`. Every renderer (DOCX, PDF, Markdown, HTML, PPTX) is a pure consumer of this JSON — it never performs analysis or invents facts.

**Schema:** `full_review_report.schema.json` is the canonical schema for the report JSON.

**Key fields per output section:**

| Section | Key Fields | Renderers Using |
|---------|-----------|----------------|
| session metadata | session_id, intake, created_at | all |
| safety review | pii_findings[], suppression_policy, restricted_fields | all |
| disaggregation | dimension, group_counts[], completeness_score | dashboard, docx |
| equity analysis | parity_ratios[], gap_indicators[], calculation_log | docx, markdown, pptx |
| findings | finding text, evidence_strength, visibility, caveats[] | all |
| claims | claim text, evidence_refs, strength | docx, markdown |
| recommendations | recommendation text, urgency, type | docx, markdown |
| limitations | limitation text, affected_dimensions[] | docx, markdown |
| suppression log | suppressed_cells[], reason, complementary_applied | docx, markdown, dashboard |

---

*Prepared by Eyekyam Risk Resolutions. Draft for human review.*

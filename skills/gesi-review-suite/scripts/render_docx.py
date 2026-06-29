"""scripts/render_docx.py — Render a GESI report JSON model into a branded DOCX document.

Status: Phase 6 implementation — programmatic DOCX building from report JSON per D-12.
No pre-existing template files required.

Reads a report JSON model (from report_json_builder.py) and builds a branded DOCX
document using python-docx with Eyekyam branding, draft marker in body and running
header, risk-coloured tables with text labels, and SVG logo fallback.
"""

import argparse
import datetime
import json
import pathlib
import sys
import uuid
from typing import Any

# Allow import of sibling scripts from the scripts/ directory
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import brand_loader
import yaml
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEFAULT_TEMPLATE_DIR = "templates/docx"

# Retain for backward compatibility with CLI arg parsing; programmatic render
# path (D-12) does not use this.
TEMPLATE_MAP = {
    "full_gesi_review": "full-gesi-review.docx",
    "donor_inclusion_annex": "donor-inclusion-annex.docx",
    "management_brief": "management-brief.docx",
    "proposal_evidence_pack": "proposal-evidence-pack.docx",
    "data_collection_improvement_note": "data-collection-improvement-note.docx",
}

# Five Phase 3 suppression labels → human-readable display strings
SUPPRESSION_DISPLAY: dict[str, str] = {
    "privacy": "Suppressed: privacy",
    "small group size": "Suppressed: small group size",
    "internal review only": "Suppressed: internal review only (internal reports only)",
    "insufficient data": "Suppressed: insufficient data",
    "sensitive intersection": "Suppressed: sensitive intersection",
}

# A4 dimensions and margins
_PAGE_WIDTH_CM = 21.0
_PAGE_HEIGHT_CM = 29.7
_MARGIN_CM = 2.0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _brand_rgb(hex_colour: str) -> RGBColor:
    """Convert a hex colour string (with or without leading '#') to an
    RGBColor suitable for python-docx.

    python-docx's ``RGBColor.from_string()`` requires a 6-character hex string
    WITHOUT the leading ``#``, unlike Jinja2/CSS.  This helper enforces that.
    """
    cleaned = hex_colour.lstrip("#")
    return RGBColor.from_string(cleaned)


def _render_cell_value(cell_data: Any) -> str:
    """Return a display string for a table cell, applying suppression label
    propagation if the cell carries a suppression marker.

    Plain values (int, float, str) are returned as their string form.
    Dict values with ``suppressed=True`` are rendered using
    ``SUPPRESSION_DISPLAY``.
    """
    if isinstance(cell_data, dict):
        if cell_data.get("suppressed"):
            label = cell_data.get("suppression_label", "privacy")
            return SUPPRESSION_DISPLAY.get(label, "Suppressed")
        return str(cell_data.get("value", ""))
    return str(cell_data)


# ---------------------------------------------------------------------------
# Section helpers (called by render())
# ---------------------------------------------------------------------------


def _add_header(doc: Document, report_title: str, brand: dict) -> None:
    """Add a running header to every section in *doc*.

    The header text includes the draft-marker string so it appears on all
    pages, not just page 1.  Writes to ``section.header.paragraphs`` (not
    ``doc.paragraphs``) per the Pitfall 7 fix.
    """
    header_text = (
        f"GESI Review Suite \u2014 {report_title} | Draft for human review"
    )
    primary_rgb = _brand_rgb(brand.get("primary_colour", "#0F766E"))
    for section in doc.sections:
        section.header.is_linked_to_previous = False
        header = section.header
        # Clear any existing header paragraphs
        for p in header.paragraphs:
            p.clear()
        # Write the header text
        if header.paragraphs:
            para = header.paragraphs[0]
        else:
            para = header.add_paragraph()
        run = para.add_run(header_text)
        run.font.size = Pt(8)
        run.font.color.rgb = primary_rgb


def _add_footer(doc: Document, brand: dict, org_name: str) -> None:
    """Add a branded footer with page number to every section.

    Footer format: "Prepared by {org_name}. Draft for human review."
    followed by current page / total pages using OxmlElement field codes.
    """
    footer_text = (
        f"Prepared by {org_name}. Draft for human review."
    )
    secondary_rgb = _brand_rgb(brand.get("secondary_colour", "#164E63"))

    for section in doc.sections:
        section.footer.is_linked_to_previous = False
        footer = section.footer
        for p in footer.paragraphs:
            p.clear()
        if footer.paragraphs:
            para = footer.paragraphs[0]
        else:
            para = footer.add_paragraph()

        # Footer text
        text_run = para.add_run(footer_text)
        text_run.font.size = Pt(8)
        text_run.font.color.rgb = secondary_rgb
        text_run.font.italic = True

        # Page number field using OxmlElement pattern
        para2 = footer.add_paragraph()
        para2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run_page = para2.add_run("Page ")
        run_page.font.size = Pt(8)
        run_page.font.color.rgb = secondary_rgb

        # w:fldChar BEGIN
        fld_begin = OxmlElement("w:fldChar")
        fld_begin.set(qn("w:fldCharType"), "begin")
        run_page2 = para2.add_run()
        run_page2._r.append(fld_begin)

        # w:instrText PAGE
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = " PAGE "
        run_page3 = para2.add_run()
        run_page3._r.append(instr)

        # w:fldChar END
        fld_end = OxmlElement("w:fldChar")
        fld_end.set(qn("w:fldCharType"), "end")
        run_page4 = para2.add_run()
        run_page4._r.append(fld_end)

        run_page5 = para2.add_run(" of ")
        run_page5.font.size = Pt(8)
        run_page5.font.color.rgb = secondary_rgb

        # w:fldChar BEGIN for NUMPAGES
        fld_begin2 = OxmlElement("w:fldChar")
        fld_begin2.set(qn("w:fldCharType"), "begin")
        run_np1 = para2.add_run()
        run_np1._r.append(fld_begin2)

        instr2 = OxmlElement("w:instrText")
        instr2.set(qn("xml:space"), "preserve")
        instr2.text = " NUMPAGES "
        run_np2 = para2.add_run()
        run_np2._r.append(instr2)

        fld_end2 = OxmlElement("w:fldChar")
        fld_end2.set(qn("w:fldCharType"), "end")
        run_np3 = para2.add_run()
        run_np3._r.append(fld_end2)


def _add_cover_page(doc: Document, report_json: dict, brand: dict) -> None:
    """Add a branded cover page with primary-colour hero table and title.

    The logo area is handled per Pitfall 1: SVG logos cannot be embedded by
    python-docx, so ``org_name`` text is used as a substitute.
    PNG/JPG logos are embedded directly via ``doc.add_picture()``.
    """
    title = report_json.get("output_metadata", {}).get("title", "GESI Review")
    subtitle = (
        report_json.get("programme_context", {}).get("project_name", "")
        or "Gender Equality and Social Inclusion Review"
    )
    org_name = brand.get("org_name", "Eyekyam Risk Resolutions")
    org_short = brand.get("org_short_name", "Eyekyam")
    primary_rgb = _brand_rgb(brand.get("primary_colour", "#0F766E"))
    cover_fill = _brand_rgb(brand.get("primary_colour", "#0F766E"))

    # --- Hero table (1×1 cell with teal background) ---
    table = doc.add_table(rows=1, cols=1)
    table.autofit = True
    cell = table.cell(0, 0)

    # Apply background fill to the cell
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), brand.get("primary_colour", "#0F766E").lstrip("#"))
    shading.set(qn("w:val"), "clear")
    cell._tc.get_or_add_tcPr().append(shading)

    # Clear default paragraph in cell
    cell.paragraphs[0].clear()

    # Logo area — SVG fallback per Pitfall 1
    logo_path = brand.get("logo_path", "")
    logo_added = False
    if logo_path:
        logo_p = pathlib.Path(logo_path)
        if not logo_p.is_absolute():
            # Resolve relative to the package root (scripts/..)
            pkg_root = pathlib.Path(__file__).resolve().parents[1]
            logo_p = pkg_root / logo_path
        if logo_p.exists():
            ext = logo_p.suffix.lower()
            if ext in (".png", ".jpg", ".jpeg", ".gif", ".tiff", ".bmp"):
                try:
                    logo_para = cell.add_paragraph()
                    logo_run = logo_para.add_run()
                    logo_run.add_picture(str(logo_p), width=Cm(3))
                    logo_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    logo_added = True
                except Exception:
                    pass  # Fall through to text substitute

    if not logo_added:
        # Write org name text as logo substitute
        org_para = cell.add_paragraph()
        org_run = org_para.add_run(org_short or org_name)
        org_run.font.size = Pt(18)
        org_run.font.color.rgb = _brand_rgb("#FFFFFF")
        org_run.bold = True
        org_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Title
    title_para = cell.add_paragraph()
    title_run = title_para.add_run(title)
    title_run.font.size = Pt(26)
    title_run.font.color.rgb = _brand_rgb("#FFFFFF")
    title_run.bold = True
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Subtitle
    sub_para = cell.add_paragraph()
    sub_run = sub_para.add_run(subtitle)
    sub_run.font.size = Pt(14)
    sub_run.font.color.rgb = _brand_rgb("#FFFFFF")
    sub_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Report metadata
    meta_para = cell.add_paragraph()
    meta_text = (
        f"Report ID: {report_json.get('report_id', 'N/A')}  |  "
        f"Generated: {report_json.get('generated_at', 'N/A')}"
    )
    meta_run = meta_para.add_run(meta_text)
    meta_run.font.size = Pt(9)
    meta_run.font.color.rgb = _brand_rgb("#FFFFFF")
    meta_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Page break after cover
    doc.add_page_break()


def _add_draft_banner(doc: Document, brand: dict) -> None:
    """Add a prominent 'DRAFT FOR HUMAN REVIEW' banner on page 1 body."""
    primary_rgb = _brand_rgb(brand.get("primary_colour", "#0F766E"))
    para = doc.add_paragraph()
    run = para.add_run("DRAFT FOR HUMAN REVIEW \u2014 NOT FOR DISTRIBUTION")
    run.bold = True
    run.font.size = Pt(14)
    run.font.color.rgb = primary_rgb
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    # Space after banner
    doc.add_paragraph()


def _add_section_findings(
    doc: Document, findings: list[dict], brand: dict
) -> None:
    """Render the Findings section.

    For each finding: a heading with finding ID and dimension, narrative body,
    and a 2-column evidence/caveats table. Severity cells are risk-coloured
    AND include text labels per OUT-11 (no colour-only meaning).
    """
    if not findings:
        return

    doc.add_heading("Findings", level=1)

    for finding in findings:
        fid = finding.get("finding_id", "F-???")
        dimension = finding.get("dimension", "Unknown")
        severity = finding.get("severity", "none")
        narrative = finding.get("narrative_text", "")

        # Finding heading
        doc.add_heading(f"{fid}: {dimension}", level=2)

        # Narrative body
        if narrative:
            doc.add_paragraph(narrative)

        # Evidence / Caveats table (2 columns)
        evidence_rows = finding.get("evidence_sources", [])
        caveats = finding.get("caveats", [])

        if evidence_rows or caveats:
            table = doc.add_table(rows=1, cols=3)
            table.style = "Light Shading Accent 1"
            # Header row
            hdr = table.rows[0]
            hdr.cells[0].text = "Severity"
            hdr.cells[1].text = "Evidence"
            hdr.cells[2].text = "Caveats"

            # Severity cell — apply risk colour + text label
            risk_map = {
                "severe": ("Severe gap", "#DC2626"),
                "moderate": ("Moderate gap", "#F59E0B"),
                "marginal": ("Marginal gap", "#84CC16"),
                "none": ("No gap", "#0F766E"),
            }
            severity_label, severity_hex = risk_map.get(
                severity, ("Unknown", "#4B5563")
            )
            row = table.add_row()
            sev_cell = row.cells[0]
            sev_cell.text = severity_label
            for para_obj in sev_cell.paragraphs:
                for run_obj in para_obj.runs:
                    run_obj.font.color.rgb = _brand_rgb(severity_hex)
                    run_obj.bold = True

            # Evidence cell
            row.cells[1].text = (
                "; ".join(str(ev) for ev in evidence_rows)
                if evidence_rows
                else "\u2014"
            )

            # Caveats cell
            row.cells[2].text = (
                "; ".join(str(cv) for cv in caveats)
                if caveats
                else "\u2014"
            )

        # Render suppressed data cells if present (independent of evidence/caveats)
        suppressed_cells = finding.get("suppressed_cells", [])
        if suppressed_cells:
            sup_table = doc.add_table(rows=1, cols=2)
            sup_table.style = "Light Shading Accent 1"
            sup_hdr = sup_table.rows[0]
            sup_hdr.cells[0].text = "Data Point"
            sup_hdr.cells[1].text = "Status"

            for sc in suppressed_cells:
                sc_row = sup_table.add_row()
                sc_row.cells[0].text = sc.get("description", "")
                sc_row.cells[1].text = _render_cell_value(
                    sc.get("cell", {})
                )
                # Italic for suppressed cells
                for p_obj in sc_row.cells[1].paragraphs:
                    for r_obj in p_obj.runs:
                        r_obj.font.italic = True

        doc.add_paragraph()  # spacing


def _add_section_recommendations(
    doc: Document, recommendations: list[dict], brand: dict
) -> None:
    """Render the Recommendations section as a table.

    Columns: Action, Urgency, Responsible, Evidence Basis.
    """
    if not recommendations:
        return

    doc.add_heading("Recommendations", level=1)

    table = doc.add_table(rows=1, cols=4)
    table.style = "Light Shading Accent 1"
    hdr = table.rows[0]
    hdr.cells[0].text = "Action"
    hdr.cells[1].text = "Urgency"
    hdr.cells[2].text = "Responsible"
    hdr.cells[3].text = "Evidence Basis"

    for rec in recommendations:
        row = table.add_row()
        row.cells[0].text = rec.get("action", "")
        row.cells[1].text = rec.get("urgency", "")
        row.cells[2].text = rec.get("responsible", "\u2014")
        row.cells[3].text = rec.get("evidence_basis", "\u2014")

    doc.add_paragraph()


def _add_human_review_checklist(
    doc: Document, checklist: list[str]
) -> None:
    """Render the Human Review Checklist as a bulleted list.

    Always included as the final section, even if the list is empty
    (a heading is still rendered).
    """
    doc.add_heading("Human Review Checklist", level=1)
    if checklist:
        for item in checklist:
            doc.add_paragraph(item, style="List Bullet")
    else:
        doc.add_paragraph(
            "No checklist items provided. Ensure a qualified reviewer "
            "verifies all findings before finalisation.",
            style="List Bullet",
        )
    doc.add_paragraph()


def _add_data_limitations(
    doc: Document, limitations: list[str]
) -> None:
    """Render the Data Limitations section as a numbered list."""
    if not limitations:
        return

    doc.add_heading("Data Limitations", level=1)
    for item in limitations:
        doc.add_paragraph(item, style="List Number")
    doc.add_paragraph()


# ---------------------------------------------------------------------------
# Main render function
# ---------------------------------------------------------------------------


def render(
    report_json: dict,
    template_path: str | None,
    output_path: str,
) -> str:
    """Render a GESI report JSON model into a branded DOCX document.

    Per D-12: no pre-existing template file is required.  *template_path* is
    accepted for backward compatibility with the stub CLI but is ignored in
    the programmatic render path.  When *template_path* is ``None``, a
    complete programmatic DOCX is constructed.

    Args:
        report_json: Schema-valid report dict from
            ``report_json_builder.build_report_json()``.
        template_path: Ignored in the D-12 programmatic path (kept for
            backward compatibility).
        output_path: Path to write the rendered DOCX file.

    Returns:
        Absolute path string of the written DOCX file.
    """
    # ------------------------------------------------------------------
    # 1. Load brand configuration (D-07, D-08, D-09)
    # ------------------------------------------------------------------
    workspace_path = report_json.get("output_metadata", {}).get("workspace_path")
    brand = brand_loader.load_brand(workspace_path)

    # ------------------------------------------------------------------
    # 2. Create document and set A4 page size with 2 cm margins
    # ------------------------------------------------------------------
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(_PAGE_WIDTH_CM)
    section.page_height = Cm(_PAGE_HEIGHT_CM)
    section.left_margin = Cm(_MARGIN_CM)
    section.right_margin = Cm(_MARGIN_CM)
    section.top_margin = Cm(_MARGIN_CM)
    section.bottom_margin = Cm(_MARGIN_CM)

    # ------------------------------------------------------------------
    # 3. Header and footer (draft marker on all pages — Pitfall 7)
    # ------------------------------------------------------------------
    report_title = report_json.get("output_metadata", {}).get(
        "title", "GESI Review"
    )
    org_name = brand.get("org_name", "Eyekyam Risk Resolutions")
    _add_header(doc, report_title, brand)
    _add_footer(doc, brand, org_name)

    # ------------------------------------------------------------------
    # 4. Cover page
    # ------------------------------------------------------------------
    _add_cover_page(doc, report_json, brand)

    # ------------------------------------------------------------------
    # 5. Draft banner (page 1 body)
    # ------------------------------------------------------------------
    _add_draft_banner(doc, brand)

    # ------------------------------------------------------------------
    # 6. Executive summary
    # ------------------------------------------------------------------
    exec_summary = report_json.get("executive_summary")
    if exec_summary:
        doc.add_heading("Executive Summary", level=1)
        doc.add_paragraph(exec_summary)
        doc.add_paragraph()

    # ------------------------------------------------------------------
    # 7. Section-agnostic rendering (D-04) — only render sections that
    #    are non-empty in report_json.
    # ------------------------------------------------------------------
    # Findings
    findings = report_json.get("findings", [])
    if findings:
        _add_section_findings(doc, findings, brand)

    # Recommendations
    recommendations = report_json.get("recommendations", [])
    if recommendations:
        _add_section_recommendations(doc, recommendations, brand)

    # Safe claims bank
    safe_claims = report_json.get("safe_claims_bank", [])
    if safe_claims:
        doc.add_heading("Safe Claims Bank", level=1)
        for claim in safe_claims:
            claim_text = claim.get("claim_text") or claim.get("claim", "")
            if claim_text:
                doc.add_paragraph(claim_text, style="List Bullet")
        doc.add_paragraph()

    # Data limitations
    data_limitations = report_json.get("data_limitations", [])
    if data_limitations:
        _add_data_limitations(doc, data_limitations)

    # Action matrix
    action_matrix = report_json.get("action_matrix", [])
    if action_matrix:
        doc.add_heading("Action Matrix", level=1)
        for action_item in action_matrix:
            action_text = action_item.get("summary") or action_item.get("action", "")
            if action_text:
                doc.add_paragraph(action_text, style="List Bullet")
        doc.add_paragraph()

    # ------------------------------------------------------------------
    # 8. Human review checklist (always included)
    # ------------------------------------------------------------------
    checklist = report_json.get("human_review_checklist", [])
    _add_human_review_checklist(doc, checklist)

    # ------------------------------------------------------------------
    # 9. Save
    # ------------------------------------------------------------------
    doc.save(output_path)
    return str(pathlib.Path(output_path).resolve())


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Render a GESI report JSON model into a branded DOCX document.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python render_docx.py --report report.json "
            "--template templates/docx/full-gesi-review.docx --output report.docx\n"
            "  python render_docx.py --report report.json "
            "--report-type donor_inclusion_annex --output annex.docx\n"
            "  python render_docx.py --report report.json "
            "--template '' --output report.docx\n"
        ),
    )
    parser.add_argument(
        "--report", required=True,
        help="Path to report JSON file from report_json_builder.py",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--template",
        help="Path to the DOCX template file (optional for D-12 programmatic path; "
             "set to empty string '' to use programmatic mode)",
    )
    group.add_argument(
        "--report-type", dest="report_type",
        choices=list(TEMPLATE_MAP.keys()),
        help="Report type (auto-selects template from templates/docx/)",
    )
    parser.add_argument(
        "--output", required=True,
        help="Output path for the rendered DOCX file",
    )

    args = parser.parse_args()

    # Resolve template path for backward compatibility
    if args.report_type:
        template_path = f"{DEFAULT_TEMPLATE_DIR}/{TEMPLATE_MAP[args.report_type]}"
        if not pathlib.Path(template_path).exists():
            print(
                f"Warning: template path '{template_path}' not found. "
                f"Using programmatic D-12 render path.",
                file=sys.stderr,
            )
            template_path = None
    elif args.template:
        template_path = args.template if args.template != "" else None
    else:
        template_path = None

    # Load report JSON
    try:
        with open(args.report, encoding="utf-8") as fh:
            report_json = json.load(fh)
    except (json.JSONDecodeError, OSError) as exc:
        print(f"Error loading report JSON: {exc}", file=sys.stderr)
        sys.exit(1)

    output_path = render(report_json, template_path, args.output)
    print(f"DOCX rendered to {output_path}")


if __name__ == "__main__":
    main()

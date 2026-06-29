"""scripts/render_pdf.py — Render a GESI report JSON model into a branded PDF document.

Status: Phase 6 implementation — direct ReportLab PDF from report JSON per D-01.
No LibreOffice or DOCX conversion path.

Renders a report JSON model into a valid A4 PDF using reportlab platypus flowables
and SimpleDocTemplate.  Every page carries "Draft for human review" via canvas
callbacks.  All user-generated text is passed through rl_escape() to prevent
ReportLab XMLSyntaxError crashes on ampersand and angle bracket characters.
"""

import argparse
import html as html_lib
import json
import pathlib
import sys
from typing import Any, Optional

# Allow import of sibling scripts from the scripts/ directory
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import brand_loader
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Five Phase 3 suppression labels → human-readable display strings
SUPPRESSION_DISPLAY: dict[str, str] = {
    "privacy": "Suppressed: privacy",
    "small group size": "Suppressed: small group size",
    "internal review only": "Suppressed: internal review only (internal reports only)",
    "insufficient data": "Suppressed: insufficient data",
    "sensitive intersection": "Suppressed: sensitive intersection",
}

# A4 margins in cm
_MARGIN_CM = 2.0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def rl_escape(text: str) -> str:
    """Escape HTML metacharacters for safe use in ReportLab Paragraph().

    ReportLab's Paragraph renderer parses its text argument as XML.
    Unescaped ``&``, ``<``, and ``>`` cause XMLSyntaxError crashes.
    This wrapper applies ``html.escape(…, quote=False)`` so that
    programme names ("Care & Save"), comparison text ("Q1 > Q2"),
    and angle brackets in finding narrative do not crash the renderer.

    Args:
        text: Any plain-text string that will be passed to Paragraph().

    Returns:
        XML-safe string with ``&`` → ``&amp;``, ``<`` → ``&lt;``,
        ``>`` → ``&gt;`` (quotes left unchanged).
    """
    return html_lib.escape(str(text), quote=False)


def _render_cell_value_pdf(cell_data: Any) -> str:
    """Return a display string for a table cell, applying suppression label
    propagation if the cell carries a suppression marker.

    Plain values (int, float, str) are returned as their string form.
    Dict values with ``suppressed=True`` are rendered using
    ``SUPPRESSION_DISPLAY``.  The returned string is rl_escape()'d
    so it is safe for embedding in ``Paragraph()`` calls.

    Args:
        cell_data: A plain value or a dict with optional ``suppressed``
            and ``suppression_label`` keys.

    Returns:
        An XML-safe display string.
    """
    if isinstance(cell_data, dict):
        if cell_data.get("suppressed"):
            label = cell_data.get("suppression_label", "privacy")
            raw = SUPPRESSION_DISPLAY.get(label, "Suppressed")
            return rl_escape(raw)
        return rl_escape(str(cell_data.get("value", "")))
    return rl_escape(str(cell_data))


def _build_styles(brand: dict) -> dict[str, ParagraphStyle]:
    """Build a dict of named ParagraphStyle objects from brand palette.

    Uses ``getSampleStyleSheet()`` as a base, then creates custom styles
    keyed by name: ``DraftMarker``, ``H1``, ``H2``, ``Body``, ``Caveat``.

    Args:
        brand: Resolved brand configuration dict (from brand_loader).

    Returns:
        Dict mapping style name (str) → ParagraphStyle instance.
    """
    base_styles = getSampleStyleSheet()
    primary = colors.HexColor(brand.get("primary_colour", "#0F766E"))
    secondary = colors.HexColor(brand.get("secondary_colour", "#164E63"))
    neutral_mid_hex = brand.get("neutral_mid", "#4B5563")
    neutral_mid = colors.HexColor(neutral_mid_hex)

    styles: dict[str, ParagraphStyle] = {}

    styles["DraftMarker"] = ParagraphStyle(
        "DraftMarker",
        parent=base_styles["Normal"],
        fontSize=14,
        textColor=primary,
        alignment=TA_CENTER,
        fontName="Helvetica-Bold",
        spaceAfter=12,
    )

    styles["H1"] = ParagraphStyle(
        "H1",
        parent=base_styles["Heading1"],
        fontSize=18,
        textColor=primary,
        fontName="Helvetica-Bold",
        spaceAfter=12,
    )

    styles["H2"] = ParagraphStyle(
        "H2",
        parent=base_styles["Heading2"],
        fontSize=14,
        textColor=secondary,
        fontName="Helvetica-Bold",
        spaceAfter=8,
    )

    styles["Body"] = ParagraphStyle(
        "Body",
        parent=base_styles["Normal"],
        fontSize=11,
        alignment=TA_JUSTIFY,
        fontName="Helvetica",
        spaceAfter=6,
    )

    styles["Caveat"] = ParagraphStyle(
        "Caveat",
        parent=base_styles["Normal"],
        fontSize=10,
        textColor=neutral_mid,
        fontName="Helvetica-Oblique",
        spaceAfter=4,
    )

    return styles


# ---------------------------------------------------------------------------
# Page callback — draft marker on every page
# ---------------------------------------------------------------------------


def _page_header_footer(canvas: Any, doc: SimpleDocTemplate, brand: dict) -> None:
    """Per-page callback that draws "Draft for human review" in the PDF
    text layer on every page.

    Uses ``canvas.saveState()`` / ``canvas.restoreState()`` so the
    drawing does not interfere with other Platypus content.  The draft
    marker is centred at the top of each page.

    Args:
        canvas: ReportLab canvas object.
        doc: The SimpleDocTemplate instance (unused but required by
            the callback signature).
        brand: Resolved brand configuration dict.
    """
    canvas.saveState()
    primary_hex = brand.get("primary_colour", "#0F766E").lstrip("#")
    # canvas.setFillColor expects an RGB tuple, not HexColor
    r = int(primary_hex[0:2], 16) / 255.0
    g = int(primary_hex[2:4], 16) / 255.0
    b = int(primary_hex[4:6], 16) / 255.0
    canvas.setFillColorRGB(r, g, b)
    canvas.setFont("Helvetica", 8)
    page_width = A4[0]
    top_y = A4[1] - 1.0 * cm  # 1 cm from top edge
    canvas.drawCentredString(page_width / 2, top_y, "Draft for human review")

    # Page number at bottom centre
    canvas.setFillColorRGB(0.3, 0.3, 0.3)
    canvas.setFont("Helvetica", 8)
    canvas.drawCentredString(page_width / 2, 1.0 * cm, f"Page {canvas.getPageNumber()}")
    canvas.restoreState()


# ---------------------------------------------------------------------------
# Section builders (appending to story list)
# ---------------------------------------------------------------------------


def _add_cover_page(
    story: list,
    report_json: dict,
    brand: dict,
    styles: dict[str, ParagraphStyle],
) -> None:
    """Append a branded cover page to the Platypus *story*.

    The cover includes:
    - A draft banner paragraph
    - A spacer
    - The programme / report title
    - A subtitle (report type formatted)
    - The generation timestamp
    - A page break

    For logos: if ``logo_path`` points to an SVG file, the org_name is
    rendered as text in the primary colour (ReportLab cannot embed SVG).
    PNG / JPG logos are embedded via ``reportlab.platypus.Image`` only
    if the file exists.

    Args:
        story: Platypus story list to append to.
        report_json: Validated report JSON dict.
        brand: Resolved brand configuration dict.
        styles: Dict of ParagraphStyle objects from _build_styles().
    """
    title = report_json.get("output_metadata", {}).get("title", "GESI Review")
    programme_name = (
        report_json.get("programme_context", {}).get("project_name", "")
        or "Gender Equality and Social Inclusion Review"
    )
    report_type = report_json.get("report_type", "full_gesi_review")
    generated_at = report_json.get("generated_at", "")
    org_name = brand.get("org_name", "Eyekyam Risk Resolutions")
    primary = colors.HexColor(brand.get("primary_colour", "#0F766E"))

    # Draft banner
    story.append(
        Paragraph(
            "DRAFT FOR HUMAN REVIEW — NOT FOR DISTRIBUTION",
            styles["DraftMarker"],
        )
    )
    story.append(Spacer(1, 2 * cm))

    # Logo area — SVG fallback per Pitfall 1
    logo_path = brand.get("logo_path", "")
    logo_added = False
    if logo_path:
        logo_p = pathlib.Path(logo_path)
        if not logo_p.is_absolute():
            pkg_root = pathlib.Path(__file__).resolve().parents[1]
            logo_p = pkg_root / logo_path
        if logo_p.exists():
            ext = logo_p.suffix.lower()
            if ext in (".png", ".jpg", ".jpeg", ".gif"):
                try:
                    from reportlab.platypus import Image
                    img = Image(str(logo_p), width=3 * cm, height=3 * cm)
                    # Wrap in a single-cell table for centring
                    img_table = Table([[img]], colWidths=[A4[0] - 4 * cm])
                    img_table.setStyle(
                        TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")])
                    )
                    story.append(img_table)
                    logo_added = True
                except Exception:
                    pass  # Fall through to text substitute

    if not logo_added:
        # Render org_name as text substitute for logo
        logo_style = ParagraphStyle(
            "LogoText",
            parent=styles["Body"],
            fontSize=18,
            textColor=primary,
            alignment=TA_CENTER,
            fontName="Helvetica-Bold",
            spaceAfter=12,
        )
        story.append(Paragraph(rl_escape(org_name), logo_style))

    story.append(Spacer(1, 1 * cm))

    # Title
    title_style = ParagraphStyle(
        "CoverTitle",
        parent=styles["H1"],
        fontSize=24,
        alignment=TA_CENTER,
        spaceAfter=6,
    )
    story.append(Paragraph(rl_escape(title), title_style))

    # Programme name / subtitle
    subtitle_style = ParagraphStyle(
        "CoverSubtitle",
        parent=styles["Body"],
        fontSize=14,
        textColor=primary,
        alignment=TA_CENTER,
        spaceAfter=12,
    )
    story.append(Paragraph(rl_escape(programme_name), subtitle_style))

    # Report type badge
    report_type_label = report_type.replace("_", " ").title()
    type_style = ParagraphStyle(
        "CoverType",
        parent=styles["Body"],
        fontSize=12,
        textColor=colors.HexColor(brand.get("secondary_colour", "#164E63")),
        alignment=TA_CENTER,
        spaceAfter=6,
    )
    story.append(Paragraph(f"Report Type: {rl_escape(report_type_label)}", type_style))

    # Generated at
    if generated_at:
        meta_style = ParagraphStyle(
            "CoverMeta",
            parent=styles["Caveat"],
            alignment=TA_CENTER,
            fontSize=9,
        )
        story.append(
            Paragraph(f"Generated: {rl_escape(generated_at)}", meta_style)
        )

    story.append(PageBreak())


def _add_section_findings(
    story: list,
    findings: list[dict],
    brand: dict,
    styles: dict[str, ParagraphStyle],
) -> None:
    """Append the Findings section to the Platypus *story*.

    For each finding: an H2 heading (finding_id + dimension), the
    narrative body (rl_escape'd), and optionally a 2-column caveats
    table with severity colour-coding.  Severity cells include
    text labels per OUT-11 (no colour-only meaning).

    Suppressed data cells, when present in ``suppressed_cells``, are
    rendered in a separate table using _render_cell_value_pdf().

    Args:
        story: Platypus story list to append to.
        findings: List of finding dicts from report JSON.
        brand: Resolved brand configuration dict.
        styles: Dict of ParagraphStyle objects.
    """
    if not findings:
        return

    story.append(Paragraph("Findings", styles["H1"]))

    risk_map: dict[str, tuple[str, str]] = {
        "severe": ("Severe gap", "#DC2626"),
        "moderate": ("Moderate gap", "#F59E0B"),
        "marginal": ("Marginal gap", "#84CC16"),
        "none": ("No gap", "#0F766E"),
    }

    for finding in findings:
        fid = finding.get("finding_id", "F-???")
        dimension = finding.get("dimension", "Unknown")
        severity = finding.get("severity", "none")
        narrative = finding.get("narrative_text", "")

        # Finding heading
        story.append(
            Paragraph(
                rl_escape(f"{fid}: {dimension}"),
                styles["H2"],
            )
        )

        # Narrative body
        if narrative:
            story.append(Paragraph(rl_escape(narrative), styles["Body"]))

        # Evidence / Caveats table
        evidence_rows = finding.get("evidence_sources", [])
        caveats = finding.get("caveats", [])

        if evidence_rows or caveats:
            severity_label, severity_hex = risk_map.get(
                severity, ("Unknown", "#4B5563")
            )
            table_data = [["Severity", "Evidence", "Caveats"]]

            ev_str = (
                rl_escape("; ".join(str(ev) for ev in evidence_rows))
                if evidence_rows
                else "\u2014"
            )
            cv_str = (
                rl_escape("; ".join(str(cv) for cv in caveats))
                if caveats
                else "\u2014"
            )
            table_data.append([severity_label, ev_str, cv_str])

            col_widths = [3.5 * cm, 7.0 * cm, 5.5 * cm]
            t = Table(table_data, colWidths=col_widths, repeatRows=1)
            t.setStyle(
                TableStyle(
                    [
                        # Header row
                        (
                            "BACKGROUND",
                            (0, 0),
                            (-1, 0),
                            colors.HexColor(brand.get("primary_colour", "#0F766E")),
                        ),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                        ("FONTSIZE", (0, 0), (-1, -1), 10),
                        # Severity cell — risk colour background
                        (
                            "BACKGROUND",
                            (0, 1),
                            (0, 1),
                            colors.HexColor(severity_hex),
                        ),
                        ("TEXTCOLOR", (0, 1), (0, 1), colors.white),
                        ("FONTNAME", (0, 1), (0, 1), "Helvetica-Bold"),
                        # Grid
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ]
                )
            )
            story.append(t)
            story.append(Spacer(1, 0.3 * cm))

        # Suppressed data cells
        suppressed_cells = finding.get("suppressed_cells", [])
        if suppressed_cells:
            sup_data = [["Data Point", "Status"]]
            for sc in suppressed_cells:
                sup_data.append([
                    rl_escape(sc.get("description", "")),
                    _render_cell_value_pdf(sc.get("cell", {})),
                ])
            sup_col_widths = [8 * cm, 8 * cm]
            sup_table = Table(sup_data, colWidths=sup_col_widths, repeatRows=1)
            sup_table.setStyle(
                TableStyle(
                    [
                        (
                            "BACKGROUND",
                            (0, 0),
                            (-1, 0),
                            colors.HexColor(brand.get("primary_colour", "#0F766E")),
                        ),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                        ("FONTSIZE", (0, 0), (-1, -1), 10),
                        # Suppressed rows in italic
                        ("FONTNAME", (1, 1), (1, -1), "Helvetica-Oblique"),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ]
                )
            )
            story.append(sup_table)
            story.append(Spacer(1, 0.3 * cm))

        story.append(Spacer(1, 0.3 * cm))


def _add_section_recommendations(
    story: list,
    recommendations: list[dict],
    styles: dict[str, ParagraphStyle],
) -> None:
    """Append the Recommendations section as a table.

    Columns: Action, Urgency, Evidence Basis.

    Args:
        story: Platypus story list to append to.
        recommendations: List of recommendation dicts.
        styles: Dict of ParagraphStyle objects.
    """
    if not recommendations:
        return

    story.append(Paragraph("Recommendations", styles["H1"]))

    table_data = [["Action", "Urgency", "Evidence Basis"]]
    for rec in recommendations:
        action = rec.get("action", "")
        urgency = rec.get("urgency", "")
        evidence = rec.get("evidence_basis", "\u2014")
        table_data.append([
            Paragraph(rl_escape(action), styles["Body"]),
            Paragraph(rl_escape(urgency), styles["Body"]),
            Paragraph(rl_escape(str(evidence)), styles["Body"]),
        ])

    col_widths = [8 * cm, 3 * cm, 5 * cm]
    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#0F766E"),
                ),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(t)
    story.append(Spacer(1, 0.3 * cm))


def _add_human_review_checklist(
    story: list,
    checklist: list[str],
    styles: dict[str, ParagraphStyle],
) -> None:
    """Append the Human Review Checklist as the final section.

    Always includes the heading, even when the checklist is empty
    (in which case a "(no items)" body is rendered).

    Args:
        story: Platypus story list to append to.
        checklist: List of checklist item strings.
        styles: Dict of ParagraphStyle objects.
    """
    story.append(Paragraph("Human Review Checklist", styles["H1"]))

    if checklist:
        for item in checklist:
            checkbox = f"[ ] {rl_escape(item)}"
            story.append(Paragraph(checkbox, styles["Body"]))
    else:
        story.append(
            Paragraph(
                "(no items) Ensure a qualified reviewer verifies all findings "
                "before finalisation.",
                styles["Body"],
            )
        )
    story.append(Spacer(1, 0.3 * cm))


# ---------------------------------------------------------------------------
# Main render function
# ---------------------------------------------------------------------------


def render(report_json: dict, output_path: str) -> str:
    """Render a GESI report JSON model into a branded PDF document via
    ReportLab direct rendering (D-01).

    No LibreOffice or DOCX conversion is performed.  The PDF uses A4
    page size with 2 cm margins, the Eyekyam brand palette, and the
    "Draft for human review" marker on every page.

    Args:
        report_json: Schema-valid report dict from
            ``report_json_builder.build_report_json()``.
        output_path: Path to write the rendered PDF file.

    Returns:
        Absolute path string of the written PDF file.
    """
    # ------------------------------------------------------------------
    # 1. Load brand configuration (D-07, D-08, D-09)
    # ------------------------------------------------------------------
    workspace_path = report_json.get("output_metadata", {}).get("workspace_path")
    brand = brand_loader.load_brand(workspace_path)

    # ------------------------------------------------------------------
    # 2. Create SimpleDocTemplate with A4 and 2 cm margins
    # ------------------------------------------------------------------
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=_MARGIN_CM * cm,
        rightMargin=_MARGIN_CM * cm,
        topMargin=_MARGIN_CM * cm,
        bottomMargin=_MARGIN_CM * cm,
    )

    # ------------------------------------------------------------------
    # 3. Build styles
    # ------------------------------------------------------------------
    styles = _build_styles(brand)

    # ------------------------------------------------------------------
    # 4. Build story (content list)
    # ------------------------------------------------------------------
    story: list = []

    # Cover page
    _add_cover_page(story, report_json, brand, styles)

    # Draft banner (redundant with per-page callback but explicit for
    # text-layer extraction)
    story.append(
        Paragraph(
            "DRAFT FOR HUMAN REVIEW — NOT FOR DISTRIBUTION",
            styles["DraftMarker"],
        )
    )
    story.append(Spacer(1, 0.5 * cm))

    # Executive summary
    exec_summary = report_json.get("executive_summary")
    if exec_summary:
        story.append(Paragraph("Executive Summary", styles["H1"]))
        story.append(Paragraph(rl_escape(exec_summary), styles["Body"]))
        story.append(Spacer(1, 0.3 * cm))

    # Findings
    findings = report_json.get("findings", [])
    if findings:
        _add_section_findings(story, findings, brand, styles)

    # Recommendations
    recommendations = report_json.get("recommendations", [])
    if recommendations:
        _add_section_recommendations(story, recommendations, styles)

    # Safe claims bank
    safe_claims = report_json.get("safe_claims_bank", [])
    if safe_claims:
        story.append(Paragraph("Safe Claims Bank", styles["H1"]))
        for claim in safe_claims:
            claim_text = claim.get("claim_text") or claim.get("claim", "")
            if claim_text:
                story.append(
                    Paragraph(f"\u2022 {rl_escape(claim_text)}", styles["Body"])
                )
        story.append(Spacer(1, 0.3 * cm))

    # Data limitations
    data_limitations = report_json.get("data_limitations", [])
    if data_limitations:
        story.append(Paragraph("Data Limitations", styles["H1"]))
        for item in data_limitations:
            story.append(Paragraph(rl_escape(item), styles["Body"]))
        story.append(Spacer(1, 0.3 * cm))

    # Action matrix
    action_matrix = report_json.get("action_matrix", [])
    if action_matrix:
        story.append(Paragraph("Action Matrix", styles["H1"]))
        for action_item in action_matrix:
            action_text = action_item.get("summary") or action_item.get("action", "")
            if action_text:
                story.append(
                    Paragraph(f"\u2022 {rl_escape(action_text)}", styles["Body"])
                )
        story.append(Spacer(1, 0.3 * cm))

    # Human review checklist (always included)
    checklist = report_json.get("human_review_checklist", [])
    _add_human_review_checklist(story, checklist, styles)

    # ------------------------------------------------------------------
    # 5. Build PDF with per-page callbacks for draft marker
    # ------------------------------------------------------------------
    doc.build(
        story,
        onFirstPage=lambda c, d: _page_header_footer(c, d, brand),
        onLaterPages=lambda c, d: _page_header_footer(c, d, brand),
    )

    return str(pathlib.Path(output_path).resolve())


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Render a GESI report JSON model into a branded PDF document.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python render_pdf.py --report report.json --output report.pdf\n"
        ),
    )
    parser.add_argument(
        "--report", required=True,
        help="Path to report JSON from report_json_builder.py",
    )
    parser.add_argument(
        "--output", required=True,
        help="Output path for the rendered PDF file",
    )
    parser.add_argument(
        "--workspace", default=None,
        help="Optional workspace path (overrides output_metadata.workspace_path)",
    )

    args = parser.parse_args()

    # Load report JSON
    try:
        with open(args.report, encoding="utf-8") as fh:
            report_json = json.load(fh)
    except (json.JSONDecodeError, OSError) as exc:
        print(f"Error loading report JSON: {exc}", file=sys.stderr)
        sys.exit(1)

    # Override workspace path if provided via CLI
    if args.workspace:
        report_json.setdefault("output_metadata", {})
        report_json["output_metadata"]["workspace_path"] = args.workspace

    output_path = render(report_json, args.output)
    print(f"PDF rendered to {output_path}")


if __name__ == "__main__":
    main()

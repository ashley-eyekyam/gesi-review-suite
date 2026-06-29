"""scripts/render_pptx.py — Render a GESI deck JSON model into a branded PPTX presentation.

Status: Phase 6 implementation — programmatic PPTX building from report JSON.
No pre-existing template PPTX files required.

Reads a deck/report JSON model and builds a branded PPTX presentation using
python-pptx with Eyekyam branding, draft-marker footer on every slide,
speaker notes on data slides, and chart data as branded tables (never using
python-pptx chart XML objects).
"""

import argparse
import json
import pathlib
import sys
from typing import Any

# Allow import of sibling scripts from the scripts/ directory
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import brand_loader
from pptx import Presentation
from pptx.dml.color import RGBColor as PPTXColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEFAULT_TEMPLATE_DIR = "templates/pptx"

TEMPLATE_MAP = {
    "client_presentation": "gesi-client-presentation.pptx",
    "donor_summary_deck": "donor-summary-deck.pptx",
    "management_decision_deck": "management-decision-deck.pptx",
}

# Five Phase 3 suppression labels -> human-readable display strings
SUPPRESSION_DISPLAY: dict[str, str] = {
    "privacy": "Suppressed: privacy",
    "small group size": "Suppressed: small group size",
    "internal review only": "Suppressed: internal review only (internal reports only)",
    "insufficient data": "Suppressed: insufficient data",
    "sensitive intersection": "Suppressed: sensitive intersection",
}

# Slide dimensions (standard 16:9)
_SLIDE_WIDTH_EMU = 9144000
_SLIDE_HEIGHT_EMU = 5143500


# ---------------------------------------------------------------------------
# Deck slide plans — ordered list of slide descriptors per deck type.
# Each descriptor: title (str), content_key (str matching key in report_json)
# ---------------------------------------------------------------------------

DECK_SLIDE_PLANS: dict[str, list[dict[str, str]]] = {
    "client_presentation": [
        {"title": "GESI Review — Client Presentation", "content_key": "title_slide"},
        {"title": "Executive Summary", "content_key": "executive_summary"},
        {"title": "Reach and Access Findings", "content_key": "findings"},
        {"title": "Equity Gap Summary", "content_key": "equity_gaps"},
        {"title": "Recommendations", "content_key": "recommendations"},
        {"title": "Draft Sign-Off", "content_key": "sign_off"},
    ],
    "donor_summary_deck": [
        {"title": "GESI Inclusion Annex — Donor Summary", "content_key": "title_slide"},
        {"title": "Programme Context", "content_key": "programme_context"},
        {"title": "Reach", "content_key": "findings"},
        {"title": "Equity Gaps", "content_key": "equity_gaps"},
        {"title": "Disaggregation Completeness", "content_key": "disaggregation_completeness"},
        {"title": "Recommendations", "content_key": "recommendations"},
        {"title": "Action Matrix", "content_key": "action_matrix"},
        {"title": "Draft Sign-Off", "content_key": "sign_off"},
    ],
    "management_decision_deck": [
        {"title": "GESI Management Brief", "content_key": "title_slide"},
        {"title": "Key Findings", "content_key": "findings"},
        {"title": "Priority Gaps", "content_key": "equity_gaps"},
        {"title": "Recommended Actions", "content_key": "recommendations"},
        {"title": "Draft Sign-Off", "content_key": "sign_off"},
    ],
}

# Report type -> deck type mapping (render_pptx reads report_type from
# the unified report JSON, selecting the appropriate deck plan)
_REPORT_TYPE_TO_DECK = {
    "full_gesi_review": "client_presentation",
    "donor_inclusion_annex": "donor_summary_deck",
    "management_brief": "management_decision_deck",
    # Fallback
    "proposal_evidence_pack": "client_presentation",
    "data_collection_improvement_note": "client_presentation",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _pptx_colour(hex_colour: str) -> PPTXColor:
    """Convert a hex colour string (with or without leading '#') to a
    PPTXColor suitable for python-pptx.

    python-pptx's ``PPTXColor.from_string()`` requires a 6-character hex
    string WITHOUT the leading ``#``.  This helper enforces that.
    """
    cleaned = hex_colour.lstrip("#")
    return PPTXColor.from_string(cleaned)


def _render_suppressed_cell(cell_data: Any) -> str:
    """Return a display string for a data cell, applying suppression label
    propagation if the cell carries a suppression marker.

    Plain values are returned as their string form.
    Dict values with ``suppressed=True`` are rendered using
    ``SUPPRESSION_DISPLAY``.
    """
    if isinstance(cell_data, dict):
        if cell_data.get("suppressed"):
            label = cell_data.get("suppression_label", "privacy")
            return SUPPRESSION_DISPLAY.get(label, "Suppressed")
        return str(cell_data.get("value", ""))
    return str(cell_data)


def _add_draft_footer(slide, prs: Presentation, brand: dict) -> None:
    """Add a 'DRAFT FOR HUMAN REVIEW' textbox at the bottom of *slide*.

    The draft marker is rendered as a **textbox** (not a native PPTX footer)
    per the plan's design requirement.  This ensures it is always visible
    regardless of slide layout.
    """
    left = Inches(0.5)
    top = prs.slide_height - Inches(0.4)
    width = prs.slide_width - Inches(1.0)
    height = Inches(0.3)

    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    para = tf.paragraphs[0]
    run = para.add_run()
    run.text = "DRAFT FOR HUMAN REVIEW"
    run.font.size = Pt(8)
    run.font.bold = True
    primary = brand.get("primary_colour", "#0F766E")
    run.font.color.rgb = _pptx_colour(primary)


def _set_slide_notes(slide, notes_text: str) -> None:
    """Write speaker notes onto *slide*'s notes_slide.notes_text_frame.

    Used on every data slide.  The plan requires non-empty notes on all
    data slides.
    """
    notes_slide = slide.notes_slide
    notes_tf = notes_slide.notes_text_frame
    notes_tf.text = notes_text


def _add_data_table_slide(
    prs: Presentation,
    title: str,
    data_rows: list[list[Any]],
    headers: list[str],
    brand: dict,
    notes: str,
) -> None:
    """Create a slide with a branded Table shape (no chart XML objects).

    This is the **only** way chart/summary data appears in PPTX.  Per
    OUT-05 and the anti-pattern guidance in 06-RESEARCH.md, python-pptx
    chart objects (``shapes.add_chart()``) MUST NOT be used — they can
    embed unsafe raw data in the PPTX XML.

    The table is placed below the title with alternating row fills and
    suppression labels applied to data cells.
    """
    blank_layout = prs.slide_layouts[5]  # blank layout
    slide = prs.slides.add_slide(blank_layout)

    # --- Title textbox ---
    title_left = Inches(0.5)
    title_top = Inches(0.3)
    title_width = prs.slide_width - Inches(1.0)
    title_height = Inches(0.8)
    title_box = slide.shapes.add_textbox(title_left, title_top, title_width, title_height)
    title_tf = title_box.text_frame
    title_tf.word_wrap = True
    title_para = title_tf.paragraphs[0]
    title_run = title_para.add_run()
    title_run.text = title
    title_run.font.size = Pt(28)
    title_run.font.bold = True
    primary = brand.get("primary_colour", "#0F766E")
    title_run.font.color.rgb = _pptx_colour(primary)

    # --- Table ---
    rows_needed = len(data_rows) + 1  # +1 for header row
    cols_needed = len(headers) if headers else 1

    table_left = Inches(0.5)
    table_top = Inches(1.5)
    table_width = prs.slide_width - Inches(1.0)
    table_height = Inches(3.0)

    shape = slide.shapes.add_table(
        rows_needed, cols_needed, table_left, table_top, table_width, table_height
    )
    table = shape.table

    # Header row fill
    header_fill = _pptx_colour(primary)
    for col_idx, header_text in enumerate(headers):
        cell = table.cell(0, col_idx)
        cell.text = header_text
        for para in cell.text_frame.paragraphs:
            for run in para.runs:
                run.font.size = Pt(14)
                run.font.bold = True
                run.font.color.rgb = _pptx_colour("#FFFFFF")
        _set_cell_fill(cell, brand.get("primary_colour", "#0F766E"))

    # Data rows with alternating fills
    alt_fill_colour = brand.get("neutral_light", "#F3F4F6")
    for row_idx, row_data in enumerate(data_rows):
        table_row_idx = row_idx + 1
        for col_idx, cell_data in enumerate(row_data):
            if col_idx < cols_needed:
                cell = table.cell(table_row_idx, col_idx)
                cell.text = _render_suppressed_cell(cell_data)
                for para in cell.text_frame.paragraphs:
                    for run in para.runs:
                        run.font.size = Pt(12)
                if row_idx % 2 == 1:
                    _set_cell_fill(cell, alt_fill_colour)

    # Draft footer + speaker notes
    _add_draft_footer(slide, prs, brand)
    _set_slide_notes(slide, notes)


def _set_cell_fill(cell, hex_colour: str) -> None:
    """Apply a solid background fill to a table cell."""
    from pptx.oxml.ns import qn
    from pptx.oxml import parse_xml

    fill_element = parse_xml(
        f'<a:solidFill xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        f'  <a:srgbClr val="{hex_colour.lstrip("#")}"/>'
        f"</a:solidFill>"
    )
    cell._tc.get_or_add_tcPr().append(fill_element)


def _add_text_slide(
    prs: Presentation,
    title: str,
    content_text: str,
    brand: dict,
    notes: str,
) -> None:
    """Create a text-content slide (title + body) with draft footer and notes."""
    layout = prs.slide_layouts[1]  # title and content
    slide = prs.slides.add_slide(layout)

    # Title
    if slide.shapes.title:
        slide.shapes.title.text = title

    # Body content (use the content placeholder if available, else add a textbox)
    body_shape = None
    for shape in slide.placeholders:
        if shape.placeholder_format.idx == 1:
            body_shape = shape
            break
    if body_shape is None:
        for shape in slide.shapes:
            if shape.has_text_frame and shape != slide.shapes.title:
                body_shape = shape
                break

    if body_shape is not None and body_shape.has_text_frame:
        tf = body_shape.text_frame
        tf.clear()
        para = tf.paragraphs[0]
        run = para.add_run()
        run.text = content_text
        run.font.size = Pt(18)
        run.font.color.rgb = _pptx_colour(brand.get("neutral_dark", "#111827"))
    else:
        # Fallback: add a simple textbox
        left = Inches(0.5)
        top = Inches(1.5)
        width = prs.slide_width - Inches(1.0)
        height = Inches(3.0)
        txBox = slide.shapes.add_textbox(left, top, width, height)
        tf = txBox.text_frame
        tf.word_wrap = True
        para = tf.paragraphs[0]
        run = para.add_run()
        run.text = content_text
        run.font.size = Pt(18)

    _add_draft_footer(slide, prs, brand)
    _set_slide_notes(slide, notes)


def _build_slide_notes(slide_descriptor: dict) -> str:
    """Generate speaker notes text for a slide based on its content type.

    Notes summarise what the presenter should convey for each slide.
    """
    content_key = slide_descriptor.get("content_key", "")
    title = slide_descriptor.get("title", "")

    notes_templates = {
        "title_slide": (
            "This presentation is a draft for human review and not for "
            "distribution. Introduce the GESI review scope, the programme "
            "context, and the key questions being addressed."
        ),
        "executive_summary": (
            "Summarise the main findings at a high level. Focus on the "
            "most important equity gaps and recommended actions. Keep this "
            "slide brief — details follow in subsequent slides."
        ),
        "programme_context": (
            "Provide background on the programme: sector, location, target "
            "beneficiaries, and the data sources used. Note any limitations "
            "relevant to the donor."
        ),
        "findings": (
            "Present the key findings from the GESI review. Highlight the "
            "most significant patterns in reach, participation, and outcomes "
            "across different population groups. Note where data is strong "
            "and where it is limited."
        ),
        "equity_gaps": (
            "Walk through the equity gap analysis. For each gap, note the "
            "severity, the affected groups, and the evidence basis. "
            "Distinguish between statistically clear gaps and those where "
            "data limitations prevent firm conclusions."
        ),
        "disaggregation_completeness": (
            "Show the completeness of disaggregated data across the required "
            "dimensions. Highlight any dimensions where data coverage is "
            "below 80% and explain the implications for the analysis."
        ),
        "recommendations": (
            "Present the practical recommendations derived from the findings. "
            "Group by urgency and responsible role. Emphasise that these are "
            "draft recommendations for discussion."
        ),
        "action_matrix": (
            "The action matrix maps recommendations to specific actions, "
            "responsible parties, timelines, and monitoring indicators. "
            "Use this slide to facilitate a practical discussion about "
            "next steps."
        ),
        "sign_off": (
            "This is the final slide. Remind the audience that this is a "
            "draft for human review. Outline the next steps: internal "
            "review, specialist review where required, and finalisation."
        ),
    }

    return notes_templates.get(
        content_key,
        f"Draft for human review. {title}. Review the data, findings, and "
        f"recommendations before finalising.",
    )


# ---------------------------------------------------------------------------
# Main render function
# ---------------------------------------------------------------------------


def render(deck_json: dict, template_path: str, output_path: str) -> str:
    """Render a GESI deck/report JSON model into a branded PPTX presentation.

    Per the plan: no pre-existing template PPTX files are required.
    *template_path* is accepted for backward compatibility with the stub
    CLI but is ignored in the programmatic render path.  When
    *template_path* is ``None``, a complete programmatic PPTX is built.

    Args:
        deck_json: Schema-valid report dict from
            ``report_json_builder.build_report_json()``.
        template_path: Ignored in the programmatic path (kept for backward
            compatibility).
        output_path: Path to write the rendered PPTX file.

    Returns:
        Absolute path string of the written PPTX file.
    """
    # ------------------------------------------------------------------
    # 1. Load brand configuration
    # ------------------------------------------------------------------
    workspace_path = deck_json.get("output_metadata", {}).get("workspace_path")
    brand = brand_loader.load_brand(workspace_path)

    # ------------------------------------------------------------------
    # 2. Determine deck type from report_type
    # ------------------------------------------------------------------
    report_type = deck_json.get("report_type") or deck_json.get("deck_type", "full_gesi_review")
    deck_type = _REPORT_TYPE_TO_DECK.get(report_type, "client_presentation")
    slide_plan = DECK_SLIDE_PLANS.get(deck_type, DECK_SLIDE_PLANS["client_presentation"])

    # ------------------------------------------------------------------
    # 3. Create presentation with 16:9 dimensions
    # ------------------------------------------------------------------
    prs = Presentation()
    prs.slide_width = Emu(_SLIDE_WIDTH_EMU)
    prs.slide_height = Emu(_SLIDE_HEIGHT_EMU)

    # ------------------------------------------------------------------
    # 4. Build slides from the deck plan
    # ------------------------------------------------------------------
    # Data keys that should be rendered as table slides
    _TABLE_CONTENT_KEYS = {
        "findings", "equity_gaps", "recommendations",
        "action_matrix", "disaggregation_completeness",
    }

    for slide_descriptor in slide_plan:
        title = slide_descriptor.get("title", "")
        content_key = slide_descriptor.get("content_key", "")
        notes = _build_slide_notes(slide_descriptor)

        if content_key in _TABLE_CONTENT_KEYS:
            # Render as a data table slide
            section_data = deck_json.get(content_key)
            if isinstance(section_data, list) and section_data:
                # Try to extract table rows from the section data
                data_rows, headers = _extract_table_data(content_key, section_data)
                _add_data_table_slide(prs, title, data_rows, headers, brand, notes)
            else:
                # Fallback: render as text slide with summary
                summary_text = _format_section_summary(content_key, section_data)
                _add_text_slide(prs, title, summary_text, brand, notes)
        else:
            # Render as a text-content slide
            section_data = deck_json.get(content_key)
            content_text = _format_section_text(content_key, section_data, deck_json)
            _add_text_slide(prs, title, content_text, brand, notes)

    # ------------------------------------------------------------------
    # 5. Save
    # ------------------------------------------------------------------
    prs.save(output_path)
    return str(pathlib.Path(output_path).resolve())


# ---------------------------------------------------------------------------
# Section data extraction helpers
# ---------------------------------------------------------------------------

def _extract_table_data(
    content_key: str, section_data: list[dict]
) -> tuple[list[list[Any]], list[str]]:
    """Extract table rows and headers from a section's data list.

    Returns (data_rows, headers) suitable for _add_data_table_slide().
    """
    if not section_data:
        return [], []

    if content_key == "findings":
        headers = ["Finding ID", "Dimension", "Severity", "Narrative", "Caveats"]
        rows = []
        for f in section_data:
            rows.append([
                f.get("finding_id", ""),
                f.get("dimension", ""),
                f.get("severity", ""),
                (f.get("narrative_text", "") or "")[:200],
                "; ".join(f.get("caveats", [])) or "\u2014",
            ])
        return rows, headers

    if content_key == "equity_gaps":
        headers = ["Gap ID", "Dimension", "Indicator", "Severity", "Parity Ratio"]
        rows = []
        for g in section_data:
            rows.append([
                g.get("gap_id", ""),
                g.get("dimension", ""),
                g.get("indicator", ""),
                g.get("gap_severity") or g.get("severity", ""),
                str(g.get("parity_ratio", "\u2014")),
            ])
        return rows, headers

    if content_key == "recommendations":
        headers = ["ID", "Action", "Urgency", "Responsible", "Evidence Basis"]
        rows = []
        for r in section_data:
            rows.append([
                r.get("recommendation_id", ""),
                r.get("action", ""),
                r.get("urgency", ""),
                r.get("responsible", "\u2014"),
                r.get("evidence_basis", "\u2014"),
            ])
        return rows, headers

    if content_key == "action_matrix":
        headers = ["Item", "Action", "Owner", "Timeline"]
        rows = []
        for a_item in section_data:
            rows.append([
                a_item.get("summary") or a_item.get("action", ""),
                a_item.get("action", ""),
                a_item.get("responsible") or a_item.get("owner", "\u2014"),
                a_item.get("timeline", "\u2014"),
            ])
        return rows, headers

    if content_key == "disaggregation_completeness":
        headers = ["Dimension", "Completeness"]
        rows = []
        for d in section_data:
            rows.append([
                d.get("dimension", ""),
                str(d.get("completeness_score", d.get("score", "\u2014"))),
            ])
        return rows, headers

    # Fallback: generic key-value extraction
    if section_data:
        first = section_data[0]
        if isinstance(first, dict):
            headers = list(first.keys())
            rows = [[str(v) for v in item.values()] for item in section_data]
            return rows, headers
    return [], []


def _format_section_text(
    content_key: str, section_data: Any, deck_json: dict
) -> str:
    """Format section data into a text string for a text-content slide."""
    if isinstance(section_data, str):
        return section_data
    if isinstance(section_data, dict):
        # For dict sections (e.g. programme_context), render key fields
        parts = []
        for key in ("project_name", "sector", "location", "description"):
            if key in section_data:
                parts.append(f"{key.replace('_', ' ').title()}: {section_data[key]}")
        if parts:
            return "\n".join(parts)
        return str(section_data)
    if isinstance(section_data, list) and section_data:
        items = []
        for item in section_data[:5]:  # limit to 5 items on a slide
            if isinstance(item, dict):
                text = item.get("narrative_text") or item.get("action") or item.get("summary", "")
                if text:
                    items.append(f"\u2022 {text}")
            else:
                items.append(f"\u2022 {item}")
        if items:
            return "\n".join(items)
    if content_key == "title_slide":
        title = deck_json.get("output_metadata", {}).get("title", "GESI Review")
        project = (
            deck_json.get("programme_context", {}).get("project_name", "")
            or "Gender Equality and Social Inclusion Review"
        )
        return f"{title}\n\n{project}\n\nDraft for human review"
    if content_key == "sign_off":
        return (
            "Draft for human review.\n\n"
            "Next steps:\n"
            "\u2022 Internal review by programme team\n"
            "\u2022 Specialist review where required (sensitive/weak evidence)\n"
            "\u2022 Finalisation and approval before distribution\n\n"
            "This document is not for distribution."
        )
    if content_key == "programme_context":
        ctx = section_data if isinstance(section_data, dict) else {}
        parts = []
        for key, label in [
            ("project_name", "Project"),
            ("sector", "Sector"),
            ("location", "Location"),
            ("description", "Description"),
        ]:
            val = ctx.get(key, "")
            if val:
                parts.append(f"{label}: {val}")
        return "\n".join(parts) if parts else "Programme context not available."
    return str(section_data) if section_data else "No data available for this section."


def _format_section_summary(content_key: str, section_data: Any) -> str:
    """Produce a summary string when section data cannot be rendered as a table."""
    if isinstance(section_data, str):
        return section_data
    if isinstance(section_data, list):
        return f"{len(section_data)} item(s) available. See the full report for details."
    return str(section_data) if section_data else "No data available for this section."


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Render a GESI deck JSON model into a branded PPTX presentation.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python render_pptx.py --report report.json "
            "--template templates/pptx/gesi-client-presentation.pptx "
            "--output deck.pptx\n"
            "  python render_pptx.py --report report.json "
            "--deck-type donor_summary_deck --output donor_deck.pptx\n"
        ),
    )
    parser.add_argument(
        "--report", required=True,
        help="Path to report JSON file from report_json_builder.py",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--template",
        help="Path to the PPTX template file (optional; programmatic path used "
             "when template is None or set to empty string '')",
    )
    group.add_argument(
        "--deck-type", dest="deck_type",
        choices=list(TEMPLATE_MAP.keys()),
        help="Deck type (auto-selects template from templates/pptx/)",
    )
    parser.add_argument(
        "--output", required=True,
        help="Output path for the rendered PPTX file",
    )
    parser.add_argument(
        "--workspace", default=None,
        help="Optional workspace path",
    )

    args = parser.parse_args()

    # Resolve template path for backward compatibility
    if args.deck_type:
        template_path = f"{DEFAULT_TEMPLATE_DIR}/{TEMPLATE_MAP[args.deck_type]}"
        if not pathlib.Path(template_path).exists():
            print(
                f"Warning: template path '{template_path}' not found. "
                f"Using programmatic render path.",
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
            deck_json = json.load(fh)
    except (json.JSONDecodeError, OSError) as exc:
        print(f"Error loading report JSON: {exc}", file=sys.stderr)
        sys.exit(1)

    output_path = render(deck_json, template_path, args.output)
    print(f"PPTX rendered to {output_path}")


if __name__ == "__main__":
    main()

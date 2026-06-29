"""scripts/render_markdown.py — Render a GESI report JSON model into a Markdown preview document.

Status: Phase 6 implementation — section-by-section Markdown rendering from report JSON.

Produces a Markdown-formatted preview of the GESI report that can be read in any
text editor or Markdown viewer. Used as a lightweight preview before committing to
DOCX/PDF rendering, and as the source format for plain-text outputs.
"""

import argparse
import json
import pathlib
import sys
from typing import Any

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Five Phase 3 suppression labels -> human-readable display strings
SUPPRESSION_DISPLAY: dict[str, str] = {
    "privacy": "Suppressed: privacy",
    "small group size": "Suppressed: small group size",
    "internal review only": "Suppressed: internal review only (internal reports only)",
    "insufficient data": "Suppressed: insufficient data",
    "sensitive intersection": "Suppressed: sensitive intersection",
}

MARKDOWN_SECTION_ORDER: list[str] = [
    "draft_marker",
    "executive_summary",
    "findings",
    "recommendations",
    "safe_claims_bank",
    "data_limitations",
    "action_matrix",
    "suppression_note",
    "human_review_checklist",
    "safe_tables_annex",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _render_cell_value_md(cell_data: Any) -> str:
    """Return a display string for a data cell, applying suppression label
    propagation if the cell carries a suppression marker.

    Markdown is plain text — no HTML escaping needed (unlike ReportLab).
    """
    if isinstance(cell_data, dict):
        if cell_data.get("suppressed"):
            label = cell_data.get("suppression_label", "privacy")
            return SUPPRESSION_DISPLAY.get(label, "Suppressed")
        return str(cell_data.get("value", ""))
    return str(cell_data)


# ---------------------------------------------------------------------------
# Section renderers
# ---------------------------------------------------------------------------


def _render_draft_marker() -> str:
    """Return the draft-marker heading at the top of every Markdown output."""
    return (
        "# DRAFT FOR HUMAN REVIEW\n\n"
        "> This document is a draft for human review only. Not for distribution.\n\n"
    )


def _render_executive_summary(section_data: Any) -> str:
    """Render the executive summary section."""
    text = str(section_data) if section_data else "No executive summary provided."
    return f"## Executive Summary\n\n{text}\n\n"


def _render_findings(section_data: Any) -> str:
    """Render findings as level-3 headings with narrative text, caveats, and
    visibility notes. Internal-only findings are marked explicitly.
    """
    if not section_data or not isinstance(section_data, list):
        return "## Findings\n\nNo findings available.\n\n"

    result = "## Findings\n\n"
    for finding in section_data:
        fid = finding.get("finding_id", "F-???")
        dimension = finding.get("dimension", "Unknown")
        visibility = finding.get("visibility", "external-safe")
        severity = finding.get("severity", "none")
        narrative = finding.get("narrative_text", "")

        # Heading
        result += f"### {fid}: {dimension}\n\n"

        # Narrative body
        if narrative:
            result += f"{narrative}\n\n"

        # Severity
        result += f"**Severity:** {severity}\n\n"

        # Caveats
        caveats = finding.get("caveats", [])
        if caveats:
            result += "**Caveats:**\n\n"
            for caveat in caveats:
                result += f"- {caveat}\n"
            result += "\n"

        # Evidence strength
        evidence = finding.get("evidence_sources", [])
        if evidence:
            result += f"**Evidence basis:** {'; '.join(str(e) for e in evidence)}\n\n"

        # Visibility note for internal-only findings
        if visibility == "internal-only":
            result += "> **Visibility:** Internal review only. Do not include in external-facing outputs.\n\n"

    return result


def _render_recommendations(section_data: Any) -> str:
    """Render recommendations as a Markdown table."""
    if not section_data or not isinstance(section_data, list):
        return "## Recommendations\n\nNo recommendations available.\n\n"

    result = "## Recommendations\n\n"

    # Table header
    result += (
        "| ID | Action | Urgency | Evidence Basis | Responsible |\n"
        "|----|--------|---------|----------------|-------------|\n"
    )

    for rec in section_data:
        rid = rec.get("recommendation_id", "")
        action = rec.get("action", "")
        urgency = rec.get("urgency", "")
        evidence = rec.get("evidence_basis", "\u2014")
        responsible = rec.get("responsible", "\u2014")
        result += f"| {rid} | {action} | {urgency} | {evidence} | {responsible} |\n"

    result += "\n"
    return result


def _render_safe_claims_bank(section_data: Any) -> str:
    """Render the safe claims bank as a list with claim status noted."""
    if not section_data or not isinstance(section_data, list):
        return ""

    result = "## Safe Claims Bank\n\n"
    for claim in section_data:
        claim_text = claim.get("claim_text") or claim.get("claim", "")
        claim_status = claim.get("claim_status", "")
        if claim_text:
            result += f"- **[{claim_status}]** {claim_text}\n"
    result += "\n"
    return result


def _render_data_limitations(section_data: Any) -> str:
    """Render data limitations as a numbered list."""
    if not section_data or not isinstance(section_data, list):
        return ""

    result = "## Data Limitations\n\n"
    for i, limitation in enumerate(section_data, start=1):
        result += f"{i}. {limitation}\n"
    result += "\n"
    return result


def _render_action_matrix(section_data: Any) -> str:
    """Render the action matrix as a Markdown table."""
    if not section_data or not isinstance(section_data, list):
        return ""

    result = "## Action Matrix\n\n"

    # Detect columns from first item
    if section_data and isinstance(section_data[0], dict):
        first = section_data[0]
        keys = list(first.keys())
        result += "| " + " | ".join(k.replace("_", " ").title() for k in keys) + " |\n"
        result += "|" + "|".join(["---" for _ in keys]) + "|\n"
        for item in section_data:
            vals = [str(item.get(k, "")) for k in keys]
            result += "| " + " | ".join(vals) + " |\n"
    result += "\n"
    return result


def _render_suppression_note() -> str:
    """Return the standard suppression-note paragraph."""
    return (
        "**Suppression note:** Cells showing 'Suppressed: ...' indicate data that "
        "has been withheld to protect privacy or group confidentiality. The five "
        "suppression reasons are: privacy, small group size, internal review only, "
        "insufficient data, sensitive intersection.\n\n"
    )


def _render_human_review_checklist(section_data: Any) -> str:
    """Render the human review checklist."""
    result = "## Human Review Checklist\n\n"
    if isinstance(section_data, list) and section_data:
        for item in section_data:
            result += f"- [ ] {item}\n"
    else:
        result += (
            "- [ ] Verify all findings with programme team\n"
            "- [ ] Confirm suppression decisions are appropriate\n"
            "- [ ] Review recommendations for feasibility\n"
            "- [ ] Ensure draft marker is present before distribution\n"
        )
    result += "\n"
    return result


def _render_safe_tables_annex(report_json: dict) -> str:
    """Render the safe tables annex section.

    Iterates through any data tables in the report JSON and renders them
    with suppression labels applied to every cell.  This fulfils OUT-09
    for safe tables annex as Markdown.

    The annex is always included as the final section, even if no table
    data is available (a heading is still rendered).
    """
    result = "## Annex A: Safe Tables\n\n"

    # Try to locate table data from the report JSON
    tables_found = 0

    # Check for suppressed_cells in findings
    findings = report_json.get("findings", [])
    if findings:
        for finding in findings:
            suppressed_cells = finding.get("suppressed_cells", [])
            if suppressed_cells:
                fid = finding.get("finding_id", "F-???")
                result += f"### Table for {fid}\n\n"
                result += (
                    "| Data Point | Status |\n"
                    "|------------|--------|\n"
                )
                for sc in suppressed_cells:
                    desc = sc.get("description", "")
                    cell_val = _render_cell_value_md(sc.get("cell", {}))
                    result += f"| {desc} | {cell_val} |\n"
                result += "\n"
                tables_found += 1

    # Check for equity_gaps with parity_ratio data
    equity_gaps = report_json.get("equity_gaps", [])
    if equity_gaps:
        result += "### Equity Gap Summary\n\n"
        result += (
            "| Gap ID | Dimension | Indicator | Severity | Parity Ratio |\n"
            "|--------|-----------|-----------|----------|-------------|\n"
        )
        for gap in equity_gaps:
            gid = gap.get("gap_id", "")
            dim = gap.get("dimension", "")
            ind = gap.get("indicator", "")
            sev = gap.get("gap_severity") or gap.get("severity", "")
            parity = gap.get("parity_ratio", "\u2014")
            result += f"| {gid} | {dim} | {ind} | {sev} | {parity} |\n"
        result += "\n"
        tables_found += 1

    if not tables_found:
        result += "No data tables available for this report.\n\n"

    result += (
        "---\n\n"
        "*All suppressed cells are labelled with their suppression reason.*\n\n"
    )
    return result


# ---------------------------------------------------------------------------
# Section dispatcher
# ---------------------------------------------------------------------------


def render_section(section_name: str, section_data: Any, report_json: dict = None) -> str:
    """Render a single report section as a Markdown string.

    Args:
        section_name: Name of the section (e.g., "findings", "recommendations").
        section_data: Section content from report_json.
        report_json: Full report dict (needed by some sections like
            safe_tables_annex that access multiple keys).

    Returns:
        Markdown string for the section.
    """
    report_json = report_json or {}

    handlers = {
        "draft_marker": lambda: _render_draft_marker(),
        "executive_summary": lambda: _render_executive_summary(section_data),
        "findings": lambda: _render_findings(section_data),
        "recommendations": lambda: _render_recommendations(section_data),
        "safe_claims_bank": lambda: _render_safe_claims_bank(section_data),
        "data_limitations": lambda: _render_data_limitations(section_data),
        "action_matrix": lambda: _render_action_matrix(section_data),
        "suppression_note": lambda: _render_suppression_note(),
        "human_review_checklist": lambda: _render_human_review_checklist(section_data),
        "safe_tables_annex": lambda: _render_safe_tables_annex(report_json),
    }

    handler = handlers.get(section_name)
    if handler:
        return handler()
    # Unknown section — render a simple heading
    return f"## {section_name.replace('_', ' ').title()}\n\n{section_data}\n\n"


# ---------------------------------------------------------------------------
# Main render function
# ---------------------------------------------------------------------------


def render(report_json: dict, output_path: str) -> str:
    """Render a GESI report JSON model into a Markdown document.

    Sections are rendered in the order defined by MARKDOWN_SECTION_ORDER.
    Structural sections (draft_marker, suppression_note, safe_tables_annex)
    are always included regardless of whether they have a corresponding key
    in report_json.

    Args:
        report_json: Schema-valid report dict from
            ``report_json_builder.build_report_json()``.
        output_path: Path to write the Markdown file.  If ``None``, the
            rendered Markdown string is returned without writing a file.

    Returns:
        If output_path is not None: absolute path string of the written
        Markdown file.  If output_path is None: the rendered Markdown
        string.
    """
    markdown_text = ""

    for section_name in MARKDOWN_SECTION_ORDER:
        # Structural sections are always rendered
        structural_sections = {"draft_marker", "suppression_note", "safe_tables_annex"}
        if section_name in structural_sections:
            section_data = None
        else:
            section_data = report_json.get(section_name)

        # Skip optional sections that have no data (but always render
        # structural sections)
        if section_name not in structural_sections and not section_data:
            continue

        try:
            section_md = render_section(
                section_name, section_data, report_json
            )
            markdown_text += section_md
        except Exception as exc:
            # Graceful degradation: log the error and include a placeholder
            markdown_text += (
                f"## {section_name.replace('_', ' ').title()}\n\n"
                f"> *Error rendering section: {exc}*\n\n"
            )

    # Output
    if output_path is None:
        return markdown_text

    pathlib.Path(output_path).write_text(markdown_text, encoding="utf-8")
    return str(pathlib.Path(output_path).resolve())


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Render a GESI report JSON model into a Markdown preview document.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python render_markdown.py --report report.json --output report.md\n"
            "  python render_markdown.py --report report.json --stdout\n"
        ),
    )
    parser.add_argument(
        "--report", required=True,
        help="Path to report JSON file from report_json_builder.py",
    )
    parser.add_argument(
        "--output", default=None,
        help="Output path for the Markdown file",
    )
    parser.add_argument(
        "--stdout", action="store_true",
        help="Print Markdown to stdout instead of writing a file",
    )
    parser.add_argument(
        "--workspace", default=None,
        help="Optional workspace path",
    )

    args = parser.parse_args()

    # Load report JSON
    try:
        with open(args.report, encoding="utf-8") as fh:
            report_json = json.load(fh)
    except (json.JSONDecodeError, OSError) as exc:
        print(f"Error loading report JSON: {exc}", file=sys.stderr)
        sys.exit(1)

    if args.stdout:
        output = render(report_json, None)
        print(output)
    else:
        if not args.output:
            print(
                "Error: --output is required unless --stdout is specified",
                file=sys.stderr,
            )
            sys.exit(1)
        output_path = render(report_json, args.output)
        print(f"Markdown rendered to {output_path}")


if __name__ == "__main__":
    main()

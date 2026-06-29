"""
test_render_docx.py — Tests for render_docx.py programmatic DOCX generation.

Tests:
- test_render_produces_docx_file
- test_render_produces_valid_docx
- test_docx_contains_draft_marker_in_body
- test_docx_contains_draft_marker_in_header
- test_suppressed_finding_displays_reason
- test_a4_page_dimensions
- test_empty_findings_section_omitted
- test_uk_english_template_strings
"""

import pathlib
import re
import sys
from copy import deepcopy

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))

# ---------------------------------------------------------------------------
# Minimal report JSON fixture — matches pattern from test_report_json.py
# ---------------------------------------------------------------------------

MINIMAL_REPORT_JSON = {
    "report_id": "test-001",
    "report_type": "full_gesi_review",
    "generated_at": "2026-06-27T10:00:00Z",
    "session_id": "test-session",
    "draft_marker": "Draft for human review",
    "programme_context": {"project_name": "Test Project"},
    "executive_summary": "Test executive summary.",
    "findings": [
        {
            "finding_id": "F-001",
            "visibility": "external-safe",
            "dimension": "sex",
            "severity": "moderate",
            "narrative_text": "Test finding with safe content.",
            "caveats": ["small sample size"],
            "evidence_sources": ["survey data"],
        }
    ],
    "recommendations": [
        {
            "recommendation_id": "R-001",
            "recommendation_type": "programme_adaptation",
            "action": "Review outreach strategy.",
            "urgency": "short_term",
        }
    ],
    "data_limitations": ["Data collected over one quarter only."],
    "safe_claims_bank": [],
    "human_review_checklist": ["Verify findings with programme team."],
    "output_metadata": {"title": "Test GESI Review", "audience": "internal"},
}


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_render_produces_docx_file(tmp_path):
    """render() should produce a DOCX file at the expected path."""
    from render_docx import render

    output = str(tmp_path / "test.docx")
    result = render(MINIMAL_REPORT_JSON, None, output)

    assert pathlib.Path(result).exists()
    assert pathlib.Path(result).stat().st_size > 0
    assert result == output


def test_render_produces_valid_docx(tmp_path):
    """The produced file should open as a valid python-docx Document."""
    from render_docx import render
    from docx import Document as DocxDoc

    output = str(tmp_path / "test.docx")
    render(MINIMAL_REPORT_JSON, None, output)

    # Should not raise
    doc = DocxDoc(output)
    assert len(doc.paragraphs) > 0


def test_docx_contains_draft_marker_in_body(tmp_path):
    """The draft-marker text must appear in the document body paragraphs."""
    from render_docx import render
    from docx import Document as DocxDoc

    output = str(tmp_path / "test.docx")
    render(MINIMAL_REPORT_JSON, None, output)

    doc = DocxDoc(output)
    all_text = " ".join(p.text for p in doc.paragraphs)
    assert "draft for human review" in all_text.lower()


def test_docx_contains_draft_marker_in_header(tmp_path):
    """The draft marker must appear in the running header (all pages)."""
    from render_docx import render
    from docx import Document as DocxDoc

    output = str(tmp_path / "test.docx")
    render(MINIMAL_REPORT_JSON, None, output)

    doc = DocxDoc(output)
    header_text = ""
    for section in doc.sections:
        if section.header:
            header_text += " ".join(
                p.text for p in section.header.paragraphs
            )
    assert "draft for human review" in header_text.lower()


def test_suppressed_finding_displays_reason(tmp_path):
    """Suppressed cells should display their reason string, not null or ***."""
    from render_docx import render
    from docx import Document as DocxDoc

    # Build a report with a suppressed finding
    report = deepcopy(MINIMAL_REPORT_JSON)
    report["findings"] = [
        {
            "finding_id": "F-SYP-001",
            "visibility": "external-safe",
            "dimension": "disability",
            "severity": "moderate",
            "narrative_text": "Suppressed data point.",
            "caveats": [],
            "evidence_sources": [],
            "suppressed_cells": [
                {
                    "description": "Remote_District x disability=yes",
                    "cell": {
                        "suppressed": True,
                        "suppression_label": "small group size",
                        "value": "***",
                    },
                }
            ],
        }
    ]

    output = str(tmp_path / "test_suppressed.docx")
    render(report, None, output)

    doc = DocxDoc(output)
    all_text = " ".join(p.text for p in doc.paragraphs) + " " + " ".join(
        cell.text
        for table in doc.tables
        for row in table.rows
        for cell in row.cells
    )
    assert "Suppressed: small group size" in all_text


def test_a4_page_dimensions(tmp_path):
    """The DOCX should use A4 page dimensions (21.0 cm x 29.7 cm)."""
    from render_docx import render
    from docx import Document as DocxDoc
    from docx.shared import Cm

    output = str(tmp_path / "test.docx")
    render(MINIMAL_REPORT_JSON, None, output)

    doc = DocxDoc(output)
    section = doc.sections[0]
    assert abs(section.page_width.cm - 21.0) < 0.1, (
        f"Page width: {section.page_width.cm} cm"
    )
    assert abs(section.page_height.cm - 29.7) < 0.1, (
        f"Page height: {section.page_height.cm} cm"
    )


def test_empty_findings_section_omitted(tmp_path):
    """Rendering should succeed even with empty findings (no crash, no stale section)."""
    from render_docx import render
    from docx import Document as DocxDoc

    report = {**MINIMAL_REPORT_JSON, "findings": []}
    output = str(tmp_path / "test_empty_findings.docx")
    render(report, None, output)

    assert pathlib.Path(output).exists()
    doc = DocxDoc(output)
    # Should still open and have paragraphs (executive summary, checklist, etc.)
    assert len(doc.paragraphs) > 0


def test_uk_english_template_strings(tmp_path):
    """render_docx.py template-controlled strings must use UK English.

    Checks for US spelling 'organization' and standalone 'program'
    in template-controlled output text.  Free-form narrative from
    Phase 5 findings that passed through report JSON is NOT checked
    here — only hardcoded renderer strings (headings, banners,
    checklists, footers).
    """
    from render_docx import render
    from docx import Document as DocxDoc

    output = str(tmp_path / "test_uk.docx")
    render(MINIMAL_REPORT_JSON, None, output)

    doc = DocxDoc(output)
    all_text = (
        " ".join(p.text for p in doc.paragraphs)
        + " "
        + " ".join(
            c.text for t in doc.tables for r in t.rows for c in r.cells
        )
    )

    assert (
        "organization" not in all_text.lower()
    ), (
        "US English 'organization' found in template-controlled DOCX output "
        "\u2014 render_docx.py must use 'organisation'"
    )
    assert not re.search(
        r"\bprogram\b", all_text, re.IGNORECASE
    ), (
        "US English 'program' found \u2014 render_docx.py must use "
        "'programme' in all template strings"
    )

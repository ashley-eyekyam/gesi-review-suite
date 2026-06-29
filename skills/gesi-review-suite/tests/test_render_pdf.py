"""
test_render_pdf.py — Tests for render_pdf.py direct ReportLab PDF generation.

Tests:
- test_render_produces_pdf_file
- test_render_produces_valid_pdf
- test_pdf_contains_draft_marker
- test_no_from_docx_function
- test_no_pdf_render_methods_constant
- test_ampersand_in_narrative_does_not_crash
- test_suppression_label_in_pdf_text
"""

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))

# ---------------------------------------------------------------------------
# Minimal report JSON fixture — matches pattern from test_render_docx.py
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
            "narrative_text": "Programme & reach data shows 72% coverage.",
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


def test_render_produces_pdf_file(tmp_path):
    """render() should produce a PDF file at the expected path with non-zero size."""
    from render_pdf import render

    output = str(tmp_path / "test.pdf")
    result = render(MINIMAL_REPORT_JSON, output)

    assert pathlib.Path(result).exists()
    assert pathlib.Path(result).stat().st_size > 0
    assert result == output


def test_render_produces_valid_pdf(tmp_path):
    """The produced file should open as a valid PDF via pypdf.PdfReader."""
    from render_pdf import render
    from pypdf import PdfReader

    output = str(tmp_path / "test.pdf")
    render(MINIMAL_REPORT_JSON, output)

    reader = PdfReader(output)
    assert len(reader.pages) > 0


def test_pdf_contains_draft_marker(tmp_path):
    """The draft marker must appear in the PDF text layer extracted by pypdf."""
    from render_pdf import render
    from pypdf import PdfReader

    output = str(tmp_path / "test.pdf")
    render(MINIMAL_REPORT_JSON, output)

    reader = PdfReader(output)
    text = " ".join(page.extract_text() or "" for page in reader.pages)
    assert "draft for human review" in text.lower()


def test_no_from_docx_function():
    """Module must not have render_from_docx — deprecated per D-01."""
    import render_pdf

    assert not hasattr(render_pdf, "render_from_docx"), (
        "render_from_docx must not exist — deprecated per D-01"
    )


def test_no_pdf_render_methods_constant():
    """Module must not have PDF_RENDER_METHODS constant — removed per D-01."""
    import render_pdf

    assert not hasattr(render_pdf, "PDF_RENDER_METHODS"), (
        "PDF_RENDER_METHODS constant must be removed per D-01"
    )


def test_ampersand_in_narrative_does_not_crash(tmp_path):
    """Narrative text containing '&' must not crash ReportLab (rl_escape applied).

    Test verifies no XMLSyntaxError / ParseError is raised when rendering
    a finding whose narrative_text includes an unescaped ampersand.
    """
    from render_pdf import render
    import copy

    report_with_ampersand = copy.deepcopy(MINIMAL_REPORT_JSON)
    report_with_ampersand["findings"] = [
        {
            "finding_id": "F-AMP",
            "visibility": "external-safe",
            "dimension": "sex",
            "severity": "moderate",
            "narrative_text": "Programme & reach data shows 72% coverage.",
            "caveats": [],
            "evidence_sources": [],
        }
    ]

    result = render(report_with_ampersand, str(tmp_path / "amp.pdf"))
    assert pathlib.Path(result).exists()
    assert pathlib.Path(result).stat().st_size > 0


def test_suppression_label_in_pdf_text(tmp_path):
    """Suppression labels in data_limitations must appear in PDF text layer."""
    from render_pdf import render
    from pypdf import PdfReader
    import copy

    report_with_suppressed = copy.deepcopy(MINIMAL_REPORT_JSON)
    report_with_suppressed["data_limitations"] = [
        "Row with small group size has been suppressed (Suppressed: small group size)."
    ]

    output = str(tmp_path / "test_suppressed.pdf")
    render(report_with_suppressed, output)

    reader = PdfReader(output)
    text = " ".join(page.extract_text() or "" for page in reader.pages)
    assert "suppressed" in text.lower()

"""
test_pptx_manifest.py — Tests for render_pptx.py programmatic PPTX generation.

Tests:
- test_render_returns_path_string
- test_render_produces_valid_pptx
- test_render_has_minimum_slides
- test_render_with_no_template_succeeds
- test_draft_marker_on_every_slide
"""

import pathlib
import sys
from copy import deepcopy

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))

# ---------------------------------------------------------------------------
# Minimal report JSON fixture — same pattern as test_render_docx.py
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
    "equity_gaps": [
        {
            "gap_id": "G-001",
            "dimension": "sex",
            "indicator": "participation",
            "gap_severity": "moderate",
            "parity_ratio": 0.72,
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


def test_render_returns_path_string(tmp_path):
    """render() returns a string path to an existing PPTX file."""
    from render_pptx import render

    output = str(tmp_path / "test.pptx")
    result = render(MINIMAL_REPORT_JSON, None, output)

    assert isinstance(result, str)
    assert pathlib.Path(result).exists()
    assert result == output


def test_render_produces_valid_pptx(tmp_path):
    """The produced file should open as a valid python-pptx Presentation."""
    from pptx import Presentation as PptxPres
    from render_pptx import render

    output = str(tmp_path / "test.pptx")
    render(MINIMAL_REPORT_JSON, None, output)

    # Should not raise
    prs = PptxPres(output)
    assert len(prs.slides) > 0


def test_render_has_minimum_slides(tmp_path):
    """render() should produce at least 5 slides for a client_presentation."""
    from pptx import Presentation as PptxPres
    from render_pptx import render

    output = str(tmp_path / "test.pptx")
    render(MINIMAL_REPORT_JSON, None, output)

    prs = PptxPres(output)
    assert len(prs.slides) >= 5, (
        f"Expected at least 5 slides, got {len(prs.slides)}"
    )


def test_render_with_no_template_succeeds(tmp_path):
    """render() succeeds with template_path=None (programmatic render path)."""
    from render_pptx import render

    output = str(tmp_path / "test.pptx")
    # template_path=None should NOT raise an error
    result = render(MINIMAL_REPORT_JSON, None, output)
    assert pathlib.Path(result).exists()


def test_draft_marker_on_every_slide(tmp_path):
    """Every slide in the rendered PPTX must contain 'draft' text (case-insensitive)."""
    from pptx import Presentation as PptxPres
    from render_pptx import render

    output = str(tmp_path / "test.pptx")
    render(MINIMAL_REPORT_JSON, None, output)

    prs = PptxPres(output)
    for i, slide in enumerate(prs.slides, start=1):
        slide_text = " ".join(
            shape.text_frame.text
            for shape in slide.shapes
            if shape.has_text_frame
        )
        assert "draft" in slide_text.lower(), (
            f"Slide {i} missing draft marker. Slide text: {slide_text[:200]}"
        )

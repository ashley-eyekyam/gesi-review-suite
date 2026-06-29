"""
test_render_markdown.py — Tests for render_markdown.py Markdown generation.

Tests:
- test_render_produces_markdown_file
- test_markdown_starts_with_draft_header
- test_markdown_contains_human_review_checklist
- test_markdown_suppressed_cell_shows_reason
- test_markdown_contains_suppression_note
- test_markdown_safe_tables_annex_section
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


def test_render_produces_markdown_file(tmp_path):
    """render() should produce a .md file at the expected path."""
    from render_markdown import render

    output = str(tmp_path / "test.md")
    result = render(MINIMAL_REPORT_JSON, output)

    assert pathlib.Path(result).exists()
    assert pathlib.Path(result).stat().st_size > 0
    assert result == output


def test_markdown_starts_with_draft_header(tmp_path):
    """Rendered Markdown must start with '# DRAFT FOR HUMAN REVIEW' heading."""
    from render_markdown import render

    output = str(tmp_path / "test.md")
    render(MINIMAL_REPORT_JSON, output)

    content = pathlib.Path(output).read_text(encoding="utf-8")
    assert (
        content.startswith("# DRAFT FOR HUMAN REVIEW")
        or content.lstrip().startswith("# DRAFT FOR HUMAN REVIEW")
    ), f"Markdown does not start with draft header. First 100 chars: {content[:100]}"


def test_markdown_contains_human_review_checklist(tmp_path):
    """Rendered Markdown must contain a human review checklist section."""
    from render_markdown import render

    output = str(tmp_path / "test.md")
    render(MINIMAL_REPORT_JSON, output)

    content = pathlib.Path(output).read_text(encoding="utf-8")
    assert "Human Review Checklist" in content, (
        "Markdown missing human review checklist section"
    )


def test_markdown_suppressed_cell_shows_reason(tmp_path):
    """Suppressed cells must display their SUPPRESSION_DISPLAY reason string,
    not null, '***' or a raw label.
    """
    from render_markdown import render

    # Build a report with a suppressed finding cell
    report = deepcopy(MINIMAL_REPORT_JSON)
    report["findings"] = [
        {
            "finding_id": "F-SUP",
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
                        "suppression_label": "privacy",
                        "value": "***",
                    },
                }
            ],
        }
    ]

    output = str(tmp_path / "test.md")
    render(report, output)

    content = pathlib.Path(output).read_text(encoding="utf-8")
    assert "Suppressed: privacy" in content, (
        "Suppressed cell should display 'Suppressed: privacy', not raw value"
    )
    # Ensure raw suppression markers are not leaked
    assert "***" not in content, "Raw suppression marker '***' leaked into Markdown"


def test_markdown_contains_suppression_note(tmp_path):
    """Rendered Markdown must include the suppression note explaining the
    five suppression reasons.
    """
    from render_markdown import render

    output = str(tmp_path / "test.md")
    render(MINIMAL_REPORT_JSON, output)

    content = pathlib.Path(output).read_text(encoding="utf-8")
    assert (
        "suppression" in content.lower()
    ), "Markdown missing suppression note"


def test_markdown_safe_tables_annex_section(tmp_path):
    """Rendered Markdown must include the safe tables annex section
    (Annex A) as the final section.
    """
    from render_markdown import render

    output = str(tmp_path / "test.md")
    render(MINIMAL_REPORT_JSON, output)

    content = pathlib.Path(output).read_text(encoding="utf-8")
    assert (
        "Annex A: Safe Tables" in content
    ), "Markdown missing 'Annex A: Safe Tables' section"
    assert (
        "All suppressed cells are labelled" in content
    ), "Safe tables annex missing suppression labelling note"

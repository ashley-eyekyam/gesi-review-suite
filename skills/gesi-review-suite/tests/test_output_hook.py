"""
test_output_hook.py — Tests for output_hook.py structural marker checks.

Tests:
- test_check_docx_markers_passes_with_valid_docx
- test_check_docx_markers_catches_missing_header_marker
- test_check_pdf_markers_passes_with_valid_pdf
- test_check_pptx_markers_passes_with_valid_pptx
- test_check_html_markers_no_cdn
- test_check_html_markers_detects_cdn
- test_dispatch_check_routes_by_extension
"""

import pathlib
import sys

import pytest

# -- Path setup ---------------------------------------------------------------
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "hooks"))

import output_hook  # noqa: E402

# ---------------------------------------------------------------------------
# Minimal report JSON fixture (shared with test_render_docx.py)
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


def test_check_docx_markers_passes_with_valid_docx(tmp_path):
    """check_docx_markers() should return checks_passed=True for a valid DOCX."""
    from render_docx import render

    output = str(tmp_path / "test.docx")
    render(MINIMAL_REPORT_JSON, None, output)

    result = output_hook.check_docx_markers(output)
    assert result["checks_passed"] is True
    assert result["draft_marker"] is True
    assert result["format"] == "docx"


def test_check_docx_markers_catches_missing_header_marker(tmp_path):
    """check_docx_markers() scans headers AND body — draft marker must be found
    even when it is only in the body (not in header). This test confirms the
    body scan path works independently by building a DOCX with only body text."""
    from docx import Document as DocxDocument

    output = str(tmp_path / "manual.docx")
    doc = DocxDocument()
    # Only body text — no header paragraphs
    doc.add_paragraph("Draft for human review")
    doc.add_paragraph("Some report content goes here.")
    doc.save(output)

    result = output_hook.check_docx_markers(output)
    assert result["checks_passed"] is True
    assert result["draft_marker"] is True


def test_check_pdf_markers_passes_with_valid_pdf(tmp_path):
    """check_pdf_markers() should return checks_passed=True for a valid PDF."""
    from render_pdf import render

    output = str(tmp_path / "test.pdf")
    render(MINIMAL_REPORT_JSON, output)

    result = output_hook.check_pdf_markers(output)
    assert result["checks_passed"] is True
    assert result["draft_marker"] is True
    assert result["format"] == "pdf"


def test_check_pptx_markers_passes_with_valid_pptx(tmp_path):
    """check_pptx_markers() should pass when draft marker is on every slide."""
    from render_pptx import render

    output = str(tmp_path / "test.pptx")
    # PPTX renderer accepts the same report JSON model (deck_json param)
    render(MINIMAL_REPORT_JSON, None, output)

    result = output_hook.check_pptx_markers(output)
    assert result["checks_passed"] is True
    assert result["slides_with_marker"] == result["slides_checked"]
    assert result["format"] == "pptx"


def test_check_html_markers_no_cdn(tmp_path):
    """check_html_markers() should return no_cdn=True for a CDN-free dashboard."""
    from render_dashboard_html import build_dashboard_state, render

    # Build dashboard state from report JSON (client-safe mode)
    state = build_dashboard_state(MINIMAL_REPORT_JSON, client_safe=True)
    output = str(tmp_path / "dashboard.html")
    render(state, output)

    result = output_hook.check_html_markers(output)
    assert result["no_cdn"] is True
    assert result["draft_marker"] is True
    assert result["format"] == "html"
    assert result["checks_passed"] is True, f"checks_passed was False; errors: {result['errors']}"
    assert result["raw_data_clean"] is True, f"raw_data_clean was False — CR-01 regression"


def test_check_html_markers_detects_cdn(tmp_path):
    """check_html_markers() should return no_cdn=False when CDN URL is present."""
    html_path = tmp_path / "with_cdn.html"
    html_content = """<!DOCTYPE html>
<html>
<head><title>Test</title>
<script src="https://cdn.jsdelivr.net/fake.js"></script>
</head>
<body><p>Draft for human review</p></body>
</html>"""
    html_path.write_text(html_content, encoding="utf-8")

    result = output_hook.check_html_markers(str(html_path))
    assert result["no_cdn"] is False
    assert result["checks_passed"] is False
    assert any("CDN" in e for e in result["errors"])


def test_dispatch_check_routes_by_extension(tmp_path):
    """_dispatch_check() should route by file extension to the correct checker."""
    from render_docx import render as docx_render
    from render_pdf import render as pdf_render

    docx_path = str(tmp_path / "routed.docx")
    docx_render(MINIMAL_REPORT_JSON, None, docx_path)

    pdf_path = str(tmp_path / "routed.pdf")
    pdf_render(MINIMAL_REPORT_JSON, pdf_path)

    d_result = output_hook._dispatch_check(docx_path)
    assert d_result["format"] == "docx"
    assert d_result["checks_passed"] is True

    p_result = output_hook._dispatch_check(pdf_path)
    assert p_result["format"] == "pdf"
    assert p_result["checks_passed"] is True


def test_output_handoff_session_id(tmp_path, monkeypatch):
    """main() must write handoff_metadata.session_id equal to the workspace
    directory name (_ws.name), not an empty string (CR-02 regression guard)."""
    import json as _json

    ws = tmp_path / "gesi-session-cr02"
    ws.mkdir()

    # Capture the handoff data that main() passes to write_handoff
    captured_data: list[dict] = []

    def fake_write_handoff(stage, data, workspace_path):
        p = pathlib.Path(workspace_path) / "handoffs" / f"{stage}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(_json.dumps(data, indent=2))
        captured_data.append(data)
        return str(p)

    monkeypatch.setattr(
        "output_hook.handoff_store.write_handoff", fake_write_handoff
    )
    monkeypatch.setattr(
        "sys.argv",
        ["output_hook.py", "--workspace-path", str(ws), "--output-type", "dashboard"],
    )

    # Run main() — will exit with code 1 (no output files) but should write handoff first
    from output_hook import main
    try:
        main()
    except SystemExit:
        pass

    handoff_path = ws / "handoffs" / "output.json"
    assert handoff_path.exists(), "Handoff not written by main()"
    data = _json.loads(handoff_path.read_text(encoding="utf-8"))
    session_id = data["handoff_metadata"]["session_id"]
    assert session_id != "", "session_id must not be empty string (CR-02)"
    assert session_id == "gesi-session-cr02", (
        f"session_id should equal workspace dir basename; got {session_id!r}"
    )

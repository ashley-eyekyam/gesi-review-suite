"""
test_dashboard_state.py — Tests for render_dashboard_html.py.
Status: Phase 6 implementation — 8 active tests (4 un-skipped + 4 new).

Tests:
- test_build_dashboard_state_returns_dict (un-skipped)
- test_build_dashboard_state_client_safe_mode (un-skipped)
- test_render_returns_html_string (un-skipped)
- test_render_no_cdn_dependencies (un-skipped)
- test_dashboard_contains_draft_banner (new)
- test_suppression_labels_in_embedded_state (new)
- test_build_dashboard_internal_mode_includes_internal (new)
- test_no_raw_personal_data_in_embedded_json (new)
"""
import json
import pathlib
import re
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))


# Minimal valid report JSON fixture — used across multiple tests
MINIMAL_REPORT_JSON: dict = {
    "report_id": "test-dash-001",
    "report_type": "full_gesi_review",
    "generated_at": "2026-06-27T10:00:00Z",
    "session_id": "test-session",
    "draft_marker": "Draft for human review",
    "metadata": {
        "session_id": "test-session",
        "created_at": "2026-06-27T10:00:00Z",
        "project_name": "Test GESI Programme",
        "caveats": ["Data covers one quarter only.", "Disability data limited to self-report."],
        "methods": "Disaggregation analysis based on sex, age, and disability dimensions.",
        "data_limitations": ["Self-reported disability data."],
    },
    "findings": [
        {
            "finding_id": "F-001",
            "visibility": "external-safe",
            "dimension": "sex",
            "indicator": "attendance",
            "severity": "moderate",
            "narrative_text": "Moderate gap observed in attendance by sex.",
            "chart_data": {
                "labels": ["Female", "Male"],
                "values": [0.72, 1.0],
                "suppressed": [False, False],
            },
        },
        {
            "finding_id": "F-002",
            "visibility": "internal-only",
            "dimension": "disability",
            "indicator": "participation",
            "severity": "severe",
            "narrative_text": "Severe participation gap for persons with disabilities.",
            "chart_data": {
                "labels": ["With Disability", "Without Disability"],
                "values": [0.45, 1.0],
                "suppressed": [False, False],
            },
        },
    ],
    "human_review": {
        "required": True,
        "checklist": ["Verify findings."],
    },
    "qa": {
        "draft_marker_verified": False,
        "suppression_labels_present": False,
        "no_raw_data": False,
        "status": "pending",
    },
    "programme_context": {"project_name": "Test GESI Programme"},
    "executive_summary": "Test executive summary.",
    "data_limitations": ["Self-reported disability data."],
    "safe_claims_bank": [],
    "human_review_checklist": ["Verify findings with programme team."],
    "output_metadata": {
        "title": "Test GESI Review Dashboard",
        "audience": "internal",
        "safety_panel": "All data is aggregated and suppression-safe.",
        "completeness_gauges": [
            {"dimension": "sex", "score": 0.92, "status": "reportable"},
            {"dimension": "age", "score": 0.78, "status": "partial"},
        ],
    },
}


# ---------------------------------------------------------------------------
# Un-skipped tests (previously @pytest.mark.skip)
# ---------------------------------------------------------------------------


def test_build_dashboard_state_returns_dict():
    """Verify build_dashboard_state returns a dict with expected keys."""
    from render_dashboard_html import build_dashboard_state

    state = build_dashboard_state(MINIMAL_REPORT_JSON)

    assert isinstance(state, dict)
    assert "suppression_labels" in state
    assert "equity_gap_charts" in state
    assert "mode" in state
    assert "metadata" in state
    assert "summary_stats" in state
    assert "completeness_gauges" in state
    assert "qa" in state


def test_build_dashboard_state_client_safe_mode():
    """Verify client_safe=True mode excludes internal-only findings."""
    from render_dashboard_html import build_dashboard_state

    state = build_dashboard_state(MINIMAL_REPORT_JSON, client_safe=True)
    chart_dimensions = [c["dimension"] for c in state.get("equity_gap_charts", [])]

    assert "sex" in chart_dimensions, "External-safe finding should be included"
    assert "disability" not in chart_dimensions, "Internal-only finding should be excluded in client-safe mode"
    assert len(chart_dimensions) == 1
    assert state["mode"] == "client_safe"


def test_render_returns_html_string(tmp_path):
    """Verify render returns a string containing DOCTYPE and body tags."""
    from render_dashboard_html import render, build_dashboard_state

    state = build_dashboard_state(MINIMAL_REPORT_JSON)
    output = str(tmp_path / "dashboard.html")
    result = render(state, output)

    content = pathlib.Path(result).read_text()
    assert content, "Rendered HTML must be non-empty"
    assert "<!DOCTYPE html>" in content or "<!doctype html>" in content.lower(), "Missing DOCTYPE"
    assert "<body" in content, "Missing body tag"
    assert pathlib.Path(output).stat().st_size > 0, "Output file must be non-zero"


def test_render_no_cdn_dependencies():
    """Verify rendered HTML contains no external CDN URLs."""
    from render_dashboard_html import render, build_dashboard_state
    import tempfile

    state = build_dashboard_state(MINIMAL_REPORT_JSON)

    with tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w") as f:
        outpath = f.name

    try:
        result = render(state, outpath)
        content = pathlib.Path(result).read_text()

        # Must not contain any CDN URL patterns
        assert not re.search(r'https?://(cdn\.|cdnjs\.|unpkg\.|jsdelivr\.)', content), \
            "CDN URL found in dashboard HTML — violates offline constraint"
    finally:
        pathlib.Path(outpath).unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# New tests — draft banner, suppression labels, internal mode, PII safety
# ---------------------------------------------------------------------------


def test_dashboard_contains_draft_banner(tmp_path):
    """Verify rendered HTML contains draft for human review banner."""
    from render_dashboard_html import render, build_dashboard_state

    state = build_dashboard_state(MINIMAL_REPORT_JSON)
    output = str(tmp_path / "dashboard.html")
    result = render(state, output)
    content = pathlib.Path(result).read_text()

    assert "Draft for human review" in content or "DRAFT FOR HUMAN REVIEW" in content, \
        "Dashboard must contain draft banner text"
    assert "draft-banner" in content, "Dashboard must contain draft-banner element"


def test_suppression_labels_in_embedded_state(tmp_path):
    """Verify embedded DASHBOARD_DATA JSON contains all 5 suppression labels."""
    from render_dashboard_html import render, build_dashboard_state

    state = build_dashboard_state(MINIMAL_REPORT_JSON)
    output = str(tmp_path / "dashboard.html")
    result = render(state, output)
    content = pathlib.Path(result).read_text()

    # Extract DASHBOARD_DATA JSON from script block
    m = re.search(r'var\s+DASHBOARD_DATA\s*=\s*(\{.*?\});', content, re.DOTALL)
    assert m is not None, "DASHBOARD_DATA variable not found in rendered HTML"

    data = json.loads(m.group(1))

    assert "suppression_labels" in data, "suppression_labels missing from DASHBOARD_DATA"
    labels: dict = data["suppression_labels"]
    assert "privacy" in labels, "privacy label missing"
    assert "small group size" in labels, "small group size label missing"
    assert "internal review only" in labels, "internal review only label missing"
    assert "insufficient data" in labels, "insufficient data label missing"
    assert "sensitive intersection" in labels, "sensitive intersection label missing"

    assert labels["privacy"] == "Suppressed: privacy"


def test_build_dashboard_internal_mode_includes_internal(tmp_path):
    """Verify client_safe=False includes internal-only findings."""
    from render_dashboard_html import build_dashboard_state

    report = dict(MINIMAL_REPORT_JSON)
    report["findings"] = [
        {
            "finding_id": "F-INT",
            "visibility": "internal-only",
            "dimension": "disability",
            "severity": "moderate",
            "narrative_text": "internal text",
            "chart_data": {"labels": ["A", "B"], "values": [0.5, 1.0], "suppressed": [False, False]},
        },
        {
            "finding_id": "F-EXT",
            "visibility": "external-safe",
            "dimension": "sex",
            "severity": "none",
            "narrative_text": "external text",
            "chart_data": {"labels": ["F", "M"], "values": [1.0, 1.0], "suppressed": [False, False]},
        },
    ]

    state = build_dashboard_state(report, client_safe=False)
    chart_dims = [c["dimension"] for c in state.get("equity_gap_charts", [])]

    assert "disability" in chart_dims, "Internal-only findings should be included when client_safe=False"
    assert "sex" in chart_dims
    assert len(chart_dims) == 2
    assert state["mode"] == "internal_review"


def test_no_raw_personal_data_in_embedded_json(tmp_path):
    """Verify embedded DASHBOARD_DATA contains no raw personal identifiers."""
    from render_dashboard_html import render, build_dashboard_state

    state = build_dashboard_state(MINIMAL_REPORT_JSON)
    output = str(tmp_path / "dashboard.html")
    result = render(state, output)
    content = pathlib.Path(result).read_text()

    # Check common PII/raw-data indicators are absent from embedded JSON
    assert "personal_identifier" not in content, "personal_identifier leaked into HTML"
    # Note: "raw_data" substring may match QA flag "no_raw_data" in embedded JSON —
    # check DASHBOARD_DATA block specifically for actual data fields instead
    assert "name," not in content.lower()[:5000], "Possible name data leaked into HTML"

    # Verify that the DASHBOARD_DATA block itself has no raw rows
    m = re.search(r'var\s+DASHBOARD_DATA\s*=\s*(\{.*?\});', content, re.DOTALL)
    if m:
        data_str = m.group(1)
        # No individual-level records, no raw row-level data
        assert '"individual_counts"' not in data_str, "Raw individual counts in embedded JSON"
        assert '"raw_counts"' not in data_str, "Raw counts in embedded JSON"
        assert '"respondent_id"' not in data_str, "Personal identifiers in embedded JSON"
        assert '"participant_name"' not in data_str, "Personal names in embedded JSON"
        assert '"personal_id"' not in data_str, "Personal IDs in embedded JSON"

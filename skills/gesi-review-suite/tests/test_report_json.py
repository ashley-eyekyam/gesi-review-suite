"""
test_report_json.py — Tests for report_json_builder.py.
Status: Phase 6 implementation — 8 active tests.

Tests:
- test_build_report_json_returns_dict (un-skipped)
- test_validate_report_json_valid_report (un-skipped)
- test_build_report_json_includes_human_review_required (un-skipped)
- test_build_report_json_donor_annex_type (un-skipped)
- test_filter_findings_excludes_blocked (new)
- test_filter_findings_external_only_for_donor (new)
- test_validate_report_json_missing_draft_marker (new)
- test_build_report_json_invalid_type_raises (new)
"""
import pytest
import sys
import pathlib
import json

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))

# Minimal valid report JSON fixture — matches tightened full_review_report.schema.json
MINIMAL_REPORT_JSON = {
    "report_id": "test-001",
    "report_type": "full_gesi_review",
    "generated_at": "2026-06-27T10:00:00Z",
    "session_id": "test-session",
    "draft_marker": "Draft for human review",
    "metadata": {
        "session_id": "test-session",
        "created_at": "2026-06-27T10:00:00Z",
        "project_name": "Test Project",
    },
    "findings": [
        {
            "finding_id": "F-001",
            "visibility": "external-safe",
            "dimension": "sex",
            "severity": "moderate",
            "narrative_text": "Test finding.",
        }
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
    "programme_context": {"project_name": "Test Project"},
    "executive_summary": "Test executive summary.",
    "data_limitations": ["Data collected over one quarter only."],
    "safe_claims_bank": [],
    "human_review_checklist": ["Verify findings with programme team."],
    "output_metadata": {"title": "Test GESI Review", "audience": "internal"},
}


def _make_workspace(tmp_path: pathlib.Path) -> pathlib.Path:
    """Create a minimal workspace with required handoff and stage-output files."""
    ws = tmp_path / "test_workspace"
    ws.mkdir()

    handoffs = ws / "handoffs"
    handoffs.mkdir()

    stage_outputs = ws / "stage-outputs"
    stage_outputs.mkdir()

    intake_dir = ws / "intake"
    intake_dir.mkdir()

    # Minimal interpretation.json handoff
    interpretation = {
        "handoff_metadata": {"stage": "interpretation"},
        "executive_summary": "Test review summary. 3 blocked findings were identified.",
    }
    (handoffs / "interpretation.json").write_text(json.dumps(interpretation))

    # findings.json with visibility
    findings = [
        {"finding_id": "F-001", "visibility": "external-safe", "dimension": "sex"},
        {"finding_id": "F-002", "visibility": "internal-only", "dimension": "disability"},
        {"finding_id": "F-003", "visibility": "blocked", "dimension": "caste"},
    ]
    (stage_outputs / "findings.json").write_text(json.dumps(findings))

    # safe_claim_bank.json
    claims = [
        {"claim_id": "C-001", "claim_status": "safe_for_external"},
        {"claim_id": "C-002", "claim_status": "internal_only"},
        {"claim_id": "C-003", "claim_status": "blocked"},
    ]
    (stage_outputs / "safe_claim_bank.json").write_text(json.dumps(claims))

    # recommendations.json
    (stage_outputs / "recommendations.json").write_text(json.dumps([]))

    # action_matrix.json
    (stage_outputs / "action_matrix.json").write_text(json.dumps([]))

    # intake.json
    (intake_dir / "intake.json").write_text(json.dumps({"project_name": "Test"}))

    # safety_review.json handoff
    (handoffs / "safety_review.json").write_text(
        json.dumps({"suppression_log_path": "/tmp/suppression.log"})
    )

    return ws


# ---------------------------------------------------------------------------
# Un-skipped tests (previously @pytest.mark.skip)
# ---------------------------------------------------------------------------


def test_build_report_json_returns_dict(tmp_path):
    """Verify build_report_json returns a dict with required keys."""
    from report_json_builder import build_report_json

    ws = _make_workspace(tmp_path)
    result = build_report_json(str(ws), "full_gesi_review")

    assert isinstance(result, dict)
    assert "report_type" in result
    assert result["report_type"] == "full_gesi_review"
    assert "draft_marker" in result
    assert result["draft_marker"] == "Draft for human review"
    assert "report_id" in result
    assert "generated_at" in result
    assert "session_id" in result
    assert "findings" in result
    assert isinstance(result["findings"], list)
    assert "recommendations" in result
    assert isinstance(result["recommendations"], list)
    assert "human_review_checklist" in result
    assert isinstance(result["human_review_checklist"], list)


def test_validate_report_json_valid_report():
    """Verify validate_report_json returns valid=True for a compliant report."""
    from report_json_builder import validate_report_json

    result = validate_report_json(MINIMAL_REPORT_JSON)
    assert result["valid"] is True
    assert result["errors"] == []


def test_build_report_json_includes_human_review_required(tmp_path):
    """Verify build_report_json always includes human_review_checklist."""
    from report_json_builder import build_report_json

    ws = _make_workspace(tmp_path)
    result = build_report_json(str(ws), "full_gesi_review")

    assert "human_review_checklist" in result
    assert isinstance(result["human_review_checklist"], list)


def test_build_report_json_donor_annex_type(tmp_path):
    """Verify build_report_json with donor_inclusion_annex type returns correct report_type."""
    from report_json_builder import build_report_json

    ws = _make_workspace(tmp_path)
    result = build_report_json(str(ws), "donor_inclusion_annex")

    assert result["report_type"] == "donor_inclusion_annex"
    assert result["draft_marker"] == "Draft for human review"


# ---------------------------------------------------------------------------
# New tests — visibility filtering, validation, error handling
# ---------------------------------------------------------------------------


def test_filter_findings_excludes_blocked():
    """Verify filter_findings never returns blocked findings."""
    from report_json_builder import filter_findings

    findings = [
        {"finding_id": "F1", "visibility": "blocked"},
        {"finding_id": "F2", "visibility": "external-safe"},
    ]
    result = filter_findings(findings, "full_gesi_review")
    assert len(result) == 1
    assert result[0]["finding_id"] == "F2"


def test_filter_findings_external_only_for_donor():
    """Verify filter_findings excludes internal-only for donor_inclusion_annex."""
    from report_json_builder import filter_findings

    findings = [
        {"finding_id": "F1", "visibility": "external-safe"},
        {"finding_id": "F2", "visibility": "internal-only"},
    ]
    result = filter_findings(findings, "donor_inclusion_annex")
    assert len(result) == 1
    assert result[0]["finding_id"] == "F1"


def test_validate_report_json_missing_draft_marker():
    """Verify validate_report_json catches missing draft_marker."""
    from report_json_builder import validate_report_json

    minimal_no_draft = {k: v for k, v in MINIMAL_REPORT_JSON.items() if k != "draft_marker"}
    result = validate_report_json(minimal_no_draft)
    assert result["valid"] is False
    assert len(result["errors"]) > 0


def test_build_report_json_invalid_type_raises():
    """Verify build_report_json raises ValueError on unknown report_type."""
    from report_json_builder import build_report_json

    with pytest.raises(ValueError, match="not in REPORT_TYPES"):
        build_report_json("/tmp", "invalid_type")

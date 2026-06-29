"""
test_interpretation_hook.py — Tests for interpretation_hook.py (Phase 5 implementation).

Covers FIND-02 and integration tests:
- Analysis gate check blocks when analysis handoff missing or corrupted
- Phase 4 output loading from workspace
- Field status cross-reference (D-27) visibility capping
- Visibility rollup (D-24) with mixed-visibility children
- All-weak edge case (D-23) detection
- Handoff writing through handoff_store
- CLI integration with tmp_path workspace
- Output file creation in stage-outputs/
"""
import json
import pathlib
import subprocess
import sys
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "hooks"))


# ─── Helper fixtures ─────────────────────────────────────────────────────


@pytest.fixture
def mock_workspace(tmp_path):
    """Create a minimal Phase 5 workspace with mock Phase 4 outputs."""
    ws = tmp_path / "workspace"
    ws.mkdir()

    # Create handoffs directory
    handoffs = ws / "handoffs"
    handoffs.mkdir()

    # Create stage-outputs directory
    stage_outputs = ws / "stage-outputs"
    stage_outputs.mkdir()

    # Create mock analysis handoff
    analysis_handoff = {
        "handoff_metadata": {
            "stage": "analysis",
            "created_at": "2026-06-27T00:00:00Z",
            "version": "1.0.0",
            "session_id": "test-session-001",
            "schema_version": "2020-12",
        },
        "status": "complete",
        "blocked": False,
        "inputs_used": [],
        "outputs_created": [],
        "key_findings": [{"finding": "Analysis complete.", "confidence": "high"}],
        "warnings": [],
        "hard_stops": [],
        "missing_prerequisites": [],
        "next_stage_recommendation": {
            "stage": "interpretation",
            "action": "continue",
            "rationale": "Analysis complete.",
        },
        "human_questions": [],
        "next_stage_context": {
            "paths": [],
            "key_findings": [],
            "warnings": [],
            "unresolved_gaps": [],
            "safety_constraints": [],
            "allowed_output_modes": ["internal"],
            "recommendation": "Ready for interpretation.",
            "intake_path": "stage-outputs/intake.json",
        },
        "validation": {
            "required_files_present": True,
            "schemas_validated": True,
            "expected_artifacts_validated": True,
            "validated_at": "2026-06-27T00:00:00Z",
            "errors": [],
        },
    }
    (handoffs / "analysis.json").write_text(json.dumps(analysis_handoff, indent=2))

    # Create mock disagg_review.json
    disagg_review = {
        "session_id": "test-session-001",
        "dimension_checks": [
            {
                "dimension": "sex",
                "status": "reportable",
                "completeness_score": 0.95,
            },
            {
                "dimension": "age",
                "status": "reportable",
                "completeness_score": 0.88,
            },
            {
                "dimension": "caste",
                "status": "blocked",
                "completeness_score": 0.45,
            },
        ],
        "blocked_dimensions": ["caste"],
        "overall_completeness_score": 0.76,
    }
    (stage_outputs / "disagg_review.json").write_text(json.dumps(disagg_review, indent=2))

    # Create mock equity_analysis.json
    equity_analysis = {
        "session_id": "test-session-001",
        "groups": [],
        "equity_gaps": [
            {
                "dimension": "sex",
                "indicator": "participation",
                "group_label": "sex=female",
                "count": 30,
                "parity_ratio": 0.65,
                "gap_severity": "moderate",
                "baseline_group": "sex=male",
                "baseline_count": 55,
                "is_suppressed": False,
                "denominator": "30 of 85",
                "numerator": "30",
            },
            {
                "dimension": "age",
                "indicator": "completion",
                "group_label": "age=18-25",
                "count": 12,
                "parity_ratio": 0.85,
                "gap_severity": "marginal",
                "baseline_group": "age=26-45",
                "baseline_count": 40,
                "is_suppressed": False,
                "denominator": "12 of 70",
                "numerator": "12",
            },
        ],
        "suppression_applied": True,
        "skipped_dimensions": [],
        "analysis_warnings": [],
    }
    (stage_outputs / "equity_analysis.json").write_text(json.dumps(equity_analysis, indent=2))

    # Create mock intersection_review.json
    intersection_review = {
        "session_id": "test-session-001",
        "dimension_pairs_checked": [["sex", "age"]],
        "intersection_findings": [
            {
                "dimension_x": "sex",
                "dimension_y": "age",
                "group_label_x": "female",
                "group_label_y": "18-25",
                "count": 8,
                "parity_ratio": 0.72,
                "is_suppressed": False,
                "visibility": "internal-only",
            },
        ],
        "intersection_cells": [],
        "suppressed_cell_count": 0,
        "blocked_combinations": [],
        "sensitivity_matrix_applied": True,
        "stricter_threshold_applied": False,
        "visibility": "external_safe",
    }
    (stage_outputs / "intersection_review.json").write_text(json.dumps(intersection_review, indent=2))

    # Create mock intake.json
    intake = {
        "session_id": "test-session-001",
        "completeness_scores": {
            "sex": 0.95,
            "age": 0.88,
            "caste": 0.45,
        },
        "self_reported_data": False,
        "organisation_context": {
            "sector": "education",
            "country": "Testland",
        },
    }
    (stage_outputs / "intake.json").write_text(json.dumps(intake, indent=2))

    # Create mock restricted_fields.json (Phase 3)
    restricted_fields = {
        "caste": {
            "output_status": "internal_only",
            "description": "Caste data requires internal-only handling",
        },
        "religion": {
            "output_status": "internal_only",
            "description": "Religion data requires internal-only handling",
        },
    }
    (stage_outputs / "restricted_fields.json").write_text(json.dumps(restricted_fields, indent=2))

    return ws


# ─── Analysis Gate Tests ────────────────────────────────────────────────


def test_analysis_gate_missing_handoff(tmp_path):
    """Analysis gate returns blocked dict when handoffs/analysis.json is missing."""
    from interpretation_hook import _check_analysis_gate

    ws = tmp_path / "empty_workspace"
    ws.mkdir()
    (ws / "handoffs").mkdir()

    result = _check_analysis_gate(str(ws))
    assert result is not None
    assert result["status"] == "blocked"
    assert result["blocked"] is True
    assert any(
        mp["code"] == "MISSING_ANALYSIS_HANDOFF"
        for mp in result.get("missing_prerequisites", [])
    )


def test_analysis_gate_passes(mock_workspace):
    """Analysis gate returns None when valid analysis handoff exists."""
    from interpretation_hook import _check_analysis_gate

    result = _check_analysis_gate(str(mock_workspace))
    assert result is None


def test_analysis_gate_corrupt_handoff(tmp_path):
    """Analysis gate returns failed when handoffs/analysis.json is corrupt."""
    from interpretation_hook import _check_analysis_gate

    ws = tmp_path / "corrupt_workspace"
    ws.mkdir()
    handoffs = ws / "handoffs"
    handoffs.mkdir()
    (handoffs / "analysis.json").write_text("not valid json{{{")

    result = _check_analysis_gate(str(ws))
    assert result is not None
    assert result["status"] == "failed"
    assert result["blocked"] is True


def test_analysis_gate_blocked_handoff(tmp_path):
    """Analysis gate returns blocked when handoff has blocked=True."""
    from interpretation_hook import _check_analysis_gate

    ws = tmp_path / "blocked_workspace"
    ws.mkdir()
    handoffs = ws / "handoffs"
    handoffs.mkdir()

    blocked_handoff = {
        "status": "blocked",
        "blocked": True,
        "hard_stops": [{"code": "ANALYSIS_BLOCKED", "severity": "critical",
                        "message": "Analysis blocked.", "blocks": ["interpretation"],
                        "next_user_action": "Resolve."}],
    }
    (handoffs / "analysis.json").write_text(json.dumps(blocked_handoff, indent=2))

    result = _check_analysis_gate(str(ws))
    assert result is not None
    assert result["blocked"] is True


# ─── Phase 4 Output Loading Tests ────────────────────────────────────────


def test_load_phase4_outputs(mock_workspace):
    """_load_phase4_outputs reads the correct files from mock workspace."""
    from interpretation_hook import _load_phase4_outputs, _workspace_path

    ws = _workspace_path(str(mock_workspace))
    outputs = _load_phase4_outputs(ws)

    assert "analysis_handoff" in outputs
    assert outputs["analysis_handoff"]["handoff_metadata"]["session_id"] == "test-session-001"

    assert "disagg_review" in outputs
    assert len(outputs["disagg_review"].get("dimension_checks", [])) == 3

    assert "equity_analysis" in outputs
    assert len(outputs["equity_analysis"].get("equity_gaps", [])) == 2

    assert "intersection_review" in outputs
    assert len(outputs["intersection_review"].get("intersection_findings", [])) == 1


# ─── Field Status Cross-Reference (D-27) Tests ───────────────────────────


def test_cross_reference_field_status_caps_caste():
    """D-27: A finding about a highly_sensitive dimension gets visibility capped."""
    from interpretation_hook import _cross_reference_field_status

    restricted_fields = {
        "caste": {"output_status": "internal_only"},
    }

    findings = [
        {
            "finding_id": "F-001",
            "dimension": "caste",
            "visibility": "external-safe",
        },
        {
            "finding_id": "F-002",
            "dimension": "sex",
            "visibility": "external-safe",
        },
    ]

    capped = _cross_reference_field_status(findings, restricted_fields)

    # Caste finding should be capped to internal-only
    caste_finding = [f for f in capped if f["finding_id"] == "F-001"][0]
    assert caste_finding["visibility"] == "internal-only"

    # Sex finding should remain external-safe
    sex_finding = [f for f in capped if f["finding_id"] == "F-002"][0]
    assert sex_finding["visibility"] == "external-safe"


def test_cross_reference_field_status_empty_restricted():
    """D-27: When restricted_fields is empty, findings are unchanged."""
    from interpretation_hook import _cross_reference_field_status

    findings = [
        {"finding_id": "F-001", "dimension": "caste", "visibility": "external-safe"},
    ]
    capped = _cross_reference_field_status(findings, {})
    assert capped[0]["visibility"] == "external-safe"


def test_cross_reference_field_status_blocked_field():
    """D-27: A field with output_status=blocked results in blocked visibility."""
    from interpretation_hook import _cross_reference_field_status

    restricted_fields = {
        "religion": {"output_status": "blocked"},
    }

    findings = [
        {
            "finding_id": "F-001",
            "dimension": "religion",
            "visibility": "external-safe",
        },
    ]

    capped = _cross_reference_field_status(findings, restricted_fields)
    assert capped[0]["visibility"] == "blocked"


# ─── Visibility Rollup (D-24) Tests ─────────────────────────────────────


def test_rollup_summary_visibility_most_restrictive():
    """D-24: Summary visibility returns the most restrictive among children."""
    from interpretation_hook import _rollup_summary_visibility

    child_findings = [
        {"finding_id": "F-001", "visibility": "external-safe"},
        {"finding_id": "F-002", "visibility": "internal-only"},
        {"finding_id": "F-003", "visibility": "external-safe"},
    ]

    result = _rollup_summary_visibility(child_findings)
    assert result == "internal-only"


def test_rollup_summary_visibility_blocked_child():
    """D-24: Blocked child produces blocked summary text."""
    from interpretation_hook import _rollup_summary_visibility

    child_findings = [
        {"finding_id": "F-001", "visibility": "external-safe"},
        {"finding_id": "F-002", "visibility": "blocked"},
        {"finding_id": "F-003", "visibility": "internal-only"},
    ]

    result = _rollup_summary_visibility(child_findings)
    assert "blocked" in result


def test_rollup_summary_visibility_all_external():
    """D-24: All external-safe children produce external-safe rollup."""
    from interpretation_hook import _rollup_summary_visibility

    child_findings = [
        {"finding_id": "F-001", "visibility": "external-safe"},
        {"finding_id": "F-002", "visibility": "external-safe"},
    ]

    result = _rollup_summary_visibility(child_findings)
    assert result == "external-safe"


def test_rollup_summary_visibility_empty():
    """D-24: Empty children return external-safe default."""
    from interpretation_hook import _rollup_summary_visibility

    result = _rollup_summary_visibility([])
    assert result == "external-safe"


# ─── All-Weak Edge Case (D-23) Tests ────────────────────────────────────


def test_check_all_weak_true():
    """D-23: Returns True when every finding has weak or absent evidence_strength."""
    from interpretation_hook import _check_all_weak

    findings = [
        {"finding_id": "F-001", "evidence_strength": "weak"},
        {"finding_id": "F-002", "evidence_strength": "absent"},
        {"finding_id": "F-003", "evidence_strength": "weak"},
    ]

    assert _check_all_weak(findings) is True


def test_check_all_weak_false():
    """D-23: Returns False when at least one finding has strong or moderate evidence."""
    from interpretation_hook import _check_all_weak

    findings = [
        {"finding_id": "F-001", "evidence_strength": "weak"},
        {"finding_id": "F-002", "evidence_strength": "strong"},
    ]

    assert _check_all_weak(findings) is False


def test_check_all_weak_empty():
    """D-23: Returns False for empty findings list."""
    from interpretation_hook import _check_all_weak

    assert _check_all_weak([]) is False


# ─── Handoff Writing Tests ──────────────────────────────────────────────


def test_handoff_written_through_handoff_store(tmp_path):
    """Verify handoff is written through handoff_store.write_handoff with stage='interpretation'."""
    from interpretation_hook import _build_interpretation_handoff
    import handoff_store

    ws = tmp_path / "handoff_test_workspace"
    ws.mkdir()
    stage_outputs = ws / "stage-outputs"
    stage_outputs.mkdir()

    # Create a finding file so outputs_created is non-empty
    test_finding = [{"finding_id": "F-001", "dimension": "sex", "visibility": "external-safe"}]
    (stage_outputs / "findings.json").write_text(json.dumps(test_finding))

    handoff = _build_interpretation_handoff(
        ws=ws,
        session_id="test-session-001",
        findings=test_finding,
        safe_claim_bank=[],
        recommendations=[],
        action_matrix=[],
        claim_check_report=[],
        warnings=[],
        hard_stops=[],
        missing_prerequisites=[],
        overall_status="complete",
        is_blocked=False,
        key_findings=[{"finding": "Test finding.", "confidence": "high"}],
        human_questions=[],
        safety_constraints=[],
        allowed_output_modes=["internal"],
        is_all_weak=False,
    )

    # Write through handoff_store
    result_path = handoff_store.write_handoff("interpretation", handoff, str(ws))
    assert result_path is not None

    # Verify the handoff file exists
    handoff_file = ws / "handoffs" / "interpretation.json"
    assert handoff_file.exists()

    # Verify the content
    written = json.loads(handoff_file.read_text())
    assert written["handoff_metadata"]["stage"] == "interpretation"


# ─── CLI Integration Tests ──────────────────────────────────────────────


def test_cli_blocks_when_analysis_missing(tmp_path):
    """CLI returns blocked result when analysis handoff is missing."""
    ws = tmp_path / "cli_empty"
    ws.mkdir()
    (ws / "handoffs").mkdir()

    hook_script = pathlib.Path(__file__).parent.parent / "hooks" / "interpretation_hook.py"

    result = subprocess.run(
        [sys.executable, str(hook_script), "--workspace-path", str(ws)],
        capture_output=True, text=True, timeout=15,
    )
    output = json.loads(result.stdout.strip())
    assert output["status"] == "blocked"
    assert output["blocked"] is True


def test_cli_produces_valid_json(mock_workspace):
    """CLI produces valid JSON result with status field for a valid workspace."""
    hook_script = pathlib.Path(__file__).parent.parent / "hooks" / "interpretation_hook.py"

    result = subprocess.run(
        [sys.executable, str(hook_script), "--workspace-path", str(mock_workspace)],
        capture_output=True, text=True, timeout=15,
    )
    output = json.loads(result.stdout.strip())
    assert "status" in output
    assert "stage" in output
    assert "output_files" in output
    # Should not be blocked since we have valid analysis handoff
    assert output.get("blocked") is not True


def test_cli_creates_output_files(mock_workspace):
    """CLI creates all expected output files in stage-outputs/."""
    hook_script = pathlib.Path(__file__).parent.parent / "hooks" / "interpretation_hook.py"

    result = subprocess.run(
        [sys.executable, str(hook_script), "--workspace-path", str(mock_workspace)],
        capture_output=True, text=True, timeout=15,
    )
    output = json.loads(result.stdout.strip())
    assert output["status"] in ("complete", "partial")

    # Verify all output files were created
    expected_files = [
        "findings.json",
        "safe_claim_bank.json",
        "recommendations.json",
        "action_matrix.json",
        "claim_check_report.json",
    ]
    for fname in expected_files:
        fpath = mock_workspace / "stage-outputs" / fname
        assert fpath.exists(), f"Expected output file {fname} not found"
        content = json.loads(fpath.read_text())
        assert content is not None, f"Output file {fname} is empty or not valid JSON"


def test_cli_all_weak_edge_case(tmp_path):
    """CLI handles all-weak edge case — produces empty claim bank and data collection recs."""
    ws = tmp_path / "all_weak_workspace"
    ws.mkdir()

    # Create handoffs with valid analysis
    handoffs = ws / "handoffs"
    handoffs.mkdir()
    analysis_handoff = {
        "handoff_metadata": {"stage": "analysis", "created_at": "2026-06-27T00:00:00Z",
                             "version": "1.0.0", "session_id": "test-weak-001"},
        "status": "complete", "blocked": False, "inputs_used": [], "outputs_created": [],
        "key_findings": [], "warnings": [], "hard_stops": [], "missing_prerequisites": [],
        "next_stage_recommendation": {"stage": "interpretation", "action": "continue",
                                       "rationale": "Analysis complete."},
        "human_questions": [], "next_stage_context": {
            "paths": [], "key_findings": [], "warnings": [],
            "unresolved_gaps": [], "safety_constraints": [],
            "allowed_output_modes": ["internal"],
            "recommendation": "Ready for interpretation.",
        },
        "validation": {"required_files_present": True, "schemas_validated": True,
                        "expected_artifacts_validated": True,
                        "validated_at": "2026-06-27T00:00:00Z", "errors": []},
    }
    (handoffs / "analysis.json").write_text(json.dumps(analysis_handoff, indent=2))

    # Create stage-outputs with all weak/absent data
    stage_outputs = ws / "stage-outputs"
    stage_outputs.mkdir()

    # All dimensions blocked (weak evidence)
    disagg_review = {
        "session_id": "test-weak-001",
        "dimension_checks": [
            {"dimension": "sex", "status": "blocked", "completeness_score": 0.35},
            {"dimension": "age", "status": "blocked", "completeness_score": 0.20},
        ],
        "blocked_dimensions": ["sex", "age"],
        "overall_completeness_score": 0.27,
    }
    (stage_outputs / "disagg_review.json").write_text(json.dumps(disagg_review, indent=2))

    # No equity gaps (all blocked)
    equity_analysis = {
        "session_id": "test-weak-001",
        "groups": [], "equity_gaps": [],
        "suppression_applied": True, "skipped_dimensions": ["All dimensions blocked"],
        "analysis_warnings": [],
    }
    (stage_outputs / "equity_analysis.json").write_text(json.dumps(equity_analysis, indent=2))

    # No intersection findings
    intersection_review = {
        "session_id": "test-weak-001",
        "dimension_pairs_checked": [],
        "intersection_findings": [],
        "intersection_cells": [],
        "suppressed_cell_count": 0,
        "blocked_combinations": [],
        "sensitivity_matrix_applied": True,
        "stricter_threshold_applied": False,
        "visibility": "external_safe",
    }
    (stage_outputs / "intersection_review.json").write_text(json.dumps(intersection_review, indent=2))

    # Mock intake
    intake = {
        "session_id": "test-weak-001",
        "completeness_scores": {"sex": 0.35, "age": 0.20},
        "self_reported_data": False,
    }
    (stage_outputs / "intake.json").write_text(json.dumps(intake, indent=2))

    # Mock restricted_fields
    restricted_fields = {"caste": {"output_status": "internal_only"}}
    (stage_outputs / "restricted_fields.json").write_text(json.dumps(restricted_fields, indent=2))

    hook_script = pathlib.Path(__file__).parent.parent / "hooks" / "interpretation_hook.py"

    result = subprocess.run(
        [sys.executable, str(hook_script), "--workspace-path", str(ws)],
        capture_output=True, text=True, timeout=15,
    )
    output = json.loads(result.stdout.strip())
    assert "all_weak_detected" in output
    assert output["all_weak_detected"] is True

    # Verify claim bank is effectively empty (blocked due to all-weak)
    claim_bank_path = ws / "stage-outputs" / "safe_claim_bank.json"
    if claim_bank_path.exists():
        claim_bank = json.loads(claim_bank_path.read_text())
        assert all(c.get("claim_status") == "blocked" for c in claim_bank)


# ─── Helper Function Tests ──────────────────────────────────────────────


def test_workspace_path_resolves():
    """_workspace_path resolves paths correctly."""
    from interpretation_hook import _workspace_path
    resolved = _workspace_path(".")
    assert resolved.is_absolute()
    assert resolved.exists()


def test_load_json_handles_missing(tmp_path):
    """_load_json returns None for missing files."""
    from interpretation_hook import _load_json
    missing = tmp_path / "nonexistent.json"
    result = _load_json(missing)
    assert result is None


def test_load_json_handles_corrupt(tmp_path):
    """_load_json returns None for corrupt JSON."""
    from interpretation_hook import _load_json
    corrupt = tmp_path / "corrupt.json"
    corrupt.write_text("{invalid")
    result = _load_json(corrupt)
    assert result is None

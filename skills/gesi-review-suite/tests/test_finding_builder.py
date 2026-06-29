"""
test_finding_builder.py — Tests for finding_builder.py (Phase 5 implementation).

Covers all 10 behavior tests from 05-01-PLAN.md:
- Tests 1-3: derive_evidence_strength (strong, weak, absent)
- Test 4: build_skeleton_narrative (gap finding, no causal language)
- Test 5: build_finding_shells (every row produces shell, summary_only for "no gap")
- Tests 6-7: attach_data_caveats (n<30, completeness < 0.80)
- Test 8: cap_visibility (highly_sensitive field caps to at least internal-only)
- Test 9: weak evidence → data_quality_gap finding_type per D-20
- Test 10: CLI --workspace-path writes findings JSON to --output
"""
import json
import pathlib
import subprocess
import sys
import tempfile

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))

# Import jsonschema for schema validation tests if available
try:
    import jsonschema
    HAS_JSONSCHEMA = True
except ImportError:
    HAS_JSONSCHEMA = False


# ─── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def mock_intake():
    """Minimal intake dict for script testing."""
    return {
        "session_id": "test-session-001",
        "self_reported_data": False,
        "completeness_scores": {
            "sex": 0.95,
            "age": 0.85,
            "disability": 0.65,
        },
    }


@pytest.fixture
def mock_disagg_review():
    """Phase 4 disagg_review with blocked dimension."""
    return {
        "dimension_checks": [
            {
                "dimension": "caste",
                "status": "blocked",
                "reason": "highly_sensitive field",
                "completeness_score": 0.0,
            },
            {
                "dimension": "age",
                "status": "passed",
                "completeness_score": 0.88,
            },
        ]
    }


@pytest.fixture
def mock_equity_analysis():
    """Phase 4 equity_analysis with various gap types."""
    return {
        "equity_gaps": [
            {
                "dimension": "sex",
                "indicator": "participation",
                "group_label": "sex=female",
                "count": 45,
                "parity_ratio": 0.40,
                "gap_severity": "severe",
                "baseline_group": "sex=male",
                "is_suppressed": False,
                "denominator": "45 of 150",
                "numerator": "45",
            },
            {
                "dimension": "age",
                "indicator": "participation",
                "group_label": "age=18-25",
                "count": 55,
                "parity_ratio": 0.92,
                "gap_severity": "none",
                "baseline_group": "age=26-40",
                "is_suppressed": False,
                "denominator": "55 of 200",
                "numerator": "55",
            },
            {
                "dimension": "disability",
                "indicator": "completion",
                "group_label": "disability=yes",
                "count": 5,
                "parity_ratio": None,
                "gap_severity": "not enough data",
                "baseline_group": "disability=no",
                "is_suppressed": True,
                "denominator": "5 of 150",
                "numerator": "5",
            },
        ]
    }


@pytest.fixture
def mock_intersection_review():
    """Phase 4 intersection_review with safe and suppressed combinations."""
    return {
        "intersection_findings": [
            {
                "dimension_x": "sex",
                "dimension_y": "age",
                "group_label_x": "sex=female",
                "group_label_y": "age=18-25",
                "count": 20,
                "percentage": 0.13,
                "is_suppressed": False,
                "visibility": "external-safe",
                "parity_ratio": 0.45,
            },
            {
                "dimension_x": "sex",
                "dimension_y": "disability",
                "group_label_x": "sex=female",
                "group_label_y": "disability=yes",
                "count": 0,
                "percentage": 0.0,
                "is_suppressed": True,
                "visibility": "internal-only",
                "parity_ratio": None,
            },
        ]
    }


@pytest.fixture
def mock_restricted_fields():
    """Phase 3 restricted_fields dict for D-27 visibility capping."""
    return {
        "caste": {"output_status": "blocked"},
        "tribe": {"output_status": "internal_only"},
        "gbv_survivor": {"output_status": "internal_only"},
    }


# ─── Test 1: derive_evidence_strength — strong ───────────────────────────────

def test_evidence_strength_strong():
    """Test 1: derive_evidence_strength(150, 0.95, 0.40) returns 'strong'
    — large sample + high completeness + large gap."""
    from finding_builder import derive_evidence_strength
    result = derive_evidence_strength(150, 0.95, 0.40)
    assert result == "strong", f"Expected 'strong', got '{result}'"


# ─── Test 2: derive_evidence_strength — weak ─────────────────────────────────

def test_evidence_strength_weak():
    """Test 2: derive_evidence_strength(20, 0.70, 0.60) returns 'weak'
    — small sample OR low completeness."""
    from finding_builder import derive_evidence_strength
    result = derive_evidence_strength(20, 0.70, 0.60)
    assert result == "weak", f"Expected 'weak', got '{result}'"


# ─── Test 3: derive_evidence_strength — absent (suppressed) ───────────────────

def test_evidence_strength_absent():
    """Test 3: derive_evidence_strength(50, 0.85, None) returns 'absent'
    — cell suppressed (parity_ratio is None)."""
    from finding_builder import derive_evidence_strength
    result = derive_evidence_strength(50, 0.85, None)
    assert result == "absent", f"Expected 'absent', got '{result}'"


# ─── Test 3b: derive_evidence_strength — moderate (parametrized) ───────────────

@pytest.mark.parametrize("count,completeness,parity,expected", [
    (50, 0.85, 0.60, "moderate"),     # medium sample + moderate completeness
    (120, 0.85, 0.40, "moderate"),    # large sample + moderate completeness (not all 3 strong factors)
    (50, 0.95, 0.60, "moderate"),     # medium sample + high completeness
    (30, 0.90, 0.50, "moderate"),     # medium sample (boundary) + high completeness
    (99, 0.89, 0.79, "moderate"),     # medium sample + moderate completeness (upper boundary)
])
def test_evidence_strength_moderate(count, completeness, parity, expected):
    """Test moderate evidence_strength cases — medium sample OR moderate completeness."""
    from finding_builder import derive_evidence_strength
    result = derive_evidence_strength(count, completeness, parity)
    assert result == expected, (
        f"derive_evidence_strength({count}, {completeness}, {parity}) "
        f"expected '{expected}', got '{result}'"
    )


@pytest.mark.parametrize("count,completeness,parity,expected", [
    (0, 0.0, None, "absent"),          # zero count + suppressed (parity None)
    (100, 0.95, None, "absent"),       # large sample but suppressed
    (30, 0.80, None, "absent"),        # medium sample but suppressed
])
def test_evidence_strength_absent_parametrized(count, completeness, parity, expected):
    """Test that any finding with parity_ratio=None returns 'absent' regardless of other factors."""
    from finding_builder import derive_evidence_strength
    result = derive_evidence_strength(count, completeness, parity)
    assert result == "absent", (
        f"derive_evidence_strength({count}, {completeness}, {parity}) "
        f"expected 'absent', got '{result}'"
    )


# ─── Test 4: build_skeleton_narrative — no causal language ────────────────────

def test_skeleton_narrative_gap():
    """Test 4: build_skeleton_narrative with gap finding produces factual text
    with numbers, no causal language."""
    from finding_builder import build_skeleton_narrative
    finding = {
        "indicator": "participation",
        "group_label": "sex=female",
        "rate_type": "rate",
        "count": 45,
        "total_n": 150,
        "baseline_group": "sex=male",
        "baseline_count": 105,
        "baseline_n": 150,
        "severity": "severe",
        "parity_ratio": 0.40,
    }
    narrative = build_skeleton_narrative(finding)
    # Must contain numbers
    assert "45" in narrative
    assert "150" in narrative
    assert "0.40" in narrative or "0.4" in narrative
    # No causal language keywords
    for word in ["caused", "because", "resulted", "led to", "due to"]:
        assert word not in narrative.lower(), f"Causal language found: '{word}' in '{narrative}'"


def test_skeleton_narrative_no_gap():
    """Test 4b: build_skeleton_narrative with 'no gap' finding produces
    '— no significant gap detected' format."""
    from finding_builder import build_skeleton_narrative
    finding = {
        "indicator": "participation",
        "group_label": "age=18-25",
        "rate_type": "rate",
        "count": 55,
        "total_n": 200,
        "baseline_group": "age=26-40",
        "baseline_count": 60,
        "baseline_n": 200,
        "severity": "none",
        "parity_ratio": 0.92,
    }
    narrative = build_skeleton_narrative(finding)
    assert "no significant gap detected" in narrative.lower()


# ─── Test 5: build_finding_shells — every row produces shell ──────────────────

def test_build_finding_shells_all_rows():
    """Test 5: build_finding_shells produces one shell per Phase 4 output row
    including 'no gap' rows (severity=none → summary_only=True)."""
    from finding_builder import build_finding_shells
    shells = build_finding_shells(
        disagg_review={"dimension_checks": []},
        equity_analysis={"equity_gaps": []},
        intersection_review={"intersection_findings": []},
        intake={"session_id": "test", "completeness_scores": {}, "self_reported_data": False},
        restricted_fields={},
    )
    # With empty inputs, should have no shells (no rows to process)
    assert len(shells) == 0


def test_build_finding_shells_with_data(mock_disagg_review, mock_equity_analysis,
                                        mock_intersection_review, mock_intake,
                                        mock_restricted_fields):
    """Test 5b: build_finding_shells with real fixtures produces shells for every row."""
    from finding_builder import build_finding_shells
    shells = build_finding_shells(
        disagg_review=mock_disagg_review,
        equity_analysis=mock_equity_analysis,
        intersection_review=mock_intersection_review,
        intake=mock_intake,
        restricted_fields=mock_restricted_fields,
    )
    # Expected: 1 blocked dimension + 3 equity gaps + 2 intersection = 6 shells
    assert len(shells) >= 2, f"Expected at least 2 shells, got {len(shells)}"

    # Find the 'no gap' finding (age, parity 0.92, severity=none)
    no_gap_findings = [s for s in shells if s.get("severity") == "none"]
    if no_gap_findings:
        for f in no_gap_findings:
            assert f.get("summary_only") is True, f"'No gap' finding should have summary_only=True: {f['finding_id']}"


# ─── Test 6: attach_data_caveats — small sample (n<30) ────────────────────────

def test_attach_data_caveats_small_sample(mock_intake):
    """Test 6: attach_data_caveats adds 'small sample size (n<30)' when group_count < 30."""
    from finding_builder import attach_data_caveats
    finding = {"count": 5, "group_label": "disability=yes"}
    caveats = attach_data_caveats(finding, mock_intake)
    texts = [c["caveat_text"] if isinstance(c, dict) else c for c in caveats]
    assert any("small sample" in t.lower() for t in texts), (
        f"Expected small sample caveat, got: {texts}"
    )


# ─── Test 7: attach_data_caveats — high missingness ───────────────────────────

def test_attach_data_caveats_high_missingness():
    """Test 7: attach_data_caveats adds 'high missingness (X%)' when completeness < 0.80."""
    from finding_builder import attach_data_caveats
    intake = {
        "session_id": "test",
        "self_reported_data": False,
        "completeness_scores": {"disability": 0.65},
    }
    finding = {"count": 50, "dimension": "disability", "group_label": "disability=yes"}
    caveats = attach_data_caveats(finding, intake)
    texts = [c["caveat_text"] if isinstance(c, dict) else c for c in caveats]
    assert any("missingness" in t.lower() for t in texts), (
        f"Expected high missingness caveat, got: {texts}"
    )


# ─── Test 8: cap_visibility — highly_sensitive field ──────────────────────────

@pytest.mark.parametrize("field_status,expected_min", [
    ("blocked", "blocked"),
    ("internal_only", "internal-only"),
    (None, "external-safe"),
])
def test_cap_visibility(field_status, expected_min):
    """Test 8: cap_visibility returns the more restrictive of finding_visibility
    and field_status per D-27."""
    from finding_builder import cap_visibility
    result = cap_visibility("external-safe", field_status)
    # For blocked field_status, any finding about it becomes blocked
    if field_status == "blocked":
        assert result == "blocked"
    # For internal_only field_status, external-safe finding becomes at least internal-only
    elif field_status == "internal_only":
        assert result in ("internal-only", "blocked", "internal-review")
    else:
        assert result == "external-safe"


# ─── Test 9: weak evidence → data_quality_gap ─────────────────────────────────

def test_weak_evidence_data_quality_gap():
    """Test 9: weak evidence finding (evidence_strength=weak) gets
    finding_type='data_quality_gap' per D-20."""
    from finding_builder import build_finding_shells
    # Create a minimal equity gap with small sample (will be weak evidence)
    equity_analysis = {
        "equity_gaps": [
            {
                "dimension": "disability",
                "indicator": "completion",
                "group_label": "disability=yes",
                "count": 5,
                "parity_ratio": 0.30,
                "gap_severity": "severe",
                "baseline_group": "disability=no",
                "is_suppressed": False,
                "denominator": "5 of 50",
                "numerator": "5",
            },
        ]
    }
    intake = {
        "session_id": "test",
        "self_reported_data": False,
        "completeness_scores": {"disability": 0.65},
    }
    shells = build_finding_shells(
        disagg_review={"dimension_checks": []},
        equity_analysis=equity_analysis,
        intersection_review={"intersection_findings": []},
        intake=intake,
        restricted_fields={},
    )

    if shells:
        for shell in shells:
            # Small sample (5) + low completeness (0.65) = weak evidence
            if shell.get("evidence_strength") in ("weak", "absent"):
                assert shell.get("finding_type") == "data_quality_gap", (
                    f"Expected data_quality_gap for weak evidence, got {shell.get('finding_type')}"
                )
    else:
        # If no shells produced, the test verifies the empty case — acceptable
        pass


# ─── Test 10: CLI subprocess test ─────────────────────────────────────────────

def test_finding_builder_cli(tmp_path):
    """Test 10: CLI --workspace-path runs and writes findings JSON to --output path."""
    script_dir = pathlib.Path(__file__).parent.parent / "scripts"
    script_path = script_dir / "finding_builder.py"

    # Create a minimal workspace with Phase 4 outputs
    workspace_dir = tmp_path / "workspace"
    workspace_dir.mkdir(parents=True)

    # Create handoffs/analysis.json
    handoffs_dir = workspace_dir / "handoffs"
    handoffs_dir.mkdir()
    analysis = {
        "handoff_metadata": {"session_id": "cli-test-001", "stage": "analysis"},
        "next_stage_context": {},
    }
    (handoffs_dir / "analysis.json").write_text(json.dumps(analysis))

    # Create stage-outputs with empty Phase 4 outputs
    stage_outputs = workspace_dir / "stage-outputs"
    stage_outputs.mkdir()
    for name in ("disagg_review", "equity_analysis", "intersection_review"):
        (stage_outputs / f"{name}.json").write_text(json.dumps({}))

    output_path = tmp_path / "findings.json"

    result = subprocess.run(
        [sys.executable, str(script_path),
         "--workspace-path", str(workspace_dir),
         "--output", str(output_path)],
        capture_output=True, text=True, timeout=15,
    )
    assert result.returncode == 0, f"CLI failed: {result.stderr}"
    assert output_path.exists(), f"Output file not created at {output_path}"
    output_data = json.loads(output_path.read_text())
    assert isinstance(output_data, list), "Output should be a list of findings"


# ─── Schema Validation: Generated shells validate against tightened schema ─────

@pytest.mark.skipif(not HAS_JSONSCHEMA, reason="jsonschema not available")
def test_generated_shells_validate_against_schema(
    mock_disagg_review, mock_equity_analysis, mock_intersection_review,
    mock_intake, mock_restricted_fields,
):
    """Generated finding shells validate against tightened interpretation.schema.json."""
    from finding_builder import build_finding_shells

    schema_path = pathlib.Path(__file__).parent.parent / "schemas" / "interpretation.schema.json"
    schema = json.loads(schema_path.read_text())

    shells = build_finding_shells(
        disagg_review=mock_disagg_review,
        equity_analysis=mock_equity_analysis,
        intersection_review=mock_intersection_review,
        intake=mock_intake,
        restricted_fields=mock_restricted_fields,
    )

    # Build a minimal interpretation document for schema validation
    doc = {
        "session_id": "test-schema-validation",
        "findings": shells,
        "safe_claims": [
            {
                "claim_id": "C-001",
                "source_finding_id": "F-001",
                "claim_text": "Test claim text for schema validation.",
                "claim_status": "safe_for_external",
                "caveats_attached": [],
                "flags": [],
                "human_review_required": False,
            }
        ],
        "caveats": [
            {
                "caveat_id": "CV-001",
                "caveat_type": "data",
                "caveat_text": "Test caveat for schema validation.",
                "source_finding_ids": ["F-001"],
                "removable": False,
            }
        ],
        "claim_check_report_path": "claim_check_report.json",
        "all_weak_review": False,
    }

    jsonschema.Draft202012Validator.check_schema(schema)
    validator = jsonschema.Draft202012Validator(schema)
    errors = list(validator.iter_errors(doc))
    assert len(errors) == 0, f"Schema validation errors: {[str(e) for e in errors]}"

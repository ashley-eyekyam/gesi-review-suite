"""
test_equity_gap.py — Tests for equity_gap.py (Phase 4 implementation).

Covers all 12 behavior tests from 04-02-PLAN.md:
- Tests 1-4: calculate_parity_ratio (normal, perfect parity, zero baseline, zero total)
- Tests 5-9: classify_gap_severity (all D-06 tiers + D-15 suppression override)
- Tests 10-12: calculate_equity_gaps (baseline auto-detect, inline denominators, CLI)
"""
import json
import pathlib
import subprocess
import sys
import tempfile
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))


# ─── calculate_parity_ratio tests ────────────────────────────────────────────

def test_parity_ratio_normal_case():
    """Test 1: calculate_parity_ratio(30, 50, 100) returns (0.6, None) — normal case."""
    from equity_gap import calculate_parity_ratio
    ratio, err = calculate_parity_ratio(30, 50, 100)
    assert ratio == 0.6
    assert err is None


def test_parity_ratio_perfect_parity():
    """Test 2: calculate_parity_ratio(50, 50, 100) returns (1.0, None) — perfect parity."""
    from equity_gap import calculate_parity_ratio
    ratio, err = calculate_parity_ratio(50, 50, 100)
    assert ratio == 1.0
    assert err is None


def test_parity_ratio_zero_baseline():
    """Test 3: calculate_parity_ratio(30, 0, 100) returns (None, error string) per D-08."""
    from equity_gap import calculate_parity_ratio
    ratio, err = calculate_parity_ratio(30, 0, 100)
    assert ratio is None
    assert err is not None
    assert "zero" in err.lower()


def test_parity_ratio_zero_total():
    """Test 4: calculate_parity_ratio(0, 0, 0) returns (None, error string) per D-08."""
    from equity_gap import calculate_parity_ratio
    ratio, err = calculate_parity_ratio(0, 0, 0)
    assert ratio is None
    assert err is not None
    assert "no population" in err.lower()


def test_parity_ratio_zero_baseline_rate():
    """Edge case: baseline_count > 0 but total is 0 (baseline_rate = 0)."""
    from equity_gap import calculate_parity_ratio
    ratio, err = calculate_parity_ratio(0, 5, 0)
    assert ratio is None
    assert err is not None


# ─── classify_gap_severity tests ─────────────────────────────────────────────

def test_gap_severity_none():
    """Test 5: classify_gap_severity(0.98, False, 5) returns 'none'."""
    from equity_gap import classify_gap_severity
    assert classify_gap_severity(0.98, False, 5) == "none"


def test_gap_severity_marginal():
    """Test 6: classify_gap_severity(0.85, False, 5) returns 'marginal'."""
    from equity_gap import classify_gap_severity
    assert classify_gap_severity(0.85, False, 5) == "marginal"


def test_gap_severity_moderate():
    """Test 7: classify_gap_severity(0.55, False, 5) returns 'moderate'."""
    from equity_gap import classify_gap_severity
    assert classify_gap_severity(0.55, False, 5) == "moderate"


def test_gap_severity_severe():
    """Test 8: classify_gap_severity(0.30, False, 5) returns 'severe'."""
    from equity_gap import classify_gap_severity
    assert classify_gap_severity(0.30, False, 5) == "severe"


def test_gap_severity_suppressed_overrides():
    """Test 9: classify_gap_severity(0.85, True, 5) returns 'not enough data' per D-15."""
    from equity_gap import classify_gap_severity
    # Suppression overrides numeric value per D-15
    assert classify_gap_severity(0.85, True, 5) == "not enough data"
    # None parity also returns not enough data
    assert classify_gap_severity(None, False, 5) == "not enough data"


def test_gap_severity_all_tiers():
    """Verify all four D-06 tiers plus 'not enough data' are correct."""
    from equity_gap import classify_gap_severity
    # Boundary: >=0.95 is "none"
    assert classify_gap_severity(0.95, False, 5) == "none"
    assert classify_gap_severity(1.0, False, 5) == "none"
    # Boundary: 0.80-0.94 is "marginal"
    assert classify_gap_severity(0.80, False, 5) == "marginal"
    assert classify_gap_severity(0.94, False, 5) == "marginal"
    # Boundary: 0.50-0.79 is "moderate"
    assert classify_gap_severity(0.50, False, 5) == "moderate"
    assert classify_gap_severity(0.79, False, 5) == "moderate"
    # Boundary: <0.50 is "severe"
    assert classify_gap_severity(0.49, False, 5) == "severe"
    assert classify_gap_severity(0.0, False, 5) == "severe"


# ─── calculate_equity_gaps tests ─────────────────────────────────────────────

def test_equity_gaps_auto_baseline():
    """Test 10: calculate_equity_gaps picks largest group as baseline per D-05."""
    from equity_gap import calculate_equity_gaps

    mock_counts = {
        "dimensions": ["sex"],
        "total_count": 100,
        "groups": [
            {"sex": "female", "group_label": "sex=female", "count": 42,
             "percentage": 0.42, "is_suppressed": False},
            {"sex": "male", "group_label": "sex=male", "count": 58,
             "percentage": 0.58, "is_suppressed": False},
        ],
        "suppression_applied": True,
    }
    result = calculate_equity_gaps(mock_counts)
    assert result["baseline_group"] == "sex=male"  # largest


def test_equity_gaps_inline_denominators():
    """Test 11: calculate_equity_gaps entries include denominator strings per D-16."""
    from equity_gap import calculate_equity_gaps

    mock_counts = {
        "dimensions": ["sex"],
        "total_count": 150,
        "groups": [
            {"sex": "female", "group_label": "sex=female", "count": 42,
             "percentage": 0.28, "is_suppressed": False},
            {"sex": "male", "group_label": "sex=male", "count": 108,
             "percentage": 0.72, "is_suppressed": False},
        ],
        "suppression_applied": False,
    }
    result = calculate_equity_gaps(mock_counts)
    assert len(result["equity_gaps"]) == 2
    for gap in result["equity_gaps"]:
        assert " of " in gap["denominator"], f"Missing ' of ' in: {gap}"
        assert str(gap["count"]) in gap["denominator"], f"Count not in denominator: {gap}"
        assert "denominator" in gap
        assert "numerator" in gap


def test_equity_gaps_explicit_baseline():
    """Verify explicit baseline_group overrides auto-detect."""
    from equity_gap import calculate_equity_gaps

    mock_counts = {
        "dimensions": ["sex"],
        "total_count": 100,
        "groups": [
            {"sex": "female", "group_label": "sex=female", "count": 58,
             "percentage": 0.58, "is_suppressed": False},
            {"sex": "male", "group_label": "sex=male", "count": 42,
             "percentage": 0.42, "is_suppressed": False},
        ],
        "suppression_applied": False,
    }
    result = calculate_equity_gaps(mock_counts, baseline_group="sex=male")
    assert result["baseline_group"] == "sex=male"


def test_equity_gaps_zero_total_skips():
    """Verify zero total_count produces skipped_dimensions per D-08."""
    from equity_gap import calculate_equity_gaps

    mock_counts = {
        "dimensions": ["district"],
        "total_count": 0,
        "groups": [],
        "suppression_applied": False,
    }
    result = calculate_equity_gaps(mock_counts)
    assert len(result["equity_gaps"]) == 0
    assert len(result["skipped_dimensions"]) >= 1
    assert any("no population" in s.lower() for s in result["skipped_dimensions"])


def test_equity_gaps_suppressed_cells():
    """Verify suppressed groups get 'not enough data' severity."""
    from equity_gap import calculate_equity_gaps

    mock_counts = {
        "dimensions": ["sex"],
        "total_count": 10,
        "groups": [
            {"sex": "female", "group_label": "sex=female", "count": 2,
             "percentage": 0.2, "is_suppressed": True},
            {"sex": "male", "group_label": "sex=male", "count": 8,
             "percentage": 0.8, "is_suppressed": False},
        ],
        "suppression_applied": True,
    }
    result = calculate_equity_gaps(mock_counts)
    suppressed_gap = [g for g in result["equity_gaps"] if g["is_suppressed"]]
    assert len(suppressed_gap) >= 1
    assert suppressed_gap[0]["gap_severity"] == "not enough data"


def test_equity_gaps_output_keys():
    """Verify all required keys are present in the output dict."""
    from equity_gap import calculate_equity_gaps

    mock_counts = {
        "dimensions": ["sex"],
        "total_count": 100,
        "groups": [
            {"sex": "female", "group_label": "sex=female", "count": 50,
             "percentage": 0.5, "is_suppressed": False},
            {"sex": "male", "group_label": "sex=male", "count": 50,
             "percentage": 0.5, "is_suppressed": False},
        ],
        "suppression_applied": False,
    }
    result = calculate_equity_gaps(mock_counts)
    assert "baseline_group" in result
    assert "equity_gaps" in result
    assert "groups" in result
    assert "calculation_log_path" in result
    assert "suppression_applied" in result
    assert "skipped_dimensions" in result
    assert "analysis_warnings" in result
    assert result["suppression_applied"] is False


def test_equity_gaps_gap_entry_keys():
    """Verify each equity_gap entry has all required schema fields."""
    from equity_gap import calculate_equity_gaps

    mock_counts = {
        "dimensions": ["sex"],
        "total_count": 100,
        "groups": [
            {"sex": "female", "group_label": "sex=female", "count": 42,
             "percentage": 0.42, "is_suppressed": False},
            {"sex": "male", "group_label": "sex=male", "count": 58,
             "percentage": 0.58, "is_suppressed": False},
        ],
        "suppression_applied": False,
    }
    result = calculate_equity_gaps(mock_counts)
    for gap in result["equity_gaps"]:
        assert "dimension" in gap
        assert "indicator" in gap
        assert "group_label" in gap
        assert "count" in gap
        assert "parity_ratio" in gap
        assert "gap_severity" in gap
        assert "baseline_group" in gap
        assert "is_suppressed" in gap
        assert "denominator" in gap
        assert "numerator" in gap


# ─── CLI test ────────────────────────────────────────────────────────────────

def test_equity_gap_cli_produces_valid_json():
    """Test 12: CLI --input counts.json outputs valid JSON to stdout."""
    import subprocess

    # Build mock counts JSON
    counts = {
        "dimensions": ["sex"],
        "total_count": 100,
        "groups": [
            {"sex": "female", "group_label": "sex=female", "count": 42,
             "percentage": 0.42, "is_suppressed": False},
            {"sex": "male", "group_label": "sex=male", "count": 58,
             "percentage": 0.58, "is_suppressed": False},
        ],
        "suppression_applied": False,
    }

    script_dir = pathlib.Path(__file__).parent.parent / "scripts"
    script_path = script_dir / "equity_gap.py"

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(counts, f)
        tmp_path = f.name

    try:
        result = subprocess.run(
            [sys.executable, str(script_path), "--input", tmp_path],
            capture_output=True, text=True, timeout=15,
        )
        # subprocess.run doesn't normally fail on JSON errors, but let's parse output
        output = json.loads(result.stdout.strip())
        assert "equity_gaps" in output
        assert "baseline_group" in output
    finally:
        pathlib.Path(tmp_path).unlink(missing_ok=True)

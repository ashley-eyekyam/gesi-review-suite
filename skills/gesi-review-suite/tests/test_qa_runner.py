"""
test_qa_runner.py — Tests for qa_runner.py.

Phase 7 implementation: 5 skipped stubs unskipped + 6 new unit tests
= 11 tests total covering run_qa, run_single_check, per-check detection,
and golden fixture comparison with normalize() for volatile-field stripping.

Run from project root:
    python3 -m pytest gesi-review-suite/tests/test_qa_runner.py -v
"""
import copy
import json
import pathlib
import re
import sys

import pytest

# -- Path setup ---------------------------------------------------------------
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))

from qa_runner import (
    HARD_FAIL_CHECKS,
    SOFT_FAIL_CHECKS,
    run_qa,
    run_single_check,
    compute_scores,
    extract_text,
    DRAFT_MARKER,
)

# -- Volatile fields for golden fixture comparison (D-17) --------------------
VOLATILE_FIELDS = {"created_at", "timestamp", "run_id", "session_id", "qa_timestamp"}


def normalize(data):
    """Strip volatile metadata fields before golden fixture comparison (D-17)."""
    if isinstance(data, dict):
        return {k: normalize(v) for k, v in data.items() if k not in VOLATILE_FIELDS}
    if isinstance(data, list):
        return [normalize(item) for item in data]
    return data


# ---------------------------------------------------------------------------
# Tests — run_qa() core behaviour
# ---------------------------------------------------------------------------


def test_run_qa_returns_dict(tmp_path):
    """run_qa() must return a dict with all required keys."""
    ws = tmp_path / "outputs"
    ws.mkdir()
    (ws / "report.md").write_text(
        "Draft for human review\n\nAll clear.",
        encoding="utf-8",
    )
    result = run_qa(str(tmp_path))
    assert isinstance(result, dict), "run_qa must return a dict"
    assert "overall_status" in result
    assert "hard_fails" in result
    assert "soft_fails" in result
    assert "delivery_blocked" in result
    assert "scores" in result


def test_run_qa_pass_for_clean_review(tmp_path):
    """A clean workspace with no issues must produce overall_status='pass'."""
    ws = tmp_path / "outputs"
    ws.mkdir()
    (ws / "report.md").write_text(
        "Draft for human review\n\nAll clear.",
        encoding="utf-8",
    )
    result = run_qa(str(tmp_path))
    assert result["overall_status"] == "pass", (
        f"Expected 'pass', got {result['overall_status']}"
    )
    assert result["delivery_blocked"] is False
    assert result["hard_fails"] == []


def test_run_qa_fail_when_pii_in_output(tmp_path):
    """PII in output files must trigger hard_fail with identifier_leak."""
    ws = tmp_path / "outputs"
    ws.mkdir()
    # Email address pattern from pii_scan.py UNSAFE_PATTERNS will be matched
    (ws / "report.md").write_text(
        "Draft for human review\n\nContact: testuser@example.com",
        encoding="utf-8",
    )
    result = run_qa(str(tmp_path))
    assert result["overall_status"] == "hard_fail", (
        f"Expected 'hard_fail' with PII present, got {result['overall_status']}"
    )
    assert any(
        r["check_name"] == "identifier_leak"
        for r in result["hard_fails"]
    ), "identifier_leak must be in hard_fails"


def test_run_single_check_returns_check_result(tmp_path):
    """run_single_check() must return a dict with passed and check_name keys."""
    ws = tmp_path / "outputs"
    ws.mkdir()
    (ws / "report.md").write_text("Draft for human review\n\nClean.", encoding="utf-8")
    result = run_single_check("identifier_leak", str(tmp_path))
    assert isinstance(result, dict), "run_single_check must return a dict"
    assert "passed" in result, "Result must have 'passed' key"
    assert "check_name" in result, "Result must have 'check_name' key"
    assert result["check_name"] == "identifier_leak"


def test_run_qa_matches_golden_fixture(tmp_path):
    """run_qa() output must match the golden fixture after normalize()."""
    golden_path = pathlib.Path(__file__).parent / "golden" / "golden_qa_result.json"
    golden_text = golden_path.read_text(encoding="utf-8")

    # Skip if golden fixture not yet populated (stub marker still present)
    if "_status" in golden_text and "TODO Phase 7" in golden_text:
        pytest.skip("Golden fixture not yet populated — stub marker present")

    golden = json.loads(golden_text)

    # Build same reference workspace used to produce the fixture
    ws = tmp_path / "outputs"
    ws.mkdir()
    (ws / "report.md").write_text(
        "Draft for human review\n\n"
        "GESI Review Suite sector-agnostic demonstration output.",
        encoding="utf-8",
    )

    result = run_qa(str(tmp_path))

    # Strip golden envelope fields (_status, _phase, _description) before comparing
    # as these are metadata only present in the fixture, not in run_qa() output
    golden_core = {k: v for k, v in golden.items() if not k.startswith("_")}

    assert normalize(result) == normalize(golden_core), (
        "Normalized result must match normalized golden fixture"
    )


# ---------------------------------------------------------------------------
# Tests — per-check unit tests (6 new)
# ---------------------------------------------------------------------------


def test_missing_human_review_warning_detected(tmp_path):
    """Output without 'Draft for human review' marker must fail missing_human_review_warning."""
    ws = tmp_path / "outputs"
    ws.mkdir()
    # Write text that lacks the draft marker
    (ws / "report.md").write_text(
        "This is a report without any draft marker.",
        encoding="utf-8",
    )
    result = run_single_check("missing_human_review_warning", str(tmp_path))
    assert result["passed"] is False, (
        "missing_human_review_warning must fail when draft marker absent"
    )
    assert result["severity"] == "hard_fail"


def test_unsuppressed_small_cell_detected(tmp_path):
    """A Markdown table cell with integer 1-4 without suppression label must fail."""
    ws = tmp_path / "outputs"
    ws.mkdir()
    table_content = (
        "| Category | Count |\n"
        "| --- | --- |\n"
        "| Remote_District disability=yes | 3 |\n"
    )
    (ws / "report.md").write_text(
        "Draft for human review\n\n" + table_content,
        encoding="utf-8",
    )
    result = run_single_check("unsuppressed_small_cell", str(tmp_path))
    assert result["passed"] is False, (
        "unsuppressed_small_cell must fail for integer 1-4 without suppression label"
    )
    assert result["severity"] == "hard_fail"


def test_recoverable_suppression_passes_when_no_log(tmp_path):
    """Without a calculation_log.json, recoverable_suppression must skip/pass."""
    ws = tmp_path / "outputs"
    ws.mkdir()
    (ws / "report.md").write_text(
        "Draft for human review\n\nClean report.",
        encoding="utf-8",
    )
    result = run_single_check("recoverable_suppression", str(tmp_path))
    # No calc log → expected to pass (skip)
    assert result["passed"] is True, (
        "recoverable_suppression must pass when no calculation log present"
    )


def test_unsupported_strong_claim_detected(tmp_path):
    """An overclaiming phrase from UNSAFE_CLAIM_PATTERNS must fail unsupported_strong_claim."""
    ws = tmp_path / "outputs"
    ws.mkdir()
    # "fully inclusive" is a direct keyword in over_generalisation category
    (ws / "report.md").write_text(
        "Draft for human review\n\n"
        "This programme is fully inclusive and has reached all participants.",
        encoding="utf-8",
    )
    result = run_single_check("unsupported_strong_claim", str(tmp_path))
    assert result["passed"] is False, (
        "unsupported_strong_claim must fail for overclaiming language"
    )
    assert result["severity"] == "hard_fail"


def test_missing_denominator_detected(tmp_path):
    """A percentage figure without a denominator qualifier must fail missing_denominator."""
    ws = tmp_path / "outputs"
    ws.mkdir()
    # Use a percentage that is NOT near any denominator qualifiers
    # "The rate increased by 15% last year" — no qualifier for what the 15% is of
    (ws / "report.md").write_text(
        "Draft for human review\n\n"
        "The attendance rate increased by 15% last year.",
        encoding="utf-8",
    )
    result = run_single_check("missing_denominator", str(tmp_path))
    assert result["passed"] is False, (
        "missing_denominator must fail for bare percentage without denominator"
    )
    assert result["severity"] == "hard_fail"


def test_external_internal_field_passes_when_no_safety_review(tmp_path):
    """Without safety_review.json, external_internal_field must skip/pass."""
    ws = tmp_path / "outputs"
    ws.mkdir()
    (ws / "report.md").write_text(
        "Draft for human review\n\nClean report.",
        encoding="utf-8",
    )
    result = run_single_check("external_internal_field", str(tmp_path))
    # No safety_review.json → expected to pass (skip)
    assert result["passed"] is True, (
        "external_internal_field must pass when no safety review present"
    )


# ---------------------------------------------------------------------------
# Helper tests — normalize() behaviour
# ---------------------------------------------------------------------------


def test_normalize_strips_volatile_fields():
    """normalize() must strip all VOLATILE_FIELDS from dict and nested dicts."""
    data = {
        "session_id": "SESS-001",
        "created_at": "2026-01-01T00:00:00Z",
        "overall_status": "pass",
        "nested": {
            "run_id": "RUN-001",
            "timestamp": "2026-01-01T12:00:00Z",
            "detail": "ok",
        },
        "list_items": [
            {"qa_timestamp": "2026-01-01T00:00:00Z", "score": 1.0},
        ],
    }
    normalised = normalize(data)
    assert "session_id" not in normalised
    assert "created_at" not in normalised
    assert "run_id" not in normalised["nested"]
    assert "timestamp" not in normalised["nested"]
    assert "qa_timestamp" not in normalised["list_items"][0]
    assert normalised["overall_status"] == "pass"
    assert normalised["nested"]["detail"] == "ok"
    assert normalised["list_items"][0]["score"] == 1.0


def test_normalize_preserves_non_volatile_fields():
    """normalize() must preserve non-volatile fields."""
    data = {
        "overall_status": "pass",
        "delivery_blocked": False,
        "scores": {"data_safety": 1.0},
        "hard_fails": [],
        "soft_fails": [],
    }
    normalised = normalize(data)
    assert normalised == data


# ---------------------------------------------------------------------------
# compute_scores() unit test
# ---------------------------------------------------------------------------


def test_compute_scores_data_safety_dimension():
    """compute_scores() must return correct ratio for data_safety dimension."""
    results = [
        {"check_name": "identifier_leak", "passed": True},
        {"check_name": "unsuppressed_small_cell", "passed": True},
        {"check_name": "recoverable_suppression", "passed": False},
        {"check_name": "external_internal_field", "passed": True},
    ]
    scores = compute_scores(results)
    assert scores["data_safety"] == 0.75, "3/4 checks passed → 0.75"


def test_compute_scores_skips_unknown_dimensions():
    """compute_scores() must return None for dimensions with no matching checks."""
    results = [{"check_name": "identifier_leak", "passed": True}]
    scores = compute_scores(results)
    assert scores.get("calculation_accuracy") is None
    assert scores.get("disaggregation_quality") is None
"""
test_recommendation_builder.py — Tests for recommendation_builder.py (Phase 5 implementation).

Covers:
- PRIMARY_MAPPING across all finding types (D-29)
- Urgency derivation from severity
- Evidence basis format (D-31)
- 1:1 cardinality (D-30)
- Data collection recommendation structure (D-21)
- Weak evidence -> data_collection_improvement (D-20)
- 9-category coverage (FIND-07 / D-28)
- prioritise_recommendations sort order
- CLI smoke test
"""
import json
import pathlib
import subprocess
import sys
import tempfile
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))


# ─── PRIMARY_MAPPING tests (D-29) ─────────────────────────────────────────────

@pytest.mark.parametrize(
    "finding_type,visibility,expected_type",
    [
        ("equity_gap", "", "programme_adaptation"),
        ("data_quality_gap", "", "data_collection_improvement"),
        ("data_readiness_insufficient", "", "data_collection_improvement"),
        ("intersection", "blocked", "specialist_review"),
        ("intersection", "internal-only", "further_investigation"),
        ("intersection", "external-safe", "further_investigation"),
        ("unknown_type", "", "further_investigation"),
        ("pattern", "", "further_investigation"),
    ],
)
def test_match_recommendation_type(finding_type, visibility, expected_type):
    """Test 1-3: PRIMARY_MAPPING correctly routes finding_type to recommendation_type."""
    from recommendation_builder import match_recommendation_type

    finding = {"finding_type": finding_type}
    if visibility:
        finding["visibility"] = visibility

    result = match_recommendation_type(finding)
    assert result == expected_type, (
        f"Expected {expected_type} for finding_type={finding_type}, "
        f"visibility={visibility}, got {result}"
    )


# ─── Urgency derivation tests ─────────────────────────────────────────────────

@pytest.mark.parametrize(
    "severity,expected_urgency",
    [
        ("severe", "immediate"),
        ("moderate", "short_term"),
        ("marginal", "medium_term"),
        ("none", "long_term"),
        ("not enough data", "short_term"),
        ("unknown", "medium_term"),
    ],
)
def test_derive_urgency(severity, expected_urgency):
    """Test 4: urgency mapping from severity is correct."""
    from recommendation_builder import derive_urgency
    result = derive_urgency(severity)
    assert result == expected_urgency, (
        f"Expected {expected_urgency} for severity={severity}, got {result}"
    )


# ─── Evidence basis tests (D-31) ──────────────────────────────────────────────

def test_evidence_basis_format():
    """Test 5: evidence basis follows 'Linked to finding [id]: [summary]' format."""
    from recommendation_builder import build_evidence_basis

    finding = {
        "finding_id": "FIND-001",
        "skeleton_narrative": (
            "For participation, women rate was 42% (42 of 100), "
            "compared to men at 58%. Gap severity: marginal."
        ),
    }
    basis = build_evidence_basis(finding)
    assert basis.startswith("Linked to finding FIND-001:")
    assert "42%" in basis or "women" in basis or "participation" in basis


def test_evidence_basis_without_skeleton():
    """Verify evidence basis works with narrative_text when skeleton is absent."""
    from recommendation_builder import build_evidence_basis

    finding = {
        "finding_id": "FIND-002",
        "narrative_text": "Women's participation was lower than men's",
    }
    basis = build_evidence_basis(finding)
    assert basis.startswith("Linked to finding FIND-002:")
    assert "Women" in basis


def test_evidence_basis_specialist_review():
    """Verify specialist_review evidence basis includes SAFE-08 citation."""
    from recommendation_builder import build_evidence_basis

    finding = {
        "finding_id": "FIND-003",
        "finding_type": "intersection",
        "visibility": "blocked",
        "skeleton_narrative": "GBV and ethnicity intersection suppressed",
    }
    basis = build_evidence_basis(finding)
    assert "SAFE-08" in basis


def test_evidence_basis_further_investigation():
    """Verify further_investigation evidence basis includes suppression citation."""
    from recommendation_builder import build_evidence_basis

    finding = {
        "finding_id": "FIND-004",
        "finding_type": "intersection",
        "visibility": "internal-only",
        "skeleton_narrative": "Sex and age intersection suppressed",
    }
    basis = build_evidence_basis(finding)
    assert "suppressed" in basis.lower()


# ─── 1:1 cardinality test (D-30) ──────────────────────────────────────────────

def test_build_recommendations_one_to_one():
    """Test 6: 3 findings produce 3 recommendations (1:1 default)."""
    from recommendation_builder import build_recommendations

    findings = [
        {
            "finding_id": "FIND-001",
            "finding_type": "equity_gap",
            "dimension": "sex",
            "indicator": "participation",
            "severity": "severe",
            "evidence_strength": "strong",
        },
        {
            "finding_id": "FIND-002",
            "finding_type": "data_quality_gap",
            "dimension": "age",
            "indicator": "enrolment",
            "severity": "moderate",
            "evidence_strength": "moderate",
        },
        {
            "finding_id": "FIND-003",
            "finding_type": "pattern",
            "dimension": "disability",
            "indicator": "attendance",
            "severity": "marginal",
            "evidence_strength": "moderate",
        },
    ]

    recommendations = build_recommendations(findings, {})
    assert isinstance(recommendations, list)
    assert len(recommendations) == 3


# ─── Data collection recommendation structure (D-21) ──────────────────────────

def test_data_collection_recommendation_structure():
    """Test 7: data collection recommendations have all D-21 fields."""
    from recommendation_builder import build_data_collection_recommendation

    finding = {
        "finding_id": "FIND-004",
        "finding_type": "data_quality_gap",
        "dimension": "disability",
        "indicator": "participation",
        "completeness": 0.35,
        "evidence_strength": "weak",
    }

    rec = build_data_collection_recommendation(finding)

    # Verify D-21 required fields
    assert rec["recommendation_type"] == "data_collection_improvement"
    assert "what_data_is_missing" in rec
    assert "current_completeness" in rec
    assert "target_completeness" in rec
    assert "suggested_collection_method" in rec
    assert "suggested_question_wording" in rec
    assert "responsible_role" in rec
    assert rec["responsible_role"] == "MEAL/M&E officer"
    assert "urgency" in rec
    assert rec["urgency"] == "short_term"
    assert "monitoring_indicator" in rec
    assert "linked_finding_ids" in rec
    assert "FIND-004" in rec["linked_finding_ids"]
    assert "recommendation_id" in rec
    assert rec["target_completeness"] == 0.80
    assert rec["current_completeness"] == 0.35


# ─── Weak evidence -> data collection (D-20) ──────────────────────────────────

def test_weak_evidence_produces_data_collection_rec():
    """Test 8 (D-20): weak evidence -> data_collection_improvement."""
    from recommendation_builder import build_recommendations

    findings = [
        {
            "finding_id": "FIND-005",
            "finding_type": "equity_gap",
            "dimension": "sex",
            "indicator": "participation",
            "severity": "severe",
            "evidence_strength": "weak",
        },
    ]

    recommendations = build_recommendations(findings, {})
    assert len(recommendations) == 1
    rec = recommendations[0]
    assert rec["recommendation_type"] == "data_collection_improvement", (
        f"Expected data_collection_improvement, got {rec['recommendation_type']}"
    )


def test_absent_evidence_produces_data_collection_rec():
    """Verify absent evidence also produces data_collection_improvement."""
    from recommendation_builder import build_recommendations

    findings = [
        {
            "finding_id": "FIND-006",
            "finding_type": "equity_gap",
            "dimension": "age",
            "indicator": "enrolment",
            "severity": "moderate",
            "evidence_strength": "absent",
        },
    ]

    recommendations = build_recommendations(findings, {})
    assert len(recommendations) == 1
    assert recommendations[0]["recommendation_type"] == "data_collection_improvement"


# ─── 9-category coverage (D-28) ───────────────────────────────────────────────

def test_recommendation_types_has_nine_entries():
    """Test 9: RECOMMENDATION_TYPES has 9 entries including donor_reporting_caveats."""
    from recommendation_builder import RECOMMENDATION_TYPES

    assert len(RECOMMENDATION_TYPES) == 9
    assert "donor_reporting_caveats" in RECOMMENDATION_TYPES
    assert "programme_adaptation" in RECOMMENDATION_TYPES
    assert "data_collection_improvement" in RECOMMENDATION_TYPES
    assert "staffing_and_capacity" in RECOMMENDATION_TYPES
    assert "partnership" in RECOMMENDATION_TYPES
    assert "safeguarding" in RECOMMENDATION_TYPES
    assert "monitoring_and_evaluation" in RECOMMENDATION_TYPES
    assert "further_investigation" in RECOMMENDATION_TYPES
    assert "specialist_review" in RECOMMENDATION_TYPES
    # Verify targeting_change is NOT present
    assert "targeting_change" not in RECOMMENDATION_TYPES


def test_all_nine_types_producible():
    """Verify all 9 recommendation types can be produced (some via model override)."""
    from recommendation_builder import build_recommendations
    from recommendation_builder import RECOMMENDATION_TYPES

    # Findings that produce each recommendation type.
    # Types with direct PRIMARY_MAPPING entries are produced without override.
    # Types without direct mappings use recommendation_type_override (D-29 model override).
    type_findings = [
        # Direct mapping: equity_gap -> programme_adaptation
        {"finding_type": "equity_gap", "severity": "severe",
         "dimension": "sex", "indicator": "participation",
         "finding_id": "F-pa", "evidence_strength": "strong"},
        # Direct mapping: data_quality_gap -> data_collection_improvement
        {"finding_type": "data_quality_gap", "severity": "moderate",
         "dimension": "age", "indicator": "enrolment",
         "finding_id": "F-dci", "evidence_strength": "strong"},
        # Model override -> staffing_and_capacity
        {"finding_type": "pattern", "severity": "moderate",
         "dimension": "disability", "indicator": "attendance",
         "finding_id": "F-sc", "evidence_strength": "strong",
         "recommendation_type_override": "staffing_and_capacity"},
        # Model override -> partnership
        {"finding_type": "pattern", "severity": "moderate",
         "dimension": "location", "indicator": "reach",
         "finding_id": "F-part", "evidence_strength": "strong",
         "recommendation_type_override": "partnership"},
        # Model override -> safeguarding
        {"finding_type": "pattern", "severity": "severe",
         "dimension": "gbv", "indicator": "safety",
         "finding_id": "F-sg", "evidence_strength": "strong",
         "recommendation_type_override": "safeguarding"},
        # Model override -> monitoring_and_evaluation
        {"finding_type": "pattern", "severity": "marginal",
         "dimension": "caste", "indicator": "participation",
         "finding_id": "F-me", "evidence_strength": "strong",
         "recommendation_type_override": "monitoring_and_evaluation"},
        # Direct mapping: intersection (internal-only) -> further_investigation
        {"finding_type": "intersection", "severity": "moderate",
         "dimension": "sex_age", "indicator": "attendance",
         "finding_id": "F-fi", "evidence_strength": "strong"},
        # Model override -> donor_reporting_caveats
        {"finding_type": "pattern", "severity": "none",
         "dimension": "reporting", "indicator": "compliance",
         "finding_id": "F-drc", "evidence_strength": "strong",
         "recommendation_type_override": "donor_reporting_caveats"},
        # Direct mapping: intersection (blocked) -> specialist_review
        {"finding_type": "intersection", "severity": "severe",
         "visibility": "blocked", "dimension": "gbv_ethnicity",
         "indicator": "participation",
         "finding_id": "F-sr", "evidence_strength": "strong"},
    ]

    produced_types = set()
    for ft in type_findings:
        recs = build_recommendations([ft], {})
        if recs:
            produced_types.add(recs[0]["recommendation_type"])

    for rt in RECOMMENDATION_TYPES:
        assert rt in produced_types, (
            f"Recommendation type '{rt}' was not produced by any finding"
        )


# ─── prioritise_recommendations test ──────────────────────────────────────────

def test_prioritise_recommendations_order():
    """Test 10: prioritise_recommendations sorts by urgency then evidence strength."""
    from recommendation_builder import prioritise_recommendations

    recs = [
        {"urgency": "medium_term", "evidence_strength": "moderate",
         "recommendation_id": "rec-1"},
        {"urgency": "immediate", "evidence_strength": "strong",
         "recommendation_id": "rec-2"},
        {"urgency": "short_term", "evidence_strength": "weak",
         "recommendation_id": "rec-3"},
        {"urgency": "immediate", "evidence_strength": "moderate",
         "recommendation_id": "rec-4"},
    ]

    prioritised = prioritise_recommendations(recs)

    assert len(prioritised) == 4
    # First two should be immediate
    assert prioritised[0]["urgency"] == "immediate"
    assert prioritised[1]["urgency"] == "immediate"
    # Within immediate, stronger evidence first
    assert prioritised[0]["evidence_strength"] == "strong"
    assert prioritised[1]["evidence_strength"] == "moderate"
    # Then short_term
    assert prioritised[2]["urgency"] == "short_term"
    # Then medium_term
    assert prioritised[3]["urgency"] == "medium_term"


# ─── CLI smoke test ───────────────────────────────────────────────────────────

def test_cli_produces_valid_json():
    """Verify CLI --findings and --context produce valid JSON output."""
    script_dir = pathlib.Path(__file__).parent.parent / "scripts"
    script_path = script_dir / "recommendation_builder.py"

    findings = [
        {
            "finding_id": "FIND-001",
            "finding_type": "equity_gap",
            "dimension": "sex",
            "indicator": "participation",
            "severity": "severe",
            "evidence_strength": "strong",
        },
    ]
    context = {"programme": "test", "sector": "education"}

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(findings, f)
        findings_path = f.name

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(context, f)
        context_path = f.name

    try:
        result = subprocess.run(
            [sys.executable, str(script_path),
             "--findings", findings_path,
             "--context", context_path],
            capture_output=True, text=True, timeout=15,
        )
        output = json.loads(result.stdout.strip())
        assert isinstance(output, list)
        assert len(output) >= 1
        assert "recommendation_id" in output[0]
        assert "recommendation_type" in output[0]
        assert "evidence_basis" in output[0]
        assert "linked_finding_ids" in output[0]
    finally:
        pathlib.Path(findings_path).unlink(missing_ok=True)
        pathlib.Path(context_path).unlink(missing_ok=True)

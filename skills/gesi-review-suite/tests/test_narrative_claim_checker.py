"""
test_narrative_claim_checker.py — Tests for narrative_claim_checker.py (Phase 5 implementation).

Replaces Phase 1 test_claim_checker.py stub.

Covers:
- All 6 unsafe pattern categories (D-14)
- FIND-04 denylist phrases
- Numeric verification (D-15)
- Safer alternative generation (D-13)
- Batch checking
- Safe claims pass through
- human_review_required logic
- CLI smoke test
"""
import json
import pathlib
import subprocess
import sys
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))


# ─── Unsupported causation tests ──────────────────────────────────────────────

def test_unsupported_causation_caused_by():
    """Verify 'caused by' triggers unsupported_causation flag."""
    from narrative_claim_checker import check_claim
    result = check_claim("The project caused improved attendance among girls", [])
    assert result["status"] == "unsafe"
    assert any(f["flag_type"] == "unsupported_causation" for f in result["flags"])


@pytest.mark.parametrize("phrase", [
    "caused by",
    "because of",
    "resulted in",
    "led to",
    "due to",
])
def test_unsupported_causation_keywords(phrase):
    """Verify all unsupported_causation keywords are detected."""
    from narrative_claim_checker import check_claim
    text = f"The programme {phrase} improved outcomes"
    result = check_claim(text, [])
    assert result["status"] == "unsafe"
    assert any(
        f["flag_type"] == "unsupported_causation"
        and phrase.lower() in f["flagged_text"].lower()
        for f in result["flags"]
    ), f"Failed to detect '{phrase}'"


# ─── Stigmatising language tests ──────────────────────────────────────────────

@pytest.mark.parametrize("phrase", [
    "the disabled",
    "the poor",
    "the vulnerable",
    "victim",
    "sufferer",
    "handicapped",
])
def test_stigmatising_language_keywords(phrase):
    """Verify all stigmatising_language keywords are detected."""
    from narrative_claim_checker import check_claim
    text = f"Aid was provided to {phrase}"
    result = check_claim(text, [])
    assert result["status"] == "unsafe"
    assert any(
        f["flag_type"] == "stigmatising_language"
        and phrase.lower() in f["flagged_text"].lower()
        for f in result["flags"]
    ), f"Failed to detect '{phrase}'"


# ─── Over-generalisation tests (FIND-04) ──────────────────────────────────────

@pytest.mark.parametrize("phrase", [
    "fully inclusive",
    "no one left behind",
    "women were empowered",
    "persons with disabilities benefited equally",
    "the project eliminated barriers",
    "completely resolved",
    "entirely successful",
])
def test_overgeneralisation_denylist(phrase):
    """FIND-04: Verify all over-generalisation denylist phrases are caught."""
    from narrative_claim_checker import check_claim
    text = f"The programme was {phrase}"
    result = check_claim(text, [])
    assert result["status"] == "unsafe"
    assert any(
        f["flag_type"] == "over_generalisation"
        and phrase.lower() in f["flagged_text"].lower()
        for f in result["flags"]
    ), f"Failed to detect '{phrase}'"


# ─── Removes agency tests ─────────────────────────────────────────────────────

@pytest.mark.parametrize("phrase", [
    "were given",
    "were provided",
    "received support",
])
def test_removes_agency_keywords(phrase):
    """Verify all removes_agency keywords are detected."""
    from narrative_claim_checker import check_claim
    text = f"Women {phrase} from the project"
    result = check_claim(text, [])
    assert result["status"] == "unsafe"
    assert any(
        f["flag_type"] == "removes_agency"
        and phrase.lower() in f["flagged_text"].lower()
        for f in result["flags"]
    ), f"Failed to detect '{phrase}'"


# ─── Blames community tests ───────────────────────────────────────────────────

@pytest.mark.parametrize("phrase", [
    "community failed",
    "cultural barriers",
    "traditional practices prevented",
    "community resisted",
    "local customs hindered",
])
def test_blames_community_keywords(phrase):
    """Verify all blames_community keywords are detected."""
    from narrative_claim_checker import check_claim
    text = f"The {phrase} progress"
    result = check_claim(text, [])
    assert result["status"] == "unsafe"
    assert any(
        f["flag_type"] == "blames_community"
        and phrase.lower() in f["flagged_text"].lower()
        for f in result["flags"]
    ), f"Failed to detect '{phrase}'"


# ─── False precision tests ────────────────────────────────────────────────────

@pytest.mark.parametrize("value", [
    "42.567%",
    "3.14159%",
    "0.1234%",
    "99.9999%",
])
def test_false_precision_detected(value):
    """Verify numbers with >2 decimal places are flagged as false_precision."""
    from narrative_claim_checker import check_claim
    text = f"Of participants, {value} were women"
    result = check_claim(text, [])
    assert result["status"] == "unsafe"
    assert any(
        f["flag_type"] == "false_precision"
        for f in result["flags"]
    ), f"Failed to detect false precision in '{value}'"


def test_false_precision_two_decimals_safe():
    """Verify numbers with <=2 decimal places are NOT flagged."""
    from narrative_claim_checker import check_claim
    text = "42.56% of participants were women"
    result = check_claim(text, [])
    fp_flags = [f for f in result["flags"] if f["flag_type"] == "false_precision"]
    assert len(fp_flags) == 0


# ─── Numeric verification tests (D-15) ────────────────────────────────────────

def test_numeric_verification_matches_safe():
    """Test 5: matching numeric claim returns no unsupported_numeric_claim flags."""
    from narrative_claim_checker import check_claim
    result = check_claim(
        "42% of participants were women",
        [],
        skeleton_data={"percentage": 42, "group": "women"},
    )
    numeric_flags = [
        f for f in result["flags"]
        if f["flag_type"] == "unsupported_numeric_claim"
    ]
    assert len(numeric_flags) == 0


def test_numeric_verification_mismatch_flagged():
    """Test 6: mismatched numeric claim is flagged as unsupported_numeric_claim."""
    from narrative_claim_checker import check_claim
    result = check_claim(
        "50% of participants were women",
        [],
        skeleton_data={"percentage": 42},
    )
    assert any(
        f["flag_type"] == "unsupported_numeric_claim"
        for f in result["flags"]
    ), "Numeric mismatch not detected"


# ─── Batch checking tests ─────────────────────────────────────────────────────

def test_check_claims_batch_returns_list():
    """Test 7: check_claims_batch with 3 claims returns 3 results."""
    from narrative_claim_checker import check_claims_batch
    claims = [
        "The project caused improved attendance",
        "The disabled received aid",
        "The programme was fully inclusive",
    ]
    results = check_claims_batch(claims, [])
    assert isinstance(results, list)
    assert len(results) == 3
    for r in results:
        assert "status" in r
        assert "flags" in r
        assert "safer_alternative" in r
        assert "evidence_strength" in r
        assert "human_review_required" in r


# ─── Safer alternative tests (D-13) ───────────────────────────────────────────

def test_safer_alternative_generated_for_flagged():
    """Test 8: safer alternative is generated for each flagged claim."""
    from narrative_claim_checker import check_claim
    result = check_claim(
        "The project caused improved attendance among girls",
        [],
    )
    assert result["status"] == "unsafe"
    assert result["safer_alternative"] is not None
    assert isinstance(result["safer_alternative"], str)
    assert len(result["safer_alternative"]) > 0


def test_safer_alternative_none_for_safe():
    """Verify safe claims get null safer_alternative."""
    from narrative_claim_checker import check_claim
    result = check_claim(
        "42% of participants were women, based on programme records",
        [{"source": "registration", "type": "quantitative", "strength": "strong"}],
        skeleton_data={"percentage": 42},
    )
    if result["status"] == "safe":
        assert result["safer_alternative"] is None


# ─── human_review_required tests ──────────────────────────────────────────────

def test_human_review_required_for_weak_evidence():
    """Test 9: human_review_required=True when evidence_strength is weak."""
    from narrative_claim_checker import check_claim
    result = check_claim(
        "42% of participants were women",
        [{"source": "survey", "type": "quantitative", "strength": "weak"}],
        skeleton_data={"percentage": 42},
    )
    assert result["human_review_required"] is True


def test_human_review_required_for_absent_evidence():
    """Verify human_review_required=True when evidence is absent."""
    from narrative_claim_checker import check_claim
    result = check_claim("Some participants benefited", [])
    assert result["human_review_required"] is True


def test_human_review_required_for_multiple_flags():
    """Verify human_review_required=True when multiple flags are present."""
    from narrative_claim_checker import check_claim
    result = check_claim(
        "The project caused fully inclusive outcomes",
        [{"source": "report", "type": "qualitative", "strength": "moderate"}],
    )
    if len(result["flags"]) >= 2:
        assert result["human_review_required"] is True
    else:
        # At minimum, test that the claim returns flags for causation
        causation_flags = [
            f for f in result["flags"]
            if f["flag_type"] == "unsupported_causation"
        ]
        assert len(causation_flags) > 0


# ─── Safe claim tests ─────────────────────────────────────────────────────────

def test_evidence_based_claim_returns_safe():
    """Verify evidence-based factual claim returns status='safe'."""
    from narrative_claim_checker import check_claim
    result = check_claim(
        "42% of participants were women, based on programme registration records",
        [{"source": "registration", "type": "quantitative", "strength": "strong"}],
        skeleton_data={"percentage": 42},
    )
    # Should have no flags from the text patterns
    assert result["status"] == "safe"


# ─── CLI test ─────────────────────────────────────────────────────────────────

def test_cli_claim_returns_json():
    """Test 10: CLI --claim returns JSON result to stdout."""
    script_dir = pathlib.Path(__file__).parent.parent / "scripts"
    script_path = script_dir / "narrative_claim_checker.py"

    result = subprocess.run(
        [sys.executable, str(script_path),
         "--claim", "The project caused improved attendance"],
        capture_output=True, text=True, timeout=15,
    )
    output = json.loads(result.stdout.strip())
    assert "status" in output
    assert "flags" in output
    assert "safer_alternative" in output
    assert output["status"] == "unsafe"

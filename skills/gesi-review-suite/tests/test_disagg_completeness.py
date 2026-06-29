"""
test_disagg_completeness.py — Tests for disagg_completeness.py.
"""
import json
import pathlib
import sys

import pandas as pd
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))

from disagg_completeness import check_completeness  # noqa: E402

# ── Fixtures ────────────────────────────────────────────────────────────────
DEMO_CSV = pathlib.Path(__file__).parent.parent / "assets/sample-data" / "sector-agnostic-demo.csv"
MISSING_CSV = pathlib.Path(__file__).parent.parent / "assets/sample-data" / "missing-disability-data.csv"


@pytest.fixture
def demo_df() -> pd.DataFrame:
    return pd.read_csv(str(DEMO_CSV))


@pytest.fixture
def missing_df() -> pd.DataFrame:
    return pd.read_csv(str(MISSING_CSV))


# ── Tests ────────────────────────────────────────────────────────────────────

class TestCheckCompleteness:
    """check_completeness() must return structured completeness results."""

    def test_returns_dict_with_required_keys(self, demo_df):
        """Test 1: Returns dict with completeness_scores key."""
        result = check_completeness(demo_df, ["sex", "age", "district"])
        assert isinstance(result, dict)
        assert "completeness_scores" in result
        assert "dimensions_checked" in result
        assert result["completeness_scores"]["sex"]["completeness_score"] >= 0.80
        assert result["completeness_scores"]["age"]["completeness_score"] >= 0.80

    def test_low_completeness_on_missing_disability(self, missing_df):
        """Test 2: Missing-disability-data.csv has <0.10 completeness with status blocked."""
        result = check_completeness(missing_df, ["disability_functioning"])
        cs = result["completeness_scores"]["disability_functioning"]
        assert cs["completeness_score"] < 0.10
        assert cs["status"] == "blocked"

    def test_blocked_dimensions_list(self, missing_df):
        """Test 3: Blocked dimensions list contains low-completeness dimension."""
        result = check_completeness(missing_df, ["disability_functioning"])
        assert "disability_functioning" in result.get("blocked_dimensions", [])

    def test_single_dimension_warning(self, demo_df):
        """Test 4: Single available dimension adds warning per D-04."""
        result = check_completeness(demo_df, ["sex"])
        warnings = result.get("warnings", [])
        assert any("single" in w.lower() or "one dimension" in w.lower() for w in warnings)

    def test_absent_status_for_missing_column(self, demo_df):
        """Test 5: Non-existent column returns status 'absent' with score 0.0."""
        result = check_completeness(demo_df, ["nonexistent_column"])
        cs = result["completeness_scores"]["nonexistent_column"]
        assert cs["status"] == "absent"
        assert cs["completeness_score"] == 0.0

    def test_overall_completeness_score(self, demo_df):
        """Verify overall_completeness_score is a number between 0 and 1."""
        result = check_completeness(demo_df, ["sex", "age", "district"])
        assert 0 <= result["overall_completeness_score"] <= 1

    def test_data_collection_recommendations(self, missing_df):
        """Blocked dimensions produce data_collection_recommendations entries."""
        result = check_completeness(missing_df, ["disability_functioning"])
        recs = result.get("data_collection_recommendations", [])
        dims_in_recs = {r["dimension"] for r in recs if isinstance(r, dict)}
        assert "disability_functioning" in dims_in_recs

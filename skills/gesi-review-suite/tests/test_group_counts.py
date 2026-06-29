"""
test_group_counts.py — Tests for group_counts.py.
"""
import json
import pathlib
import sys

import pandas as pd
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))

from group_counts import count_groups, count_cross_tab  # noqa: E402

# ── Fixtures ────────────────────────────────────────────────────────────────
DEMO_CSV = pathlib.Path(__file__).parent.parent / "assets/sample-data" / "sector-agnostic-demo.csv"
SMALL_CELL_CSV = pathlib.Path(__file__).parent.parent / "assets/sample-data" / "small-cell-demo.csv"


@pytest.fixture
def demo_df() -> pd.DataFrame:
    return pd.read_csv(str(DEMO_CSV))


@pytest.fixture
def small_df() -> pd.DataFrame:
    return pd.read_csv(str(SMALL_CELL_CSV))


# ── Tests ────────────────────────────────────────────────────────────────────

class TestCountGroups:
    """count_groups() must return structured group counts with suppression."""

    def test_returns_dict_with_required_keys(self, demo_df):
        """Test 1: Returns dict with dimensions, total_count, groups, suppression_applied."""
        result = count_groups(demo_df, ["sex"], "count")
        assert isinstance(result, dict)
        assert "dimensions" in result
        assert "total_count" in result
        assert "groups" in result
        assert "suppression_applied" in result
        assert isinstance(result["total_count"], int)
        assert result["total_count"] > 0
        assert result["suppression_applied"] is True
        assert len(result["groups"]) > 0
        for g in result["groups"]:
            assert "count" in g
            assert "percentage" in g

    def test_percentages_sum_to_one(self, demo_df):
        """Test 2: Group percentages sum to approximately 1.0."""
        result = count_groups(demo_df, ["sex"], "count")
        total_pct = sum(g.get("percentage", 0) for g in result["groups"])
        assert abs(total_pct - 1.0) < 0.01

    def test_small_cell_suppression(self, small_df):
        """Test 3: Small cells (count < 5) are suppressed."""
        result = count_groups(small_df, ["district", "disability_functioning"], "count")
        # At least one suppressed cell expected (small-cell-demo has 3 rows)
        suppressed = [g for g in result["groups"] if g.get("is_suppressed")]
        assert len(suppressed) > 0

    def test_group_label_format(self, demo_df):
        """Verify groups have group_label with dimension=value format."""
        result = count_groups(demo_df, ["sex"], "count")
        labels = [g.get("group_label", "") for g in result["groups"]]
        assert any("sex=" in lbl for lbl in labels)

    def test_total_count_matches_rows(self, demo_df):
        """Total count equals number of rows in DataFrame."""
        result = count_groups(demo_df, ["sex"], "count")
        assert result["total_count"] == len(demo_df)


class TestCountCrossTab:
    """count_cross_tab() must produce cross-tabulation of two dimensions."""

    def test_returns_correct_structure(self, demo_df):
        """Test 4: Returns row_dimension, col_dimension, cross_tab list-of-lists."""
        result = count_cross_tab(demo_df, "sex", "district", "count")
        assert isinstance(result, dict)
        assert "row_dimension" in result
        assert "col_dimension" in result
        assert "cross_tab" in result
        assert "row_labels" in result
        assert "col_labels" in result
        assert result["row_dimension"] == "sex"
        assert result["col_dimension"] == "district"
        assert isinstance(result["cross_tab"], list)
        assert isinstance(result["row_labels"], list)
        assert isinstance(result["col_labels"], list)

    def test_cross_tab_dimensions_match_labels(self, demo_df):
        """Cross-tab dimensions match row/col label counts."""
        result = count_cross_tab(demo_df, "sex", "district", "count")
        assert len(result["cross_tab"]) == len(result["row_labels"])
        if result["cross_tab"]:
            assert len(result["cross_tab"][0]) == len(result["col_labels"])

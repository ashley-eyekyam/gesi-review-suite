"""
test_small_cell_suppression.py — Tests for small_cell_suppression.py.

Tests the (df, log) tuple return, default threshold n<5, workspace override,
highly-sensitive override, derived percentage label inheritance, and the
five allowed suppression labels (D-01 through D-06, ANAL-06, ANAL-08).
"""

import json
import pathlib
import sys

import pandas as pd
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))

from small_cell_suppression import (
    DEFAULT_THRESHOLD,
    SUPPRESSION_MARKER,
    suppress_table,
)

# ── Fixtures ────────────────────────────────────────────────────────────────

DEMO_CSV = pathlib.Path(__file__).parent.parent / "assets/sample-data" / "small-cell-demo.csv"
_VALID_LABELS = frozenset(
    {"privacy", "small group size", "internal review only", "insufficient data", "sensitive intersection"}
)


@pytest.fixture
def demo_crosstab() -> pd.DataFrame:
    """Return a district × disability count crosstab from the demo CSV."""
    df = pd.read_csv(str(DEMO_CSV))
    ct = pd.crosstab(df["district"], df["disability_functioning"])
    # Add a total column so complementary suppression can check row totals
    ct["total"] = ct["no"] + ct["yes"]
    return ct


@pytest.fixture
def simple_small_df() -> pd.DataFrame:
    """Minimal DataFrame with a single sub-threshold cell (count=3)."""
    return pd.DataFrame({
        "location": ["A", "A", "B"],
        "sex": ["F", "M", "F"],
        "count": [3, 8, 12],
    })


# ── Tuple return convention (D-06) ─────────────────────────────────────────

class TestTupleReturn:
    """suppress_table() must return a (df, log) tuple per D-06."""

    def test_suppress_table_returns_tuple(self, simple_small_df):
        """Verify suppress_table returns a (DataFrame, list) tuple."""
        result = suppress_table(simple_small_df)
        assert isinstance(result, tuple), "must return a tuple"
        assert len(result) == 2, "must return exactly 2 elements"
        df_out, log_out = result
        assert isinstance(df_out, pd.DataFrame), "first element must be DataFrame"
        assert isinstance(log_out, list), "second element must be list"

    def test_suppress_table_log_entries_have_required_keys(self, simple_small_df):
        """Each suppression log entry must have cell, reason, source, and run_id."""
        _, log = suppress_table(simple_small_df)
        for entry in log:
            assert "cell" in entry, f"log entry missing 'cell': {entry}"
            assert "reason" in entry, f"log entry missing 'reason': {entry}"
            assert "source" in entry, f"log entry missing 'source': {entry}"
            assert "run_id" in entry, f"log entry missing 'run_id': {entry}"


# ── Default threshold (D-01) ───────────────────────────────────────────────

class TestDefaultThreshold:
    """Default threshold n<5 must suppress cells below 5."""

    def test_DEFAULT_THRESHOLD_is_5(self):
        """DEFAULT_THRESHOLD must equal 5 per D-01."""
        assert DEFAULT_THRESHOLD == 5

    def test_suppress_below_threshold_default(self):
        """Cells with count < 5 are replaced by SUPPRESSION_MARKER."""
        df = pd.DataFrame({"count": [3, 5, 7, 1]})
        suppressed, _ = suppress_table(df)
        assert suppressed.loc[0, "count"] == SUPPRESSION_MARKER, "count=3 should be suppressed"
        assert suppressed.loc[3, "count"] == SUPPRESSION_MARKER, "count=1 should be suppressed"

    def test_threshold_boundary_unsuppressed(self):
        """Cells exactly at threshold (5) are NOT suppressed."""
        df = pd.DataFrame({"count": [5, 10]})
        suppressed, _ = suppress_table(df)
        assert suppressed.loc[0, "count"] == 5, "count=5 should not be suppressed"
        assert suppressed.loc[1, "count"] == 10, "count=10 should not be suppressed"

    def test_workspace_override_threshold(self):
        """A custom threshold argument overrides the default."""
        df = pd.DataFrame({"count": [5, 9, 10]})
        suppressed, _ = suppress_table(df, threshold=10)
        assert suppressed.loc[0, "count"] == SUPPRESSION_MARKER, "count=5 should be suppressed at threshold=10"
        assert suppressed.loc[1, "count"] == SUPPRESSION_MARKER, "count=9 should be suppressed at threshold=10"
        assert suppressed.loc[2, "count"] == 10, "count=10 should not be suppressed at threshold=10"


# ── Demo CSV: small-cell primary suppression (ANAL-06) ─────────────────────

class TestDemoCsvPrimary:
    """small-cell-demo.csv must trigger primary suppression on Remote_District + disability=yes (count=3)."""

    def test_remote_district_disability_yes_suppressed(self, demo_crosstab):
        """Remote_District + disability=yes (count=3) must be suppressed."""
        suppressed, _ = suppress_table(demo_crosstab)
        rd_yes = suppressed.loc["Remote_District", "yes"]
        assert rd_yes == SUPPRESSION_MARKER, (
            f"Remote_District + yes should be suppressed, got {rd_yes!r}"
        )

    def test_large_cells_unsuppressed(self, demo_crosstab):
        """Cells above threshold should remain numeric (not suppressed)."""
        suppressed, _ = suppress_table(demo_crosstab)
        north_no = suppressed.loc["North_District", "no"]
        assert north_no != SUPPRESSION_MARKER, (
            f"North_District + no should not be suppressed, got marker"
        )
        assert north_no >= 5

    def test_log_source_is_primary(self, demo_crosstab):
        """Suppression log entries for primary suppression must have source='primary'."""
        _, log = suppress_table(demo_crosstab)
        for entry in log:
            assert entry["source"] == "primary", (
                f"Expected source='primary', got {entry.get('source')!r} in {entry}"
            )


# ── Highly-sensitive override (D-02) ───────────────────────────────────────

class TestHighlySensitiveOverride:
    """Highly-sensitive categories are suppressed regardless of count (D-02)."""

    def test_highly_sensitive_override(self):
        """Fields flagged as highly_sensitive are suppressed even when count >= threshold."""
        df = pd.DataFrame({"caste": ["general", "sc", "st"], "count": [20, 15, 10]})
        # Simulate highly-sensitive context: override suppresses regardless
        suppressed, log = suppress_table(df, threshold=5, highly_sensitive_fields=["caste"])
        for _, row in suppressed.iterrows():
            assert row["count"] == SUPPRESSION_MARKER, (
                f"caste={row['caste']} count should be suppressed (highly sensitive)"
            )
        # Logs should use a valid PRD label
        for entry in log:
            assert entry["reason"] in _VALID_LABELS, (
                f"Label '{entry['reason']}' not in allowed set"
            )


# ── Suppression label taxonomy (ANAL-08) ───────────────────────────────────

class TestSuppressionLabels:
    """Suppression log reasons must use only the five PRD labels."""

    def test_all_log_labels_are_valid(self, simple_small_df):
        """Every suppression log reason must be one of the five allowed labels."""
        _, log = suppress_table(simple_small_df)
        for entry in log:
            assert entry["reason"] in _VALID_LABELS, (
                f"Invalid label '{entry['reason']}' in log entry {entry}"
            )

    def test_labels_are_lowercase_strings(self, simple_small_df):
        """All labels must be lowercase strings (consistent case convention)."""
        _, log = suppress_table(simple_small_df)
        for entry in log:
            reason = entry["reason"]
            assert isinstance(reason, str), f"Label must be string, got {type(reason)}"
            assert reason == reason.lower(), f"Label must be lowercase: '{reason}'"


# ── Derived percentage label inheritance (D-05) ────────────────────────────

class TestDerivedPercentageInheritance:
    """Percentages derived from suppressed counts must inherit the suppression label."""

    def test_percentage_columns_inherit_labels(self):
        """Percentage columns should use the same label as the raw count if that count is suppressed."""
        df = pd.DataFrame({
            "group": ["A", "B"],
            "count": [3, 10],
            "pct": [23.1, 76.9],
        })
        suppressed, _ = suppress_table(df, percentage_cols=["pct"])
        # Row 0 count is suppressed; its percentage should also be suppressed
        assert suppressed.loc[0, "count"] == SUPPRESSION_MARKER
        assert suppressed.loc[0, "pct"] == SUPPRESSION_MARKER, (
            "Percentage derived from suppressed count must also be suppressed"
        )

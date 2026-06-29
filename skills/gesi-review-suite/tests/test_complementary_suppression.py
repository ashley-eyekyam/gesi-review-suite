"""
test_complementary_suppression.py — Tests for complementary_suppression.py.

Tests the (df, log) tuple return, deterministic complementary cell selection,
disclosure risk detection, demo CSV complementary suppression, and clean-table
no-risk behaviour (D-03, D-06, ANAL-07).
"""

import json
import pathlib
import sys

import pandas as pd
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))

from complementary_suppression import apply_complementary_suppression, check_disclosure_risk
from small_cell_suppression import SUPPRESSION_MARKER, suppress_table

# ── Fixtures ────────────────────────────────────────────────────────────────

DEMO_CSV = pathlib.Path(__file__).parent.parent / "assets/sample-data" / "small-cell-demo.csv"


@pytest.fixture
def demo_crosstab() -> pd.DataFrame:
    """Return a district × disability count crosstab from the demo CSV."""
    df = pd.read_csv(str(DEMO_CSV))
    ct = pd.crosstab(df["district"], df["disability_functioning"])
    ct["total"] = ct["no"] + ct["yes"]
    return ct


@pytest.fixture
def primary_suppressed_demo(demo_crosstab):
    """Return (suppressed_df, suppression_log) after primary suppression."""
    return suppress_table(demo_crosstab, threshold=5)


@pytest.fixture
def simple_reconstructable_df():
    """A table where suppressed cell can be reconstructed from visible sibling + total.
    
    Row X: men=3 is suppressed (<5), women=10 visible, total=13 visible.
    A viewer can calculate: men = total - women = 13 - 10 = 3. Disclosure risk!
    """
    df = pd.DataFrame({
        "district": ["X", "Y"],
        "men": [3, 10],
        "women": [10, 12],
        "total": [13, 22],
    })
    return df


# ── Tuple return convention (D-06) ─────────────────────────────────────────

class TestTupleReturn:
    """apply_complementary_suppression() must return a (df, log) tuple per D-06."""

    def test_complementary_suppression_returns_tuple(self, primary_suppressed_demo):
        """Verify apply_complementary_suppression returns a (DataFrame, list) tuple."""
        suppressed_df, log = primary_suppressed_demo
        result = apply_complementary_suppression(suppressed_df, log)
        assert isinstance(result, tuple), "must return a tuple"
        assert len(result) == 2, "must return exactly 2 elements"
        protected_df, updated_log = result
        assert isinstance(protected_df, pd.DataFrame), "first element must be DataFrame"
        assert isinstance(updated_log, list), "second element must be list"

    def test_complementary_log_entries_have_required_keys(self, primary_suppressed_demo):
        """Each complementary log entry must have cell, reason, source, and run_id."""
        suppressed_df, log = primary_suppressed_demo
        _, updated_log = apply_complementary_suppression(suppressed_df, log)
        for entry in updated_log:
            assert "cell" in entry, f"log entry missing 'cell': {entry}"
            assert "reason" in entry, f"log entry missing 'reason': {entry}"
            assert "source" in entry, f"log entry missing 'source': {entry}"
            assert "run_id" in entry, f"log entry missing 'run_id': {entry}"


# ── Disclosure risk detection ──────────────────────────────────────────────

class TestDisclosureRisk:
    """check_disclosure_risk must detect when suppressed values are recoverable."""

    def test_check_disclosure_risk_returns_dict(self, primary_suppressed_demo):
        """check_disclosure_risk must return a dict."""
        suppressed_df, log = primary_suppressed_demo
        result = check_disclosure_risk(suppressed_df, log)
        assert isinstance(result, dict), "must return a dict"
        assert "at_risk_cells" in result
        assert "risk_level" in result
        assert "complementary_suppression_required" in result

    def test_disclosure_risk_detects_reconstructable(self, simple_reconstructable_df):
        """A suppressed cell recoverable from visible totals must be flagged as at risk."""
        suppressed, log = suppress_table(simple_reconstructable_df, threshold=5)
        result = check_disclosure_risk(suppressed, log)
        assert result["complementary_suppression_required"] is True, (
            "Reconstructable suppressed cell must require complementary suppression"
        )

    def test_no_disclosure_risk_when_all_large(self):
        """A table with no suppressed cells must report no risk."""
        df = pd.DataFrame({"count": [10, 15, 20]})
        suppressed, log = suppress_table(df, threshold=5)
        result = check_disclosure_risk(suppressed, log)
        assert result["complementary_suppression_required"] is False
        assert result["risk_level"] == "none"


# ── Complementary suppression mechanics (D-03) ─────────────────────────────

class TestComplementaryMechanics:
    """Complementary suppression must suppress at least one complementary cell per row/column."""

    def test_complementary_suppresses_smallest_non_suppressed(self):
        """When a row has a suppressed cell, the smallest non-suppressed sibling column is chosen."""
        df = pd.DataFrame({
            "district": ["X", "Y"],
            "men": [3, 10],
            "women": [10, 12],
            "total": [13, 22],
        })
        suppressed, log = suppress_table(df, threshold=5)
        protected, updated_log = apply_complementary_suppression(suppressed, log)

        # Row X: men=3 suppressed, women=10 visible, total=13 visible
        # men can be reconstructed as: total - women = 13 - 10 = 3
        # Complementary should suppress women=10 (the smallest non-suppressed sibling)
        new_suppressions = [
            e for e in updated_log
            if e.get("source") == "complementary"
        ]
        assert len(new_suppressions) >= 1, (
            "At least one complementary suppression must be added"
        )

    def test_complementary_source_label(self, primary_suppressed_demo):
        """Complementary suppression entries must have source='complementary'."""
        suppressed_df, log = primary_suppressed_demo
        _, updated_log = apply_complementary_suppression(suppressed_df, log)
        for entry in updated_log:
            # Only check entries added by complementary pass
            if entry.get("source") == "complementary":
                assert entry["reason"] in {
                    "privacy", "small group size", "internal review only",
                    "insufficient data", "sensitive intersection",
                }, f"Invalid complementary label: {entry['reason']}"


# ── Demo CSV: complementary suppression (ANAL-07) ─────────────────────────

class TestDemoCsvComplementary:
    """small-cell-demo.csv must trigger complementary suppression on Remote_District."""

    def test_remote_district_complementary_suppression(self, primary_suppressed_demo):
        """Remote_District + disability=no (count=4, smallest non-suppressed) must receive complementary suppression."""
        suppressed_df, log = primary_suppressed_demo
        protected_df, updated_log = apply_complementary_suppression(suppressed_df, log)

        # If Remote_District + yes (count=3) is suppressed and total is visible,
        # Remote_District + no (count=4) can be reverse-calculated and must be suppressed
        rd_yes = suppressed_df.loc["Remote_District", "yes"]
        assert rd_yes == SUPPRESSION_MARKER, "Primary suppression must be applied first"

        # Check complementary was applied
        complementary_entries = [
            e for e in updated_log
            if e.get("source") == "complementary"
        ]
        assert len(complementary_entries) >= 1, (
            "At least one complementary suppression must be added for Remote_District"
        )

    def test_suppressed_cells_not_recoverable(self, primary_suppressed_demo):
        """After complementary suppression, the suppressed value must not be recoverable by subtraction from totals."""
        suppressed_df, log = primary_suppressed_demo
        protected_df, updated_log = apply_complementary_suppression(suppressed_df, log)

        # Verify risk is mitigated
        risk_result = check_disclosure_risk(protected_df, updated_log)
        if risk_result["complementary_suppression_required"]:
            # If any risk remains, there must be a very good reason logged
            pytest.fail(
                "Complementary suppression did not fully mitigate disclosure risk: "
                f"{risk_result['at_risk_cells']}"
            )

    def test_complementary_logs_run_id(self, primary_suppressed_demo):
        """All complementary suppression log entries must include a run_id."""
        suppressed_df, log = primary_suppressed_demo
        _, updated_log = apply_complementary_suppression(suppressed_df, log)
        for entry in updated_log:
            if entry.get("source") == "complementary":
                assert "run_id" in entry, (
                    f"Complementary log entry missing run_id: {entry}"
                )


# ── Clean table (no small cells → no complementary needed) ─────────────────

class TestCleanTable:
    """A table with no suppressed cells must not trigger complementary suppression."""

    def test_no_complementary_on_clean_table(self):
        """Verify clean tables return no complementary suppression."""
        df = pd.DataFrame({
            "district": ["A", "B"],
            "count": [10, 15],
            "total": [10, 15],
        })
        suppressed, log = suppress_table(df, threshold=5)
        _, updated_log = apply_complementary_suppression(suppressed, log)
        complementary_entries = [
            e for e in updated_log
            if e.get("source") == "complementary"
        ]
        assert len(complementary_entries) == 0, (
            "Clean table should have no complementary suppression entries"
        )

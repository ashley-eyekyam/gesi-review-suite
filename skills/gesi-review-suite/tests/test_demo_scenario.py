"""
test_demo_scenario.py — Full pipeline integration test for the GESI demo walkthrough.

test_demo_scenario_produces_passing_qa:
    Builds a clean workspace representing sector-agnostic-demo.csv review output
    and verifies run_qa() produces overall_status='pass' with delivery_blocked=False.

test_demo_scenario_hard_fail_on_pii:
    Negative test: PII planted in outputs must trigger hard_fail and delivery_blocked=True.

Run from project root:
    python3 -m pytest gesi-review-suite/tests/test_demo_scenario.py -v
"""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))

from qa_runner import run_qa


def test_demo_scenario_produces_passing_qa(tmp_path):
    """
    Full pipeline on sector-agnostic-demo.csv must produce overall_status='pass'.

    Plants a representative clean GESI review output with:
    - Draft for human review marker
    - Findings section with evidence-linked text (no PII, no unsafe claims)
    - Limitations section
    - Method note
    """
    ws = tmp_path / "outputs"
    ws.mkdir(parents=True)

    report_text = (
        "Draft for human review\n\n"
        "# Findings\n\n"
        "Female participation rate is 52% (44 of 85 participants) — "
        "this should be interpreted with caution given the small sample size. "
        "Male participation rate is 48% (41 of 85 participants). "
        "Gender parity ratio is 0.92, indicating near-parity between groups.\n\n"
        "## Limitations\n\n"
        "- Data covers a single programme cycle\n"
        "- Self-reported data may be subject to social desirability bias\n\n"
        "## Method Note\n\n"
        "GESI analysis applied complementary suppression (n<5 threshold). "
        "Parity ratios calculated with caution as min(category_rate / reference_category_rate, 1.0). "
        "Results should be interpreted in the context of data quality limitations noted above."
    )
    (ws / "report.md").write_text(report_text, encoding="utf-8")

    result = run_qa(str(tmp_path))

    assert result["overall_status"] == "pass", (
        f"Demo workspace must pass QA, got: {result['overall_status']} — {result}"
    )
    assert result["delivery_blocked"] is False, (
        "delivery_blocked must be False for clean demo workspace"
    )
    assert result["hard_fails"] == [], (
        f"hard_fails must be empty for clean demo, got: {result['hard_fails']}"
    )
    assert isinstance(result["scores"], dict), (
        "scores must be a dict"
    )
    assert "data_safety" in result["scores"], (
        "data_safety dimension must be in scores"
    )


def test_demo_scenario_hard_fail_on_pii(tmp_path):
    """
    Negative test: PII in outputs must trigger hard_fail with delivery_blocked=True.

    This proves the demo would correctly fail if a practitioner accidentally
    included personal identifiers in their report.
    """
    ws = tmp_path / "outputs"
    ws.mkdir(parents=True)

    (ws / "report.md").write_text(
        "Draft for human review\n\nContact: ashley.miller@eyekyam.com",
        encoding="utf-8",
    )

    result = run_qa(str(tmp_path))

    assert result["overall_status"] == "hard_fail", (
        f"PII planted must trigger hard_fail, got: {result['overall_status']}"
    )
    assert result["delivery_blocked"] is True, (
        "delivery_blocked must be True when hard_fail present"
    )
    pii_failures = [
        r for r in result["hard_fails"]
        if r["check_name"] == "identifier_leak"
    ]
    assert len(pii_failures) > 0, (
        f"identifier_leak must be in hard_fails, got: {result['hard_fails']}"
    )

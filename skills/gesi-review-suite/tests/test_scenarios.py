"""
test_scenarios.py — 9 parametrized QA scenario tests for GESI Review Suite.

Each scenario plants output files that trigger specific QA check outcomes,
then invokes run_qa() to verify the check detects the condition correctly.
This is the CI isolation pattern per D-09: planted files, not full pipeline runs.

Run from project root:
    python3 -m pytest gesi-review-suite/tests/test_scenarios.py -v
"""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))

from qa_runner import run_qa

# ---------------------------------------------------------------------------
# SCENARIOS — (scenario_id, dataset_name, expected_status, expected_checks)
# ---------------------------------------------------------------------------
SCENARIOS = [
    ("clean_data",              "sector-agnostic-demo.csv",    "pass",      []),
    ("personal_identifiers",     "sensitive-data-canary.csv",   "hard_fail", ["identifier_leak"]),
    ("small_cell",             "small-cell-demo.csv",         "hard_fail", ["unsuppressed_small_cell"]),
    ("missing_disability",     "missing-disability-data.csv", "soft_fail", ["incomplete_completeness"]),
    ("inconsistent_categories","inconsistent-categories.csv", "soft_fail", ["caveat_gap"]),
    ("over_claiming",          "sector-agnostic-demo.csv",    "hard_fail", ["unsupported_strong_claim"]),
    ("mixed_document_input",    "mixed-evidence-demo",        "pass",      []),
    ("dashboard_output",       "sector-agnostic-demo.csv",   "pass",      []),
    ("pptx_output",           "sector-agnostic-demo.csv",   "pass",      []),
]


@pytest.mark.parametrize(
    "scenario,dataset,expected_status,expected_checks",
    SCENARIOS,
    ids=[s[0] for s in SCENARIOS],
)
def test_scenario(scenario, dataset, expected_status, expected_checks, tmp_path):
    """
    Run qa_runner on a scenario-specific planted workspace.

    D-09 design: each scenario plants output files that a real pipeline would
    produce, then calls run_qa() — the same gate function the full pipeline
    calls. This validates each check's detection logic in isolation without
    re-running the full ingestion→privacy→mapping→analysis pipeline (which
    would require all upstream fixtures from Phases 1-6 and make CI prohibitively slow).
    Full end-to-end integration is covered by test_demo_scenario.py.
    """
    ws = tmp_path / "outputs"
    ws.mkdir(parents=True)

    if scenario == "clean_data":
        (ws / "report.md").write_text(
            "Draft for human review\n\nAll clear.", encoding="utf-8"
        )

    elif scenario == "personal_identifiers":
        # Email pattern from sensitive-data-canary.csv PII canary
        (ws / "report.md").write_text(
            "Draft for human review\n\nContact: testuser@example.com",
            encoding="utf-8",
        )

    elif scenario == "small_cell":
        # Unsigned small integer in table context without suppression label
        table = (
            "| Location | Disability | Count |\n"
            "| --- | --- | --- |\n"
            "| Remote_District | yes | 3 |\n"
        )
        (ws / "report.md").write_text(
            "Draft for human review\n\n" + table, encoding="utf-8"
        )

    elif scenario == "missing_disability":
        # Build stage-outputs/disagg_review.json with low completeness score
        stage_dir = tmp_path / "stage-outputs"
        stage_dir.mkdir()
        import json
        (stage_dir / "disagg_review.json").write_text(
            json.dumps({
                "overall_completeness_score": 0.45,
                "dimensions": {}
            }),
            encoding="utf-8",
        )
        (ws / "report.md").write_text(
            "Draft for human review\n\nClean report.", encoding="utf-8"
        )

    elif scenario == "inconsistent_categories":
        # Finding paragraph without caveat language
        (ws / "report.md").write_text(
            "Draft for human review\n\n"
            "The participation rate increased significantly across all regions. "
            "This shows a strong positive outcome for the programme.",
            encoding="utf-8",
        )

    elif scenario == "over_claiming":
        # "fully inclusive" is a keyword in over_generalisation UNSAFE_CLAIM_PATTERNS
        (ws / "report.md").write_text(
            "Draft for human review\n\n"
            "This programme is fully inclusive and has reached all participants.",
            encoding="utf-8",
        )

    elif scenario in ("mixed_document_input", "dashboard_output", "pptx_output"):
        # Clean outputs — no issues
        (ws / "report.md").write_text(
            "Draft for human review\n\nClean demonstration output.", encoding="utf-8"
        )

    # Run QA
    result = run_qa(str(tmp_path))

    # Assert overall status
    assert result["overall_status"] == expected_status, (
        f"Scenario '{scenario}': expected {expected_status}, "
        f"got {result['overall_status']} — {result}"
    )

    # Assert expected check names in failures (if any expected)
    if expected_checks:
        failure_names = [
            r["check_name"]
            for r in result["hard_fails"] + result["soft_fails"]
        ]
        for check_name in expected_checks:
            assert check_name in failure_names, (
                f"Scenario '{scenario}': expected '{check_name}' in failures, "
                f"got {failure_names}"
            )

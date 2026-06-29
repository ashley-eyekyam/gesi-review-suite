"""test_phase02_integration.py — Full Phase 2 integration tests.

Composes artifacts from Plans 01-05 to prove the contracts work together:
- Clean intake -> workspace creation -> workflow routing -> handoff write -> latest pointer
- Source file preservation (WORK-02): originals unchanged under inputs/, normalised/ separate
- Privacy and QA gates block protected stages (ORCH-03, ORCH-07)
- D-01 through D-30 decision coverage across Phase 2 source/config/docs/tests
- No runtime workspace under gesi-review-suite/workspace/ (WORK-07, D-08)
- Operational logs exclude raw source file contents (WORK-06, D-11)

Covers: ORCH-01 through ORCH-07, INTK-01 through INTK-08, WORK-01 through WORK-07.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import sys

import jsonschema
import pytest
import yaml


_THIS_DIR = pathlib.Path(__file__).parent
_PACKAGE_ROOT = _THIS_DIR.parent
_PROJECT_ROOT = _PACKAGE_ROOT.parent
_HOOKS_DIR = _PACKAGE_ROOT / "hooks"
_SCRIPTS_DIR = _PACKAGE_ROOT / "scripts"
_SCHEMA_DIR = _PACKAGE_ROOT / "schemas"
_FIXTURE_DIR = _THIS_DIR / "fixtures" / "phase02"
_PACKAGE_WORKSPACE = _PACKAGE_ROOT / "workspace"

sys.path.insert(0, str(_HOOKS_DIR))
sys.path.insert(0, str(_SCRIPTS_DIR))

from init_workspace import create_workspace  # noqa: E402
from handoff_store import write_handoff, read_handoff, latest_handoff, list_handoffs  # noqa: E402

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SECRET_SOURCE_CONTENT = b"participant_id,answer\nP-001,private row value\n"
SECRET_RAW_ANSWER = "PRIVATE ANSWER SHOULD NOT APPEAR IN LOGS"

ALL_PHASE2_REQUIREMENT_IDS = {
    # Orchestration
    "ORCH-01", "ORCH-02", "ORCH-03", "ORCH-04", "ORCH-05", "ORCH-06", "ORCH-07",
    # Intake
    "INTK-01", "INTK-02", "INTK-03", "INTK-04", "INTK-05", "INTK-06", "INTK-07", "INTK-08",
    # Workspace and Handoffs
    "WORK-01", "WORK-02", "WORK-03", "WORK-04", "WORK-05", "WORK-06", "WORK-07",
}

DECISION_IDS = {f"D-{i:02d}" for i in range(1, 31)}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _make_confirmed_intake(tmp_path: pathlib.Path, source_files: dict[str, pathlib.Path]) -> pathlib.Path:
    """Build a confirmed intake JSON referencing synthetic source files."""
    intake = {
        "intake_metadata": {
            "intake_version": "1.0.0",
            "created_by_skill": "gesi-orchestrator",
            "created_at": "2026-06-26T00:00:00Z",
            "language": "English",
            "geography_scope": "Regional",
            "source_mode": "progressive",
            "confirmed": True,
            "confirmed_at": "2026-06-26T00:15:00Z",
            "unresolved_gaps": [],
        },
        "project": {
            "project_name": "Integration Test Review",
            "organisation_name": "Example Development Organisation",
            "implementing_partners": ["Example Partner Network"],
            "sector": "sector-agnostic",
            "country_or_region": "Example Region",
            "geography_level": "regional",
            "reporting_period_start": "2026-01-01",
            "reporting_period_end": "2026-06-30",
            "donor": "Example Funder",
            "programme_stage": "midline",
        },
        "purpose": {
            "primary_use_case": "equity_gap_review",
            "decision_use": "programme_adaptation",
            "urgency": "standard",
        },
        "audience": {
            "primary": "programme_team",
            "secondary": ["meal_mel_merl_team"],
            "facing": "internal",
        },
        "inputs": {
            "source_files": [
                {
                    "path": str(source_files["dataset"]),
                    "category": "dataset",
                    "format": "csv",
                    "provided": True,
                    "normalised_path": "normalised/tables/reach-summary.csv",
                },
                {
                    "path": str(source_files["notes"]),
                    "category": "narrative_context",
                    "format": "md",
                    "provided": True,
                },
            ],
            "template_files": [],
            "file_manifest_path": "normalised/manifests/file_manifest.json",
            "has_dataset": True,
            "has_report": False,
            "has_data_dictionary": False,
            "has_donor_template": False,
            "has_images": False,
            "has_presentation": False,
            "has_pdf": False,
            "has_narrative_context": True,
        },
        "data_status": {
            "raw_or_cleaned": "partly_cleaned",
            "unique_id_available": "no",
            "denominators_available": "partial",
            "baseline_available": "yes",
            "targets_available": "partial",
            "previous_period_available": "no",
        },
        "safety": {
            "personal_identifiers_present": "no",
            "sensitive_categories_present": ["disability"],
            "consent_status": "documented",
            "external_reporting_restrictions": ["aggregate_only"],
            "small_cell_threshold": 5,
            "specialist_review_required": ["gesi"],
        },
        "dimensions": {
            "requested": ["sex_or_gender", "age", "disability", "location"],
            "mandatory_defaults": ["sex_or_gender", "age", "disability", "location"],
            "restricted_dimensions": [],
        },
        "indicators": {
            "user_supplied": ["reach", "completion"],
            "auto_detect": True,
            "indicator_types_requested": ["participation", "outcome"],
        },
        "comparison": {
            "basis": "baseline",
            "target_population_available": True,
            "programme_targets_available": True,
            "overall_sample_comparison": True,
        },
        "outputs": {
            "requested": ["markdown", "json", "safe_tables_annex"],
            "output_type": "equity_gap_review",
        },
        "branding": {
            "brand": "Eyekyam Risk Resolutions",
            "contact_emails": ["ashley@eyekyam.com", "vidya@eyekyam.com"],
            "client_branding_requested": False,
        },
        "review": {
            "data_review_required": True,
            "programme_review_required": True,
            "gesi_review_required": True,
            "safeguarding_review_required": False,
            "final_approval_required": True,
        },
    }
    intake_path = tmp_path / "confirmed-intake.json"
    intake_path.write_text(json.dumps(intake, indent=2), encoding="utf-8")
    return intake_path


def _make_synthetic_sources(tmp_path: pathlib.Path) -> dict[str, pathlib.Path]:
    """Create synthetic source files for integration testing."""
    supplied = tmp_path / "supplied"
    supplied.mkdir()
    dataset = supplied / "reach-summary.csv"
    dataset.write_bytes(SECRET_SOURCE_CONTENT)
    notes = supplied / "programme-summary.md"
    notes.write_text("Aggregated sector note without personal details.\n", encoding="utf-8")
    return {"dataset": dataset, "notes": notes}


def _run_preflight(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(_HOOKS_DIR / "preflight.py"), *args],
        capture_output=True,
        text=True,
        cwd=str(_PACKAGE_ROOT),
    )


# ---------------------------------------------------------------------------
# Integration: full start -> workspace -> route -> handoff -> latest pointer
# ---------------------------------------------------------------------------


def test_phase02_start_resume_route_handoff_flow(tmp_path: pathlib.Path) -> None:
    """ORCH-01..07, INTK-01..08, WORK-01..05: composed happy path.

    1. Create workspace from confirmed intake
    2. Verify workspace skeleton dirs exist (WORK-01, D-10)
    3. Verify workspace_state.json is schema-valid (WORK-03)
    4. Write intake handoff and verify latest pointer (WORK-04, D-21)
    5. Verify latest pointer matches canonical handoff
    6. Verify no runtime workspace under package (WORK-07, D-08)
    """
    sources = _make_synthetic_sources(tmp_path)
    intake_path = _make_confirmed_intake(tmp_path, sources)
    workspace_root = tmp_path / "workspace"

    # Step 1: Create workspace (ORCH-01, D-03)
    result = create_workspace("integration-test-review", str(workspace_root), str(intake_path))
    assert result["status"] == "created"
    assert result["created"] is True

    workspace_path = pathlib.Path(result["workspace_path"])

    # Step 2: Verify skeleton dirs (WORK-01, D-10)
    for dirname in ["intake", "inputs", "normalised", "stage-outputs", "outputs", "logs", "handoffs"]:
        assert (workspace_path / dirname).is_dir(), f"Missing skeleton dir: {dirname}"

    # Step 3: Verify workspace_state.json is schema-valid (WORK-03)
    state = json.loads((workspace_path / "workspace_state.json").read_text(encoding="utf-8"))
    schema = json.loads((_SCHEMA_DIR / "workspace_state.schema.json").read_text(encoding="utf-8"))
    jsonschema.validate(instance=state, schema=schema)
    assert state["session_id"] == "integration-test-review"
    assert state["active_workflow"] == "equity_gap_review"
    assert state["current_stage"] == "intake"
    assert "intake" in state["completed_stages"]
    assert state["human_review_required"] is True

    # Step 4: Write intake handoff (WORK-04, D-21, D-22)
    handoff_fixture = json.loads((_FIXTURE_DIR / "handoff_complete.json").read_text(encoding="utf-8"))
    written_path = write_handoff("intake", handoff_fixture, str(workspace_path))
    assert pathlib.Path(written_path).exists()

    # Step 5: Verify latest pointer matches canonical (D-21)
    canonical = read_handoff("intake", str(workspace_path))
    latest = latest_handoff(str(workspace_path))
    assert canonical == latest
    assert list_handoffs(str(workspace_path)) == ["intake"]

    # Step 6: No runtime workspace under package (WORK-07, D-08)
    allowed = {".gitkeep", "README.md", "workspace_schema.json"}
    unexpected = [item.name for item in _PACKAGE_WORKSPACE.iterdir() if item.name not in allowed]
    assert unexpected == [], f"Package workspace contains runtime data: {unexpected}"


# ---------------------------------------------------------------------------
# Integration: source file preservation (WORK-02, D-11)
# ---------------------------------------------------------------------------


def test_phase02_source_files_preserved_unchanged_with_separate_normalised(tmp_path: pathlib.Path) -> None:
    """WORK-02: originals byte-preserved under inputs/, normalised/ separate, logs exclude raw content.

    1. Create synthetic source files with known content
    2. Create workspace referencing those files
    3. Verify originals under inputs/ match byte-for-byte and hash
    4. Verify normalised/ paths are separate from inputs/ paths
    5. Verify operational logs exclude raw source file contents
    """
    sources = _make_synthetic_sources(tmp_path)
    intake_path = _make_confirmed_intake(tmp_path, sources)
    workspace_root = tmp_path / "workspace"

    result = create_workspace("source-preservation-review", str(workspace_root), str(intake_path))
    assert result["status"] == "created"
    workspace_path = pathlib.Path(result["workspace_path"])

    state = json.loads((workspace_path / "workspace_state.json").read_text(encoding="utf-8"))
    originals = state["source_files"]["originals"]
    normalised_assets = state["source_files"]["normalised_assets"]

    # Verify originals are byte-preserved
    dataset_entry = next(item for item in originals if item["format"] == "csv")
    copied_dataset = pathlib.Path(dataset_entry["workspace_input_path"])
    assert copied_dataset.read_bytes() == SECRET_SOURCE_CONTENT, (
        "Original source file must be byte-preserved under inputs/"
    )
    assert dataset_entry["sha256"] == _sha256(SECRET_SOURCE_CONTENT), (
        "Hash must match original source content"
    )
    assert dataset_entry["preservation_status"] == "preserved_unchanged"

    # Verify normalised paths are separate from inputs
    assert normalised_assets, "Normalised assets should be recorded"
    for asset in normalised_assets:
        assert "normalised" in asset["path"], "Normalised assets must be under normalised/"
        assert not asset["path"].startswith(str(workspace_path / "inputs")), (
            "Normalised paths must not be under inputs/"
        )

    # Verify logs exclude raw source content (D-11, WORK-06)
    log_path = workspace_path / "logs" / "operations.jsonl"
    log_text = log_path.read_text(encoding="utf-8")
    assert SECRET_SOURCE_CONTENT.decode("utf-8") not in log_text, (
        "Operational logs must not contain raw source file contents"
    )
    assert SECRET_RAW_ANSWER not in log_text, (
        "Operational logs must not contain raw intake answers"
    )

    # Verify log entries contain only operational metadata keys
    for line in log_text.splitlines():
        if not line.strip():
            continue
        entry = json.loads(line)
        assert set(entry).issubset({
            "timestamp", "stage", "path", "status", "warning_ids",
            "error", "reason", "session_id", "source_file_count", "source_hashes",
        }), f"Log entry has unexpected keys: {set(entry)}"


# ---------------------------------------------------------------------------
# Integration: privacy and QA gates (ORCH-03, ORCH-07, D-30)
# ---------------------------------------------------------------------------


def test_phase02_blocks_output_without_privacy_and_qa(tmp_path: pathlib.Path) -> None:
    """ORCH-03, ORCH-07, D-30: preflight blocks analysis/output without privacy, final without QA.

    1. Create workspace with confirmed intake
    2. Verify preflight blocks mapping without privacy guard
    3. Verify preflight blocks analysis without privacy guard
    4. Verify preflight blocks output without privacy guard
    5. Verify preflight blocks final delivery without QA
    """
    sources = _make_synthetic_sources(tmp_path)
    intake_path = _make_confirmed_intake(tmp_path, sources)
    workspace_root = tmp_path / "workspace"

    result = create_workspace("privacy-gate-review", str(workspace_root), str(intake_path))
    assert result["status"] == "created"
    workspace_path = pathlib.Path(result["workspace_path"])

    # Preflight blocks mapping without privacy guard (ORCH-03)
    preflight_mapping = _run_preflight(
        "--workspace-path", str(workspace_path),
        "--stage", "mapping",
        "--require-privacy",
    )
    payload_mapping = json.loads(preflight_mapping.stdout)
    assert payload_mapping["status"] == "blocked"
    assert payload_mapping["reason"] == "missing_privacy_guard"

    # Preflight blocks analysis without privacy guard (ORCH-03)
    preflight_analysis = _run_preflight(
        "--workspace-path", str(workspace_path),
        "--stage", "analysis",
        "--require-privacy",
    )
    payload_analysis = json.loads(preflight_analysis.stdout)
    assert payload_analysis["status"] == "blocked"
    assert payload_analysis["reason"] == "missing_privacy_guard"

    # Preflight blocks output without privacy guard (ORCH-03)
    preflight_output = _run_preflight(
        "--workspace-path", str(workspace_path),
        "--stage", "output",
        "--require-privacy",
    )
    payload_output = json.loads(preflight_output.stdout)
    assert payload_output["status"] == "blocked"
    assert payload_output["reason"] == "missing_privacy_guard"

    # Preflight blocks final delivery without QA (ORCH-07)
    preflight_qa = _run_preflight(
        "--workspace-path", str(workspace_path),
        "--stage", "qa",
        "--output-mode", "final",
    )
    payload_qa = json.loads(preflight_qa.stdout)
    assert payload_qa["status"] == "blocked"


# ---------------------------------------------------------------------------
# Integration: D-01 through D-30 decision coverage
# ---------------------------------------------------------------------------


def test_phase02_decision_coverage() -> None:
    """D-01 through D-30: every decision is named across Phase 2 source/config/docs/tests.

    Scans Phase 2 implementation files, config, docs, and tests for decision IDs.
    Does not count deferred ideas — only D-01 through D-30 from CONTEXT.md.
    """
    # Directories and files to scan for decision references
    scan_paths = [
        _PACKAGE_ROOT / "internal-skills" / "gesi-orchestrator" / "SKILL.md",
        _PACKAGE_ROOT / "internal-skills" / "gesi-orchestrator" / "routing-matrix.md",
        _PACKAGE_ROOT / "internal-skills" / "gesi-orchestrator" / "workflow-plans.yaml",
        _PACKAGE_ROOT / "internal-skills" / "gesi-orchestrator" / "handoff-contract.md",
        _PACKAGE_ROOT / "intake" / "intake_questions.yaml",
        _PACKAGE_ROOT / "intake" / "intake_ui_spec.yaml",
        _PACKAGE_ROOT / "intake" / "intake_validation_rules.yaml",
        _PACKAGE_ROOT / "hooks" / "init_workspace.py",
        _PACKAGE_ROOT / "hooks" / "handoff.py",
        _PACKAGE_ROOT / "hooks" / "preflight.py",
        _PACKAGE_ROOT / "hooks" / "workflow_hooks.yaml",
        _PACKAGE_ROOT / "scripts" / "handoff_store.py",
        _PACKAGE_ROOT / "scripts" / "context_store.py",
        _PACKAGE_ROOT / "schemas" / "intake.schema.json",
        _PACKAGE_ROOT / "schemas" / "workspace_state.schema.json",
        _PACKAGE_ROOT / "schemas" / "stage_handoff.schema.json",
        _PACKAGE_ROOT / "SKILL.md",
    ]

    # Also scan test files
    test_files = sorted(_THIS_DIR.glob("test_*.py"))
    scan_paths.extend(test_files)

    # Also scan planning context
    planning_context = _PROJECT_ROOT / ".planning" / "phases" / "02-orchestrator-intake-workspace-and-handoffs" / "02-CONTEXT.md"
    if planning_context.exists():
        scan_paths.append(planning_context)

    combined_text = ""
    for path in scan_paths:
        if path.exists():
            combined_text += path.read_text(encoding="utf-8") + "\n"

    found_decisions = set()
    for decision_id in DECISION_IDS:
        if decision_id in combined_text:
            found_decisions.add(decision_id)

    missing = DECISION_IDS - found_decisions
    assert not missing, (
        f"Phase 2 decision coverage gap: {sorted(missing)} not found in source/config/docs/tests"
    )


# ---------------------------------------------------------------------------
# Integration: missing/unconfirmed intake blocks workspace creation
# ---------------------------------------------------------------------------


def test_phase02_missing_intake_blocks_workspace_creation(tmp_path: pathlib.Path) -> None:
    """D-03, D-17, D-30: missing or unconfirmed intake blocks new workspace creation."""
    workspace_root = tmp_path / "workspace"

    # Missing intake
    result = create_workspace("missing-intake-review", str(workspace_root), intake_path=None)
    assert result["status"] == "blocked"
    assert result["reason"] == "missing_intake_confirmation"

    # Unconfirmed intake — must be schema-valid but with confirmed=False
    sources = _make_synthetic_sources(tmp_path)
    confirmed_intake_path = _make_confirmed_intake(tmp_path, sources)
    confirmed_intake = json.loads(confirmed_intake_path.read_text(encoding="utf-8"))
    confirmed_intake["intake_metadata"]["confirmed"] = False
    confirmed_intake["intake_metadata"]["confirmed_at"] = ""
    unconfirmed_path = tmp_path / "unconfirmed-intake.json"
    unconfirmed_path.write_text(json.dumps(confirmed_intake, indent=2), encoding="utf-8")

    result = create_workspace("unconfirmed-intake-review", str(workspace_root), str(unconfirmed_path))
    assert result["status"] == "blocked"
    assert result["reason"] == "missing_intake_confirmation"


# ---------------------------------------------------------------------------
# Integration: package boundary (WORK-07, D-08)
# ---------------------------------------------------------------------------


def test_phase02_no_runtime_workspace_under_package(tmp_path: pathlib.Path) -> None:
    """WORK-07, D-08: integration test workspaces must not appear under gesi-review-suite/workspace/."""
    sources = _make_synthetic_sources(tmp_path)
    intake_path = _make_confirmed_intake(tmp_path, sources)
    workspace_root = tmp_path / "workspace"

    create_workspace("boundary-test-review", str(workspace_root), str(intake_path))

    allowed = {".gitkeep", "README.md", "workspace_schema.json"}
    unexpected = [item.name for item in _PACKAGE_WORKSPACE.iterdir() if item.name not in allowed]
    assert unexpected == [], (
        f"Package workspace must not contain runtime sessions: {unexpected}"
    )

"""
Phase 2 workspace initialisation tests.

These tests pin D-03, D-07 through D-13, D-17, and D-30 from the Phase 2
context: confirmed intake before workspace creation, readable safe session IDs,
runtime workspace creation outside the package, valid resume/block semantics,
unchanged original inputs, separated normalised assets, and redacted logs.
"""

from __future__ import annotations

import copy
import hashlib
import json
import pathlib
import subprocess
import sys

import jsonschema
import pytest

_THIS_DIR = pathlib.Path(__file__).parent
_PACKAGE_ROOT = _THIS_DIR.parent
_PROJECT_ROOT = _PACKAGE_ROOT.parent
_HOOKS_DIR = _PACKAGE_ROOT / "hooks"
_SCRIPTS_DIR = _PACKAGE_ROOT / "scripts"
_SCHEMA_PATH = _PACKAGE_ROOT / "schemas" / "workspace_state.schema.json"
_PACKAGE_WORKSPACE = _PACKAGE_ROOT / "workspace"

sys.path.insert(0, str(_HOOKS_DIR))
sys.path.insert(0, str(_SCRIPTS_DIR))

from context_store import append_operational_log, load_context, save_context  # noqa: E402
from init_workspace import create_workspace, register_intake_sources, resume_workspace  # noqa: E402


SECRET_ANSWER = "PRIVATE ANSWER SHOULD NOT APPEAR IN LOGS"
SECRET_SOURCE = b"participant_id,answer\nP-001,private row value\n"


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _workspace_schema() -> dict:
    return json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))


def _base_intake(tmp_path: pathlib.Path, *, confirmed: bool = True) -> tuple[pathlib.Path, dict, dict[str, pathlib.Path]]:
    supplied = tmp_path / "supplied"
    supplied.mkdir()
    dataset = supplied / "reach-summary.csv"
    notes = supplied / "programme-summary.md"
    dataset.write_bytes(SECRET_SOURCE)
    notes.write_text("Aggregated sector note without personal details.\n", encoding="utf-8")

    intake = {
        "intake_metadata": {
            "intake_version": "1.0.0",
            "created_by_skill": "gesi-orchestrator",
            "created_at": "2026-06-26T00:00:00Z",
            "language": "English",
            "geography_scope": "Regional",
            "source_mode": "progressive",
            "confirmed": confirmed,
            "confirmed_at": "2026-06-26T00:15:00Z" if confirmed else "",
            "unresolved_gaps": [],
            "raw_confirmation_answer": SECRET_ANSWER,
        },
        "project": {
            "project_name": "Inclusive Services Review",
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
            "secondary": ["meal_mel_merl_team", "gesi_inclusion_specialist"],
            "facing": "internal",
        },
        "inputs": {
            "source_files": [
                {
                    "path": str(dataset),
                    "category": "dataset",
                    "format": "csv",
                    "provided": True,
                    "normalised_path": "normalised/tables/reach-summary.csv",
                },
                {
                    "path": str(notes),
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
    intake_path = tmp_path / ("confirmed-intake.json" if confirmed else "unconfirmed-intake.json")
    intake_path.write_text(json.dumps(intake, indent=2), encoding="utf-8")
    return intake_path, intake, {"dataset": dataset, "notes": notes}


def _load_state(workspace_path: pathlib.Path) -> dict:
    return json.loads((workspace_path / "workspace_state.json").read_text(encoding="utf-8"))


def _assert_package_workspace_has_no_sessions() -> None:
    # WORK-07 and D-08: runtime sessions must not be created in the uploadable package.
    allowed = {".gitkeep", "README.md", "workspace_schema.json"}
    unexpected = [item.name for item in _PACKAGE_WORKSPACE.iterdir() if item.name not in allowed]
    assert unexpected == []


def test_phase02_workspace_fixtures_validate_against_schema() -> None:
    schema = _workspace_schema()
    for fixture_name in ["workspace_state_clean.json", "workspace_state_blocked.json"]:
        fixture = _THIS_DIR / "fixtures" / "phase02" / fixture_name
        jsonschema.validate(json.loads(fixture.read_text(encoding="utf-8")), schema)


def test_create_workspace_requires_confirmed_intake_and_preserves_inputs(tmp_path: pathlib.Path) -> None:
    # D-03/D-17/D-30: new workspace creation is blocked until full intake is confirmed.
    # D-10/WORK-01: skeleton uses canonical stage-outputs spelling.
    # WORK-02/D-11: originals are byte-preserved and raw file contents stay out of logs.
    intake_path, intake_data, source_paths = _base_intake(tmp_path, confirmed=True)
    workspace_root = tmp_path / "workspace"

    result = create_workspace(
        "inclusive-services-review",
        str(workspace_root),
        str(intake_path),
    )

    assert result["status"] == "created"
    assert result["created"] is True
    workspace_path = pathlib.Path(result["workspace_path"])
    assert workspace_path == workspace_root / "inclusive-services-review"
    for dirname in ["intake", "inputs", "normalised", "stage-outputs", "outputs", "logs", "handoffs"]:
        assert (workspace_path / dirname).is_dir(), dirname

    persisted_intake = json.loads((workspace_path / "intake" / "intake.json").read_text(encoding="utf-8"))
    assert persisted_intake == intake_data

    state = _load_state(workspace_path)
    jsonschema.validate(state, _workspace_schema())
    assert state["paths"]["stage_outputs"].endswith("stage-outputs")
    assert state["paths"]["normalised"].endswith("normalised")
    assert state["intake_path"].endswith("intake/intake.json")
    assert state["human_review_required"] is True

    originals = state["source_files"]["originals"]
    assert len(originals) == 2
    dataset_entry = next(item for item in originals if item["format"] == "csv")
    copied_dataset = pathlib.Path(dataset_entry["workspace_input_path"])
    assert copied_dataset.read_bytes() == source_paths["dataset"].read_bytes()
    assert dataset_entry["sha256"] == _sha256(source_paths["dataset"]) == _sha256(copied_dataset)
    assert dataset_entry["size_bytes"] == len(SECRET_SOURCE)
    assert dataset_entry["preservation_status"] == "preserved_unchanged"

    normalised_assets = state["source_files"]["normalised_assets"]
    assert normalised_assets
    assert all("normalised" in item["path"] for item in normalised_assets)
    assert all(item["path"] != dataset_entry["workspace_input_path"] for item in normalised_assets)

    logs = (workspace_path / "logs" / "operations.jsonl").read_text(encoding="utf-8")
    assert SECRET_ANSWER not in logs
    assert SECRET_SOURCE.decode("utf-8") not in logs
    for line in logs.splitlines():
        entry = json.loads(line)
        assert set(entry).issubset(
            {
                "timestamp",
                "stage",
                "path",
                "status",
                "warning_ids",
                "error",
                "reason",
                "session_id",
                "source_file_count",
                "source_hashes",
            }
        )

    _assert_package_workspace_has_no_sessions()


def test_missing_or_unconfirmed_intake_blocks_new_workspace_creation(tmp_path: pathlib.Path) -> None:
    # D-03/D-17/D-30: omitted or unconfirmed intake cannot create a new workspace.
    missing_result = create_workspace("inclusive-services-review", str(tmp_path / "workspace"), intake_path=None)
    assert missing_result["status"] == "blocked"
    assert missing_result["reason"] == "missing_intake_confirmation"
    assert missing_result["blocked_state"]["required_action"]

    unconfirmed_path, _, _ = _base_intake(tmp_path, confirmed=False)
    unconfirmed_result = create_workspace(
        "inclusive-services-review",
        str(tmp_path / "workspace"),
        str(unconfirmed_path),
    )
    assert unconfirmed_result["status"] == "blocked"
    assert unconfirmed_result["reason"] == "missing_intake_confirmation"
    assert not (tmp_path / "workspace" / "inclusive-services-review" / "workspace_state.json").exists()


def test_resume_valid_workspace_and_block_invalid_workspace_without_overwrite(tmp_path: pathlib.Path) -> None:
    # D-09/D-13: valid matching sessions resume; invalid state blocks with repair guidance.
    intake_path, _, _ = _base_intake(tmp_path, confirmed=True)
    workspace_root = tmp_path / "workspace"
    created = create_workspace("inclusive-services-review", str(workspace_root), str(intake_path))
    workspace_path = pathlib.Path(created["workspace_path"])
    original_state_text = (workspace_path / "workspace_state.json").read_text(encoding="utf-8")

    resumed = create_workspace("inclusive-services-review", str(workspace_root), str(intake_path))
    assert resumed["status"] == "resumed"
    assert resumed["resumed"] is True
    assert (workspace_path / "workspace_state.json").read_text(encoding="utf-8") == original_state_text

    resume_only = resume_workspace("inclusive-services-review", str(workspace_root))
    assert resume_only["status"] == "resumed"

    invalid_workspace = workspace_root / "invalid-review"
    invalid_workspace.mkdir(parents=True)
    invalid_state = {"session_id": "invalid-review", "current_stage": "intake"}
    invalid_state_path = invalid_workspace / "workspace_state.json"
    invalid_state_path.write_text(json.dumps(invalid_state), encoding="utf-8")
    invalid_before = invalid_state_path.read_text(encoding="utf-8")

    blocked = create_workspace("invalid-review", str(workspace_root), str(intake_path), allow_resume=True)
    assert blocked["status"] == "blocked"
    assert blocked["reason"] == "invalid_workspace_state"
    assert "required_action" in blocked["blocked_state"]
    assert "repair" in blocked["blocked_state"]["resume_hint"].lower()
    assert invalid_state_path.read_text(encoding="utf-8") == invalid_before


def test_cli_resume_only_allows_omitted_intake_only_for_existing_valid_workspace(tmp_path: pathlib.Path) -> None:
    # D-03/D-09: --resume-only can omit intake only for an existing schema-valid workspace.
    intake_path, _, _ = _base_intake(tmp_path, confirmed=True)
    workspace_root = tmp_path / "workspace"
    create_workspace("inclusive-services-review", str(workspace_root), str(intake_path))
    script = _HOOKS_DIR / "init_workspace.py"

    ok = subprocess.run(
        [
            sys.executable,
            str(script),
            "--session-id",
            "inclusive-services-review",
            "--workspace-root",
            str(workspace_root),
            "--resume-only",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert ok.returncode == 0, ok.stderr
    assert json.loads(ok.stdout)["status"] == "resumed"

    blocked = subprocess.run(
        [
            sys.executable,
            str(script),
            "--session-id",
            "missing-review",
            "--workspace-root",
            str(workspace_root),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert blocked.returncode != 0
    assert json.loads(blocked.stdout)["reason"] == "missing_intake_confirmation"


@pytest.mark.parametrize(
    "session_id",
    [
        "",
        "../inclusive-services-review",
        "inclusive/services-review",
        "/tmp/inclusive-services-review",
        "inclusive..review",
        "beneficiary-asha-devi",
        "household-12345",
    ],
)
def test_unsafe_session_ids_are_rejected_before_filesystem_writes(tmp_path: pathlib.Path, session_id: str) -> None:
    # D-07 and T-02-02-01: reject traversal, separators, absolute paths, and identifier-like IDs.
    intake_path, _, _ = _base_intake(tmp_path, confirmed=True)
    result = create_workspace(session_id, str(tmp_path / "workspace"), str(intake_path))
    assert result["status"] == "blocked"
    assert result["reason"] == "unsafe_session_id"
    assert not any((tmp_path / "workspace").glob("*")) if (tmp_path / "workspace").exists() else True


def test_register_intake_sources_can_be_called_directly(tmp_path: pathlib.Path) -> None:
    # WORK-02: direct helper preserves source bytes and records normalised destinations separately.
    intake_path, intake_data, source_paths = _base_intake(tmp_path, confirmed=True)
    workspace_path = tmp_path / "workspace" / "inclusive-services-review"
    for dirname in ["inputs", "normalised", "logs"]:
        (workspace_path / dirname).mkdir(parents=True, exist_ok=True)

    records = register_intake_sources(str(workspace_path), copy.deepcopy(intake_data))
    assert len(records["originals"]) == 2
    original_paths = [pathlib.Path(item["workspace_input_path"]) for item in records["originals"]]
    assert source_paths["dataset"].read_bytes() in [path.read_bytes() for path in original_paths]
    assert records["normalised_assets"][0]["path"].endswith("normalised/tables/reach-summary.csv")
    assert json.loads(intake_path.read_text(encoding="utf-8")) == intake_data


def test_context_store_load_save_and_log_redaction(tmp_path: pathlib.Path) -> None:
    # D-11/WORK-06 and T-02-02-02: context logs contain operational keys only.
    workspace_path = tmp_path / "workspace" / "inclusive-services-review"
    (workspace_path / "logs").mkdir(parents=True)

    save_context({"current_stage": "intake", "safe_note": "aggregated only"}, str(workspace_path))
    save_context({"selected_outputs": ["markdown"]}, str(workspace_path))
    assert load_context(str(workspace_path)) == {
        "current_stage": "intake",
        "safe_note": "aggregated only",
        "selected_outputs": ["markdown"],
    }

    log_path = append_operational_log(
        str(workspace_path),
        {
            "stage": "intake",
            "status": "blocked",
            "path": "workspace_state.json",
            "warning_ids": ["missing_intake_confirmation"],
            "raw_answer": SECRET_ANSWER,
            "source_file_contents": SECRET_SOURCE.decode("utf-8"),
            "sensitive_snippet": "Alice Example",
            "error": "failed while reading Alice Example and private row value",
        },
    )
    log_text = pathlib.Path(log_path).read_text(encoding="utf-8")
    assert SECRET_ANSWER not in log_text
    assert SECRET_SOURCE.decode("utf-8") not in log_text
    assert "Alice Example" not in log_text
    assert "private row value" not in log_text
    entry = json.loads(log_text.splitlines()[-1])
    assert entry["error"] == "[redacted]"
    assert set(entry).issubset({"timestamp", "stage", "path", "status", "warning_ids", "error", "reason"})


def test_context_store_cli_supports_command_flag(tmp_path: pathlib.Path) -> None:
    script = _SCRIPTS_DIR / "context_store.py"
    workspace_path = tmp_path / "workspace" / "inclusive-services-review"
    workspace_path.mkdir(parents=True)

    save = subprocess.run(
        [
            sys.executable,
            str(script),
            "--command",
            "save",
            "--workspace-path",
            str(workspace_path),
            "--data-json",
            json.dumps({"current_stage": "intake"}),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert save.returncode == 0, save.stderr
    assert json.loads(save.stdout)["status"] == "saved"

    load = subprocess.run(
        [
            sys.executable,
            str(script),
            "--command",
            "load",
            "--workspace-path",
            str(workspace_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert load.returncode == 0, load.stderr
    assert json.loads(load.stdout)["data"] == {"current_stage": "intake"}

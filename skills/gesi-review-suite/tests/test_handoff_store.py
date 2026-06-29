"""Phase 2 handoff store contract tests.

These tests cover D-21 through D-26 and the ORCH-05, ORCH-06, WORK-04,
and handoff-validation portion of WORK-05 requirements.
"""

import json
import pathlib
import subprocess
import sys

import jsonschema
import pytest


ROOT = pathlib.Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
SCHEMA_PATH = ROOT / "schemas" / "stage_handoff.schema.json"
FIXTURE_DIR = ROOT / "tests" / "fixtures" / "phase02"
STORE_SCRIPT = ROOT / "scripts" / "handoff_store.py"
HOOK_SCRIPT = ROOT / "hooks" / "handoff.py"

sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "hooks"))

import handoff as handoff_hook  # noqa: E402
import handoff_store  # noqa: E402


def load_json(path: pathlib.Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_d22_complete_and_blocked_fixtures_validate_against_same_schema():
    schema = load_json(SCHEMA_PATH)
    jsonschema.Draft202012Validator.check_schema(schema)

    for fixture_name in ["handoff_complete.json", "handoff_blocked.json"]:
        fixture = load_json(FIXTURE_DIR / fixture_name)
        jsonschema.validate(instance=fixture, schema=schema)


def test_d23_blocked_handoff_contains_actionable_safety_and_permission_fields():
    blocked = load_json(FIXTURE_DIR / "handoff_blocked.json")

    assert blocked["status"] == "blocked"
    assert blocked["blocked"] is True
    assert blocked["hard_stops"], "D-23 blocked handoffs must include hard stops"
    assert blocked["missing_prerequisites"], (
        "D-23 blocked handoffs must include missing prerequisites"
    )
    assert blocked["hard_stops"][0]["severity"] == "critical"
    assert blocked["hard_stops"][0]["next_user_action"]
    assert blocked["missing_prerequisites"][0]["next_user_action"]
    assert blocked["human_questions"][0]["severity"] == "high"
    assert blocked["next_stage_context"]["allowed_output_modes"] == ["internal"]


def test_d21_write_updates_per_stage_file_latest_pointer_and_reads_latest(tmp_path):
    payload = load_json(FIXTURE_DIR / "handoff_complete.json")

    written_path = handoff_store.write_handoff("intake", payload, str(tmp_path))

    canonical_path = tmp_path / "handoffs" / "intake.json"
    latest_path = tmp_path / "stage_handoff.json"
    assert pathlib.Path(written_path) == canonical_path.resolve()
    assert canonical_path.exists(), "D-21 requires handoffs/<stage>.json"
    assert latest_path.exists(), "D-21 requires stage_handoff.json compatibility pointer"
    assert handoff_store.read_handoff("intake", str(tmp_path)) == payload
    assert handoff_store.latest_handoff(str(tmp_path)) == payload
    assert handoff_store.list_handoffs(str(tmp_path)) == ["intake"]


def test_d24_overwrite_archives_previous_same_stage_handoff(tmp_path):
    first_payload = load_json(FIXTURE_DIR / "handoff_complete.json")
    second_payload = json.loads(json.dumps(first_payload))
    second_payload["handoff_metadata"]["created_at"] = "2026-06-26T00:10:00Z"
    second_payload["key_findings"][0]["finding"] = "Updated finding after review."

    handoff_store.write_handoff("intake", first_payload, str(tmp_path))
    handoff_store.write_handoff("intake", second_payload, str(tmp_path))

    current = load_json(tmp_path / "handoffs" / "intake.json")
    history_files = sorted((tmp_path / "handoffs" / "history").glob("intake-*.json"))
    assert current == second_payload
    assert len(history_files) == 1, "D-24 requires previous same-stage history archive"
    assert load_json(history_files[0]) == first_payload


@pytest.mark.parametrize("stage", ["", "../privacy", "privacy/guard", "privacy\\guard", "/privacy"])
def test_t_02_04_01_rejects_unsafe_stage_names(stage, tmp_path):
    payload = load_json(FIXTURE_DIR / "handoff_complete.json")

    with pytest.raises(ValueError):
        handoff_store.write_handoff(stage, payload, str(tmp_path))


def test_t_02_04_02_invalid_handoff_does_not_update_canonical_or_latest(tmp_path):
    valid_payload = load_json(FIXTURE_DIR / "handoff_complete.json")
    invalid_payload = json.loads(json.dumps(valid_payload))
    invalid_payload.pop("next_stage_context")

    handoff_store.write_handoff("intake", valid_payload, str(tmp_path))
    latest_before = load_json(tmp_path / "stage_handoff.json")

    with pytest.raises(ValueError):
        handoff_store.write_handoff("intake", invalid_payload, str(tmp_path))

    assert load_json(tmp_path / "handoffs" / "intake.json") == valid_payload
    assert load_json(tmp_path / "stage_handoff.json") == latest_before


def test_cli_write_read_list_and_latest_emit_json_stdout(tmp_path):
    fixture = FIXTURE_DIR / "handoff_complete.json"

    write_result = subprocess.run(
        [
            sys.executable,
            str(STORE_SCRIPT),
            "write",
            "--workspace",
            str(tmp_path),
            "--stage",
            "intake",
            "--input",
            str(fixture),
        ],
        check=True,
        text=True,
        capture_output=True,
    )
    written = json.loads(write_result.stdout)
    assert written["status"] == "ok"
    assert written["handoff_path"].endswith("handoffs/intake.json")
    assert written["latest_path"].endswith("stage_handoff.json")

    read_result = subprocess.run(
        [
            sys.executable,
            str(STORE_SCRIPT),
            "read",
            "--workspace",
            str(tmp_path),
            "--stage",
            "intake",
        ],
        check=True,
        text=True,
        capture_output=True,
    )
    assert json.loads(read_result.stdout)["handoff_metadata"]["stage"] == "intake"

    list_result = subprocess.run(
        [sys.executable, str(STORE_SCRIPT), "list", "--workspace", str(tmp_path)],
        check=True,
        text=True,
        capture_output=True,
    )
    assert json.loads(list_result.stdout) == ["intake"]

    latest_result = subprocess.run(
        [sys.executable, str(STORE_SCRIPT), "latest", "--workspace", str(tmp_path)],
        check=True,
        text=True,
        capture_output=True,
    )
    assert json.loads(latest_result.stdout)["handoff_metadata"]["stage"] == "intake"


def test_cli_invalid_payload_exits_nonzero_and_preserves_latest(tmp_path):
    valid_fixture = FIXTURE_DIR / "handoff_complete.json"
    invalid_fixture = tmp_path / "invalid.json"
    invalid_fixture.write_text('{"status": "complete"}', encoding="utf-8")

    subprocess.run(
        [
            sys.executable,
            str(STORE_SCRIPT),
            "write",
            "--workspace",
            str(tmp_path),
            "--stage",
            "intake",
            "--input",
            str(valid_fixture),
        ],
        check=True,
        text=True,
        capture_output=True,
    )
    before = load_json(tmp_path / "stage_handoff.json")

    result = subprocess.run(
        [
            sys.executable,
            str(STORE_SCRIPT),
            "write",
            "--workspace",
            str(tmp_path),
            "--stage",
            "intake",
            "--input",
            str(invalid_fixture),
        ],
        text=True,
        capture_output=True,
    )

    assert result.returncode != 0
    assert "validation" in result.stderr.lower()
    assert load_json(tmp_path / "stage_handoff.json") == before


def test_hook_delegates_to_store_and_returns_latest_pointer_path(tmp_path):
    payload = load_json(FIXTURE_DIR / "handoff_complete.json")

    pointer_path = handoff_hook.write_handoff("intake", payload, str(tmp_path))

    assert pathlib.Path(pointer_path) == (tmp_path / "stage_handoff.json").resolve()
    assert load_json(tmp_path / "handoffs" / "intake.json") == payload
    assert load_json(tmp_path / "stage_handoff.json") == payload


def test_hook_cli_supports_existing_stage_workspace_path_data_file_flags(tmp_path):
    result = subprocess.run(
        [
            sys.executable,
            str(HOOK_SCRIPT),
            "--stage",
            "intake",
            "--workspace-path",
            str(tmp_path),
            "--data-file",
            str(FIXTURE_DIR / "handoff_complete.json"),
        ],
        check=True,
        text=True,
        capture_output=True,
    )

    response = json.loads(result.stdout)
    assert response["status"] == "ok"
    assert response["stage"] == "intake"
    assert response["handoff_path"].endswith("stage_handoff.json")
    assert (tmp_path / "handoffs" / "intake.json").exists()

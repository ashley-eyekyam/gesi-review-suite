"""test_orchestrator_safety_ordering.py — Cross-contract orchestrator safety-ordering tests.

Tests assert that:
- The top-level SKILL.md remains the only auto-discovered entrypoint (ORCH-04, PKG-02).
- Orchestrator instructions encode start/resume, full intake confirmation before workspace
  creation, workflow/output confirmation, handoff validation, blocked-state messaging,
  privacy ordering, and QA-before-final delivery (ORCH-01, ORCH-03, ORCH-05, ORCH-06, ORCH-07).
- workflow_hooks.yaml defines prerequisites and expected artifacts for all lifecycle stages
  named in WORK-05 and WORK-06.
- preflight.py blocks analysis/output when privacy guard artifacts or handoffs are absent
  (ORCH-03, D-30).
- Blocked output case allows internal review while blocking unsafe external/public output
  per D-18 and D-28.

These tests cite D-27 through D-30 and D-18/D-28 in blocked-state assertions.
"""

import json
import pathlib
import subprocess
import sys

import pytest
import yaml


_PACKAGE_ROOT = pathlib.Path(__file__).resolve().parents[1]
_PROJECT_ROOT = _PACKAGE_ROOT.parent

_TOP_LEVEL_SKILL = _PACKAGE_ROOT / "SKILL.md"
_ORCHESTRATOR_SKILL = _PACKAGE_ROOT / "internal-skills" / "gesi-orchestrator" / "SKILL.md"
_WORKFLOW_HOOKS = _PACKAGE_ROOT / "hooks" / "workflow_hooks.yaml"
_PREFLIGHT_SCRIPT = _PACKAGE_ROOT / "hooks" / "preflight.py"
_BLOCKED_OUTPUT_FIXTURE = (
    _PACKAGE_ROOT / "tests" / "fixtures" / "phase02" / "blocked_output_case.json"
)

LIFECYCLE_HOOK_IDS = [
    "preflight",
    "init_workspace",
    "ingestion",
    "safety_pre_analysis",
    "mapping",
    "analysis",
    "interpretation",
    "safety_pre_output",
    "output",
    "qa",
    "handoff",
]

PRIVACY_PROTECTED_STAGES = ["mapping", "analysis", "interpretation", "output"]

BLOCK_REASON_IDS = [
    "missing_intake_confirmation",
    "invalid_workspace_state",
    "missing_source_files",
    "failed_schema_validation",
    "missing_privacy_guard",
    "unsafe_external_output",
    "required_human_answer_missing",
    "hard_stop_present",
    "qa_not_passed",
]


def _read_text(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8")


def _load_workflow_hooks() -> dict:
    with _WORKFLOW_HOOKS.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    assert isinstance(data, dict), "workflow_hooks.yaml must parse as a YAML mapping"
    return data


def _run_preflight(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(_PREFLIGHT_SCRIPT), *args],
        capture_output=True,
        text=True,
        cwd=str(_PACKAGE_ROOT),
    )


# ---------------------------------------------------------------------------
# ORCH-04 / PKG-02: single top-level entrypoint, relative internal loading
# ---------------------------------------------------------------------------


def test_top_level_skill_is_only_auto_discovered_entrypoint() -> None:
    """Top-level SKILL.md must state it is the only auto-discovered entrypoint (PKG-02)."""
    text = _read_text(_TOP_LEVEL_SKILL)
    assert "only auto-discover" in text.lower(), (
        "Top-level SKILL.md must state it is the only auto-discovered entrypoint"
    )


def test_internal_skills_loaded_by_relative_path_only() -> None:
    """Top-level SKILL.md must state internal skills are loaded by explicit relative path (ORCH-04)."""
    text = _read_text(_TOP_LEVEL_SKILL)
    assert "relative" in text.lower() and "path" in text.lower(), (
        "Top-level SKILL.md must describe internal skills loaded by relative path"
    )
    assert "not be invoked directly" in text.lower() or "not independent" in text.lower(), (
        "Top-level SKILL.md must warn that internal skills are not independent entrypoints"
    )


# ---------------------------------------------------------------------------
# ORCH-01, ORCH-03, ORCH-05, ORCH-06, ORCH-07: orchestrator instruction coverage
# ---------------------------------------------------------------------------


def test_orchestrator_instructions_mention_start_and_resume() -> None:
    """Orchestrator SKILL.md must describe start and resume behaviour (ORCH-01)."""
    text = _read_text(_ORCHESTRATOR_SKILL)
    lower = text.lower()
    assert "start" in lower and "resum" in lower, (
        "Orchestrator instructions must mention start and resume"
    )


def test_orchestrator_instructions_require_full_intake_confirmation_before_workspace() -> None:
    """Orchestrator must require full intake confirmation before workspace creation (D-03, D-04)."""
    text = _read_text(_ORCHESTRATOR_SKILL)
    lower = text.lower()
    assert "intake" in lower and "confirm" in lower, (
        "Orchestrator instructions must require intake confirmation"
    )
    assert "before" in lower and "workspace" in lower, (
        "Orchestrator instructions must state confirmation occurs before workspace creation"
    )


def test_orchestrator_instructions_require_workflow_and_output_confirmation() -> None:
    """Orchestrator must confirm workflow route and output set before workspace creation (D-17)."""
    text = _read_text(_ORCHESTRATOR_SKILL)
    lower = text.lower()
    assert "workflow" in lower and ("route" in lower or "confirm" in lower), (
        "Orchestrator instructions must mention workflow route/output confirmation"
    )


def test_orchestrator_instructions_require_handoff_validation_before_advancement() -> None:
    """Orchestrator must validate handoffs before advancing state (ORCH-05, D-26)."""
    text = _read_text(_ORCHESTRATOR_SKILL)
    lower = text.lower()
    assert "handoff" in lower and ("valid" in lower or "schema" in lower), (
        "Orchestrator instructions must require handoff validation before advancement"
    )


def test_orchestrator_instructions_describe_blocked_states() -> None:
    """Orchestrator must describe blocked-state messaging (ORCH-06, D-27)."""
    text = _read_text(_ORCHESTRATOR_SKILL)
    lower = text.lower()
    assert "blocked" in lower, (
        "Orchestrator instructions must describe blocked states"
    )
    # D-27: blocked messages must state what is blocked, why, what is needed, what can continue
    assert "reason" in lower or "why" in lower or "required" in lower, (
        "Blocked-state messaging must include reason/required-action fields"
    )


def test_orchestrator_instructions_enforce_privacy_before_analysis_and_output() -> None:
    """Orchestrator must enforce privacy guard before analysis and output (ORCH-03)."""
    text = _read_text(_ORCHESTRATOR_SKILL)
    lower = text.lower()
    assert "privacy" in lower, (
        "Orchestrator instructions must mention privacy guard"
    )
    assert "before" in lower and ("analysis" in lower or "output" in lower), (
        "Orchestrator instructions must state privacy runs before analysis/output"
    )


def test_orchestrator_instructions_require_qa_before_final_delivery() -> None:
    """Orchestrator must require QA before final output synthesis (ORCH-07)."""
    text = _read_text(_ORCHESTRATOR_SKILL)
    lower = text.lower()
    assert "qa" in lower or "quality" in lower, (
        "Orchestrator instructions must mention QA/quality review"
    )
    assert "final" in lower or "output" in lower or "deliver" in lower or "synthesis" in lower, (
        "Orchestrator instructions must gate final delivery on QA"
    )


# ---------------------------------------------------------------------------
# WORK-05: lifecycle hooks define prerequisites and expected artifacts
# ---------------------------------------------------------------------------


def test_workflow_hooks_defines_prerequisites_for_all_lifecycle_stages() -> None:
    """workflow_hooks.yaml must define prerequisites for every lifecycle hook (WORK-05)."""
    config = _load_workflow_hooks()
    hooks = config.get("hooks", {})

    for hook_id in LIFECYCLE_HOOK_IDS:
        assert hook_id in hooks, f"workflow_hooks.yaml missing hook: {hook_id}"
        hook = hooks[hook_id]
        assert "prerequisites" in hook, (
            f"Hook '{hook_id}' must define 'prerequisites' (WORK-05)"
        )
        assert isinstance(hook["prerequisites"], list), (
            f"Hook '{hook_id}' prerequisites must be a list"
        )


def test_workflow_hooks_defines_expected_artifacts_for_all_lifecycle_stages() -> None:
    """workflow_hooks.yaml must define expected artifacts for every lifecycle hook (WORK-05)."""
    config = _load_workflow_hooks()
    hooks = config.get("hooks", {})

    for hook_id in LIFECYCLE_HOOK_IDS:
        assert hook_id in hooks, f"workflow_hooks.yaml missing hook: {hook_id}"
        hook = hooks[hook_id]
        assert "expected_artifacts" in hook, (
            f"Hook '{hook_id}' must define 'expected_artifacts' (WORK-05)"
        )
        assert isinstance(hook["expected_artifacts"], list), (
            f"Hook '{hook_id}' expected_artifacts must be a list"
        )


def test_workflow_hooks_preserves_halt_on_error_for_safety_and_handoff() -> None:
    """Safety, handoff, and QA-critical hooks must preserve on_error: halt (WORK-05)."""
    config = _load_workflow_hooks()
    hooks = config.get("hooks", {})

    critical_hooks = [
        "preflight",
        "init_workspace",
        "safety_pre_analysis",
        "safety_pre_output",
        "handoff",
        "qa",
    ]
    for hook_id in critical_hooks:
        assert hook_id in hooks, f"Missing critical hook: {hook_id}"
        assert hooks[hook_id].get("on_error") == "halt", (
            f"Hook '{hook_id}' must preserve on_error: halt"
        )


# ---------------------------------------------------------------------------
# ORCH-03 / D-30: preflight blocks analysis/output without privacy guard
# ---------------------------------------------------------------------------


def test_preflight_script_has_help() -> None:
    """preflight.py --help must exit 0."""
    result = _run_preflight("--help")
    assert result.returncode == 0, (
        f"preflight.py --help must exit 0, got {result.returncode}. stderr: {result.stderr[:300]}"
    )


def test_preflight_blocks_mapping_without_privacy_guard(tmp_path: pathlib.Path) -> None:
    """Preflight must block mapping when privacy guard artifacts are absent (ORCH-03, D-30)."""
    workspace = tmp_path / "ws"
    workspace.mkdir()
    (workspace / "intake").mkdir()
    (workspace / "handoffs").mkdir()

    result = _run_preflight(
        "--workspace-path", str(workspace),
        "--stage", "mapping",
        "--require-privacy",
    )
    assert result.returncode == 0, f"preflight must exit 0 even when blocked: {result.stderr[:300]}"
    payload = json.loads(result.stdout)
    assert payload.get("status") == "blocked", (
        f"Preflight must return status 'blocked' for mapping without privacy guard, got: {payload.get('status')}"
    )
    assert payload.get("reason") == "missing_privacy_guard", (
        f"Preflight reason must be 'missing_privacy_guard', got: {payload.get('reason')}"
    )


def test_preflight_blocks_analysis_without_privacy_guard(tmp_path: pathlib.Path) -> None:
    """Preflight must block analysis when privacy guard artifacts are absent (ORCH-03, D-30)."""
    workspace = tmp_path / "ws"
    workspace.mkdir()
    (workspace / "intake").mkdir()
    (workspace / "handoffs").mkdir()

    result = _run_preflight(
        "--workspace-path", str(workspace),
        "--stage", "analysis",
        "--require-privacy",
    )
    payload = json.loads(result.stdout)
    assert payload.get("status") == "blocked"
    assert payload.get("reason") == "missing_privacy_guard"


def test_preflight_blocks_output_without_privacy_guard(tmp_path: pathlib.Path) -> None:
    """Preflight must block output when privacy guard artifacts are absent (ORCH-03, D-30)."""
    workspace = tmp_path / "ws"
    workspace.mkdir()
    (workspace / "intake").mkdir()
    (workspace / "handoffs").mkdir()

    result = _run_preflight(
        "--workspace-path", str(workspace),
        "--stage", "output",
        "--require-privacy",
    )
    payload = json.loads(result.stdout)
    assert payload.get("status") == "blocked"
    assert payload.get("reason") == "missing_privacy_guard"


def test_preflight_blocks_final_delivery_without_qa(tmp_path: pathlib.Path) -> None:
    """Preflight must block final delivery when QA pass and required draft artifacts are missing."""
    workspace = tmp_path / "ws"
    workspace.mkdir()
    (workspace / "intake").mkdir()
    (workspace / "handoffs").mkdir()
    (workspace / "outputs").mkdir()

    result = _run_preflight(
        "--workspace-path", str(workspace),
        "--stage", "qa",
        "--output-mode", "final",
    )
    payload = json.loads(result.stdout)
    assert payload.get("status") == "blocked", (
        f"Preflight must block final delivery without QA, got: {payload.get('status')}"
    )


# ---------------------------------------------------------------------------
# D-18 / D-28: blocked output case allows internal review, blocks unsafe external
# ---------------------------------------------------------------------------


def test_blocked_output_fixture_is_schema_valid() -> None:
    """Blocked output fixture must contain required blocked-state fields (D-27)."""
    data = json.loads(_BLOCKED_OUTPUT_FIXTURE.read_text(encoding="utf-8"))

    assert "blocked_state" in data, "Fixture must include 'blocked_state'"
    bs = data["blocked_state"]
    for field in ("stage", "reason", "required_action", "severity", "resume_hint", "outputs_allowed"):
        assert field in bs, f"blocked_state missing required field: {field}"


def test_blocked_output_case_allows_internal_review() -> None:
    """Blocked output case must allow internal review while blocking unsafe external output (D-18, D-28)."""
    data = json.loads(_BLOCKED_OUTPUT_FIXTURE.read_text(encoding="utf-8"))

    assert "internal" in data["blocked_state"]["outputs_allowed"], (
        "Internal review must remain allowed per D-28"
    )
    assert data.get("expected_blocked_outputs"), (
        "Fixture must list expected blocked outputs"
    )
    assert data.get("expected_allowed_outputs"), (
        "Fixture must list expected allowed outputs"
    )


def test_blocked_output_case_blocks_unsafe_external_output() -> None:
    """Unsafe external/public outputs must be blocked while safe outputs continue (D-18, D-28)."""
    data = json.loads(_BLOCKED_OUTPUT_FIXTURE.read_text(encoding="utf-8"))

    blocked = data["expected_blocked_outputs"]
    allowed = data["expected_allowed_outputs"]

    # No overlap between blocked and allowed
    assert not set(blocked) & set(allowed), (
        "Blocked and allowed outputs must not overlap"
    )

    # D-28: external/public output modes must be restricted
    assert "external" in data.get("blocked_output_modes", []) or \
           "public" in data.get("blocked_output_modes", []), (
        "Blocked output case must restrict external or public output modes per D-28"
    )


def test_blocked_output_case_references_d18_d28() -> None:
    """Blocked output case must cite D-18 and D-28 in its references."""
    data = json.loads(_BLOCKED_OUTPUT_FIXTURE.read_text(encoding="utf-8"))
    refs = data.get("references", [])
    assert "D-18" in refs, "Fixture must cite D-18"
    assert "D-28" in refs, "Fixture must cite D-28"


# ---------------------------------------------------------------------------
# D-27 through D-30: blocked-state reason IDs and whole-workflow hard stops
# ---------------------------------------------------------------------------


def test_block_reason_ids_are_defined_in_plan_scope() -> None:
    """All block reason IDs from the plan must be representable in blocked-state payloads."""
    data = json.loads(_BLOCKED_OUTPUT_FIXTURE.read_text(encoding="utf-8"))
    reason = data["blocked_state"]["reason"]
    assert reason in BLOCK_REASON_IDS, (
        f"Fixture reason '{reason}' must be one of the defined block reason IDs"
    )

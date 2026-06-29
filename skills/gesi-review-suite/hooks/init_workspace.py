#!/usr/bin/env python3
"""Initialise or resume an auditable GESI Review Suite runtime workspace."""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import shutil
import sys
import tempfile
from datetime import UTC, datetime
from typing import Any

import jsonschema


_PACKAGE_ROOT = pathlib.Path(__file__).resolve().parents[1]
_SCHEMA_PATH = _PACKAGE_ROOT / "schemas" / "workspace_state.schema.json"
_INTAKE_SCHEMA_PATH = _PACKAGE_ROOT / "schemas" / "intake.schema.json"
_SESSION_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{1,78}[a-z0-9]$")
_IDENTIFIER_HINTS = re.compile(
    r"(beneficiary|participant|household|hhid|family|individual|respondent|person)",
    re.IGNORECASE,
)
_WORKSPACE_DIRS = ["intake", "inputs", "normalised", "stage-outputs", "outputs", "logs", "handoffs"]


def _import_context_store():
    scripts_dir = _PACKAGE_ROOT / "scripts"
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    from context_store import append_operational_log

    return append_operational_log


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _load_json(path: pathlib.Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return data


def _atomic_write_json(path: pathlib.Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w",
        encoding="utf-8",
        dir=str(path.parent),
        delete=False,
        prefix=f".{path.name}.",
        suffix=".tmp",
    ) as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
        handle.write("\n")
        temp_path = pathlib.Path(handle.name)
    temp_path.replace(path)


def _schema() -> dict:
    return _load_json(_SCHEMA_PATH)


def _intake_schema() -> dict:
    return _load_json(_INTAKE_SCHEMA_PATH)


def _validate_workspace_state(state: dict) -> None:
    jsonschema.validate(instance=state, schema=_schema())


def _validate_intake(intake_data: dict) -> None:
    jsonschema.validate(instance=intake_data, schema=_intake_schema())


def _blocked_result(
    session_id: str,
    workspace_path: pathlib.Path,
    reason: str,
    required_action: str,
    *,
    severity: str = "high",
    resume_hint: str = "",
    returncode: int = 1,
) -> dict:
    blocked_state = {
        "stage": "workspace_init",
        "reason": reason,
        "required_action": required_action,
        "severity": severity,
        "resume_hint": resume_hint or required_action,
        "outputs_allowed": [],
    }
    return {
        "status": "blocked",
        "session_id": session_id,
        "workspace_path": str(workspace_path),
        "state_path": str(workspace_path / "workspace_state.json"),
        "created": False,
        "resumed": False,
        "blocked": True,
        "reason": reason,
        "blocked_state": blocked_state,
        "returncode": returncode,
    }


def _safe_session_id(session_id: str) -> bool:
    if not session_id or pathlib.PurePath(session_id).is_absolute():
        return False
    if "/" in session_id or "\\" in session_id or ".." in session_id:
        return False
    if not _SESSION_PATTERN.fullmatch(session_id):
        return False
    return _IDENTIFIER_HINTS.search(session_id) is None


def _safe_workspace_root(workspace_root: pathlib.Path) -> bool:
    resolved = workspace_root.resolve()
    package_root = _PACKAGE_ROOT.resolve()
    return not (resolved == package_root or package_root in resolved.parents)


def _paths_for(workspace_path: pathlib.Path) -> dict:
    return {
        "intake": str(workspace_path / "intake"),
        "inputs": str(workspace_path / "inputs"),
        "normalised": str(workspace_path / "normalised"),
        "stage_outputs": str(workspace_path / "stage-outputs"),
        "outputs": str(workspace_path / "outputs"),
        "logs": str(workspace_path / "logs"),
        "handoffs": str(workspace_path / "handoffs"),
    }


def _create_directories(workspace_path: pathlib.Path) -> None:
    for dirname in _WORKSPACE_DIRS:
        (workspace_path / dirname).mkdir(parents=True, exist_ok=True)
    for dirname in ["tables", "text", "images", "manifests"]:
        (workspace_path / "normalised" / dirname).mkdir(parents=True, exist_ok=True)
    for dirname in ["docx", "pdf", "pptx", "html", "markdown", "json"]:
        (workspace_path / "outputs" / dirname).mkdir(parents=True, exist_ok=True)


def _sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _resolve_source_path(file_item: dict, base_dir: pathlib.Path | None) -> pathlib.Path:
    raw_path = pathlib.Path(str(file_item.get("path", "")))
    if raw_path.is_absolute():
        return raw_path
    if base_dir is not None:
        candidate = base_dir / raw_path
        if candidate.exists():
            return candidate
    return raw_path


def _normalised_asset_for(file_item: dict, workspace_path: pathlib.Path, workspace_input_path: pathlib.Path) -> dict | None:
    normalised_path = file_item.get("normalised_path")
    if not normalised_path:
        return None
    path = pathlib.Path(str(normalised_path))
    if not path.is_absolute():
        path = workspace_path / path
    return {
        "path": str(path),
        "source_input_path": str(workspace_input_path),
        "asset_type": str(file_item.get("category", "source")),
        "created_by_stage": "ingest",
        "status": "planned",
    }


def register_intake_sources(workspace_path: str, intake_data: dict) -> dict[str, list[dict]]:
    """Copy intake-declared source files to inputs/ unchanged and return metadata."""
    workspace = pathlib.Path(workspace_path)
    inputs_dir = workspace / "inputs"
    inputs_dir.mkdir(parents=True, exist_ok=True)
    base_dir_value = intake_data.get("_intake_base_dir")
    base_dir = pathlib.Path(base_dir_value) if base_dir_value else None

    originals: list[dict] = []
    normalised_assets: list[dict] = []
    for file_item in intake_data.get("inputs", {}).get("source_files", []):
        if not file_item.get("provided", False):
            originals.append(
                {
                    "original_path": str(file_item.get("path", "")),
                    "workspace_input_path": "",
                    "category": str(file_item.get("category", "")),
                    "format": str(file_item.get("format", "")),
                    "size_bytes": 0,
                    "sha256": "0" * 64,
                    "preservation_status": "skipped_not_provided",
                }
            )
            continue
        source_path = _resolve_source_path(file_item, base_dir)
        if not source_path.exists() or not source_path.is_file():
            originals.append(
                {
                    "original_path": str(file_item.get("path", "")),
                    "workspace_input_path": "",
                    "category": str(file_item.get("category", "")),
                    "format": str(file_item.get("format", "")),
                    "size_bytes": 0,
                    "sha256": "0" * 64,
                    "preservation_status": "registered_missing",
                }
            )
            continue
        destination = inputs_dir / source_path.name
        if destination.resolve() != source_path.resolve():
            shutil.copyfile(source_path, destination)
        digest = _sha256(destination)
        originals.append(
            {
                "original_path": str(source_path),
                "workspace_input_path": str(destination),
                "category": str(file_item.get("category", "")),
                "format": str(file_item.get("format", "")),
                "size_bytes": destination.stat().st_size,
                "sha256": digest,
                "preservation_status": "preserved_unchanged",
            }
        )
        asset = _normalised_asset_for(file_item, workspace, destination)
        if asset:
            normalised_assets.append(asset)

    return {"originals": originals, "normalised_assets": normalised_assets}


def _state_from_intake(session_id: str, workspace_path: pathlib.Path, intake_data: dict, source_files: dict) -> dict:
    now = _utc_now()
    outputs = intake_data.get("outputs", {}).get("requested", [])
    return {
        "session_id": session_id,
        "created_at": now,
        "updated_at": now,
        "active_workflow": intake_data.get("purpose", {}).get("primary_use_case", "unknown"),
        "current_stage": "intake",
        "completed_stages": ["intake"],
        "blocked_stages": [],
        "selected_outputs": outputs,
        "safety_status": "pending",
        "paths": _paths_for(workspace_path),
        "intake_path": str(workspace_path / "intake" / "intake.json"),
        "file_manifest_path": str(workspace_path / "normalised" / "manifests" / "file_manifest.json"),
        "source_files": source_files,
        "brand": {
            "organisation": intake_data.get("branding", {}).get("brand", "Eyekyam Risk Resolutions"),
            "contact_emails": intake_data.get("branding", {}).get(
                "contact_emails",
                ["ashley@eyekyam.com", "vidya@eyekyam.com"],
            ),
            "client_branding_requested": bool(
                intake_data.get("branding", {}).get("client_branding_requested", False)
            ),
        },
        "human_review_required": True,
        "blocked_state": None,
        "output_permissions": {
            "internal": True,
            "client_safe": False,
            "external": False,
            "public": False,
            "reason": "Privacy guard has not run yet.",
        },
        "resume_hint": "Resume at ingestion after confirming source files remain available.",
    }


def resume_workspace(session_id: str, workspace_root: str) -> dict:
    workspace_root_path = pathlib.Path(workspace_root)
    workspace_path = workspace_root_path / session_id
    if not _safe_session_id(session_id):
        return _blocked_result(
            session_id,
            workspace_path,
            "unsafe_session_id",
            "Use a readable project/review slug without separators, traversal, or identifying detail.",
        )
    if not workspace_path.exists():
        return _blocked_result(
            session_id,
            workspace_path,
            "missing_workspace_state",
            "Create the workspace with confirmed intake before resume-only mode.",
            resume_hint="Run init_workspace.py with --intake-path pointing to confirmed intake JSON.",
        )
    state_path = workspace_path / "workspace_state.json"
    try:
        state = _load_json(state_path)
        _validate_workspace_state(state)
    except Exception:
        return _blocked_result(
            session_id,
            workspace_path,
            "invalid_workspace_state",
            "Repair or replace workspace_state.json before resuming this session.",
            resume_hint="Repair workspace_state.json against schemas/workspace_state.schema.json, then rerun resume.",
        )
    return {
        "status": "resumed",
        "session_id": session_id,
        "workspace_path": str(workspace_path),
        "state_path": str(state_path),
        "created": False,
        "resumed": True,
        "blocked": False,
        "returncode": 0,
    }


def create_workspace(
    session_id: str,
    workspace_root: str,
    intake_path: str | None = None,
    allow_resume: bool = True,
) -> dict:
    """Create a new workspace or resume an existing schema-valid workspace."""
    workspace_root_path = pathlib.Path(workspace_root)
    workspace_path = workspace_root_path / session_id
    append_operational_log = _import_context_store()

    if not _safe_session_id(session_id):
        return _blocked_result(
            session_id,
            workspace_path,
            "unsafe_session_id",
            "Use a readable project/review slug without separators, traversal, or identifying detail.",
        )
    if not _safe_workspace_root(workspace_root_path):
        return _blocked_result(
            session_id,
            workspace_path,
            "unsafe_workspace_root",
            "Choose a workspace root outside the uploadable gesi-review-suite package.",
        )

    state_path = workspace_path / "workspace_state.json"
    if state_path.exists() and allow_resume:
        result = resume_workspace(session_id, workspace_root)
        if result["status"] == "resumed":
            append_operational_log(
                str(workspace_path),
                {
                    "stage": "workspace_init",
                    "status": "resumed",
                    "path": "workspace_state.json",
                    "session_id": session_id,
                },
            )
        return result
    if state_path.exists() and not allow_resume:
        return _blocked_result(
            session_id,
            workspace_path,
            "workspace_exists",
            "A workspace already exists. Resume it or choose a new safe session ID.",
        )

    if not intake_path:
        return _blocked_result(
            session_id,
            workspace_path,
            "missing_intake_confirmation",
            "Confirm the complete intake, including workflow and requested outputs, before creating a new workspace.",
            resume_hint="Rerun init_workspace.py with --intake-path pointing to confirmed intake JSON.",
        )

    intake_file = pathlib.Path(intake_path)
    try:
        intake_data = _load_json(intake_file)
        _validate_intake(intake_data)
    except Exception:
        return _blocked_result(
            session_id,
            workspace_path,
            "invalid_intake_schema",
            "Provide an intake JSON that validates against schemas/intake.schema.json.",
            resume_hint="Fix the intake JSON, confirm it, and rerun workspace creation.",
        )

    if intake_data.get("intake_metadata", {}).get("confirmed") is not True:
        return _blocked_result(
            session_id,
            workspace_path,
            "missing_intake_confirmation",
            "Confirm the complete intake, including workflow and requested outputs, before creating a new workspace.",
            resume_hint="Set intake_metadata.confirmed to true only after human confirmation.",
        )

    intake_data_for_sources = dict(intake_data)
    intake_data_for_sources["_intake_base_dir"] = str(intake_file.parent)

    _create_directories(workspace_path)
    persisted_intake_path = workspace_path / "intake" / "intake.json"
    _atomic_write_json(persisted_intake_path, intake_data)
    source_files = register_intake_sources(str(workspace_path), intake_data_for_sources)
    state = _state_from_intake(session_id, workspace_path, intake_data, source_files)
    _validate_workspace_state(state)
    _atomic_write_json(state_path, state)
    append_operational_log(
        str(workspace_path),
        {
            "stage": "workspace_init",
            "status": "created",
            "path": "workspace_state.json",
            "session_id": session_id,
            "source_file_count": len(source_files["originals"]),
            "source_hashes": [item["sha256"] for item in source_files["originals"]],
        },
    )
    return {
        "status": "created",
        "session_id": session_id,
        "workspace_path": str(workspace_path),
        "state_path": str(state_path),
        "created": True,
        "resumed": False,
        "blocked": False,
        "returncode": 0,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Initialise or resume a GESI review session workspace.")
    parser.add_argument("--session-id", required=True, help="Readable project/review session slug")
    parser.add_argument("--workspace-root", required=True, help="Invocation workspace root path")
    parser.add_argument("--intake-path", help="Confirmed intake JSON path for new workspace creation")
    parser.add_argument("--allow-resume", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--resume-only", action="store_true", help="Resume an existing schema-valid workspace only")
    return parser


def main() -> None:
    args = _build_parser().parse_args()
    if args.resume_only:
        result = resume_workspace(args.session_id, args.workspace_root)
    else:
        result = create_workspace(
            args.session_id,
            args.workspace_root,
            args.intake_path,
            allow_resume=args.allow_resume,
        )
    returncode = int(result.pop("returncode", 0 if result.get("status") in {"created", "resumed"} else 1))
    print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit(returncode)


if __name__ == "__main__":
    main()

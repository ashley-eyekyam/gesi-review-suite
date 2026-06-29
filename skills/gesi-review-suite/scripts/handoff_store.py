"""Write and read schema-valid stage handoffs for a GESI review workspace."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from typing import Any

import jsonschema


HANDOFF_DIR = "handoffs"
HISTORY_DIR = "history"
LATEST_POINTER = "stage_handoff.json"
_SAFE_STAGE_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_ROOT = pathlib.Path(__file__).resolve().parents[1]
_SCHEMA_PATH = _ROOT / "schemas" / "stage_handoff.schema.json"


def _safe_stage(stage: str) -> str:
    if not isinstance(stage, str) or not _SAFE_STAGE_RE.fullmatch(stage):
        raise ValueError(
            "unsafe stage name: use only letters, numbers, underscores, and hyphens"
        )
    return stage


def _workspace(workspace_path: str) -> pathlib.Path:
    if not workspace_path:
        raise ValueError("workspace path is required")
    return pathlib.Path(workspace_path).expanduser().resolve()


def _handoff_path(workspace_path: str, stage: str) -> pathlib.Path:
    return _workspace(workspace_path) / HANDOFF_DIR / f"{_safe_stage(stage)}.json"


def _latest_path(workspace_path: str) -> pathlib.Path:
    return _workspace(workspace_path) / LATEST_POINTER


def _history_dir(workspace_path: str) -> pathlib.Path:
    return _workspace(workspace_path) / HANDOFF_DIR / HISTORY_DIR


def _load_schema() -> dict[str, Any]:
    return json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))


def _read_json(path: pathlib.Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return data


def _atomic_write_json(path: pathlib.Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, ensure_ascii=False, sort_keys=True)
            handle.write("\n")
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise


def _archive_existing(path: pathlib.Path, workspace_path: str, stage: str) -> None:
    if not path.exists():
        return
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    archive_path = _history_dir(workspace_path) / f"{_safe_stage(stage)}-{timestamp}.json"
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, archive_path)


def validate_handoff(data: dict) -> list:
    """Return validation error messages for a handoff payload."""
    if not isinstance(data, dict):
        return ["handoff payload must be a JSON object"]

    schema = _load_schema()
    validator = jsonschema.Draft202012Validator(schema)
    return [
        f"{'/'.join(str(part) for part in error.absolute_path) or '<root>'}: {error.message}"
        for error in sorted(validator.iter_errors(data), key=lambda err: list(err.path))
    ]


def write_handoff(stage: str, data: dict, workspace_path: str) -> str:
    """Validate and write a canonical per-stage handoff, then update latest pointer."""
    safe_stage = _safe_stage(stage)
    errors = validate_handoff(data)
    if errors:
        raise ValueError("handoff validation failed: " + "; ".join(errors))

    metadata_stage = data.get("handoff_metadata", {}).get("stage")
    if metadata_stage != safe_stage:
        raise ValueError("handoff_metadata.stage must match the requested stage")

    canonical_path = _handoff_path(workspace_path, safe_stage)
    latest_path = _latest_path(workspace_path)

    _archive_existing(canonical_path, workspace_path, safe_stage)
    _atomic_write_json(canonical_path, data)
    _atomic_write_json(latest_path, data)
    return str(canonical_path.resolve())


def read_handoff(stage: str, workspace_path: str) -> dict:
    """Read a stage handoff from `handoffs/<stage>.json`."""
    path = _handoff_path(workspace_path, stage)
    if not path.exists():
        raise FileNotFoundError(f"handoff not found for stage '{stage}': {path}")
    return _read_json(path)


def list_handoffs(workspace_path: str) -> list:
    """Return sorted stage names that have canonical handoff files."""
    handoff_dir = _workspace(workspace_path) / HANDOFF_DIR
    if not handoff_dir.exists():
        return []
    return sorted(
        path.stem
        for path in handoff_dir.glob("*.json")
        if path.is_file() and path.parent.name != HISTORY_DIR
    )


def latest_handoff(workspace_path: str) -> dict:
    """Read the latest compatibility pointer at `stage_handoff.json`."""
    path = _latest_path(workspace_path)
    if not path.exists():
        raise FileNotFoundError(f"latest handoff pointer not found: {path}")
    return _read_json(path)


def _load_input_file(input_file: str) -> dict[str, Any]:
    return _read_json(pathlib.Path(input_file).expanduser().resolve())


def _emit(data: Any) -> None:
    print(json.dumps(data, indent=2, sort_keys=True))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Write, read, list, or fetch latest GESI stage handoffs.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python handoff_store.py write --workspace /ws --stage intake --input data.json\n"
            "  python handoff_store.py read --workspace /ws --stage intake\n"
            "  python handoff_store.py list --workspace /ws\n"
            "  python handoff_store.py latest --workspace /ws\n"
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    write_parser = subparsers.add_parser("write", help="Write a stage handoff payload")
    write_parser.add_argument("--workspace", required=True, help="Path to session workspace")
    write_parser.add_argument("--stage", required=True, help="Stage identifier")
    write_parser.add_argument(
        "--input",
        dest="input_file",
        required=True,
        help="Path to JSON file containing the handoff payload",
    )

    read_parser = subparsers.add_parser("read", help="Read a stage handoff payload")
    read_parser.add_argument("--workspace", required=True, help="Path to session workspace")
    read_parser.add_argument("--stage", required=True, help="Stage identifier")

    list_parser = subparsers.add_parser("list", help="List all handoff stages in workspace")
    list_parser.add_argument("--workspace", required=True, help="Path to session workspace")

    latest_parser = subparsers.add_parser("latest", help="Read latest handoff pointer")
    latest_parser.add_argument("--workspace", required=True, help="Path to session workspace")

    args = parser.parse_args()

    try:
        if args.command == "write":
            data = _load_input_file(args.input_file)
            handoff_path = write_handoff(args.stage, data, args.workspace)
            _emit(
                {
                    "status": "ok",
                    "stage": args.stage,
                    "handoff_path": handoff_path,
                    "latest_path": str(_latest_path(args.workspace)),
                }
            )
        elif args.command == "read":
            _emit(read_handoff(args.stage, args.workspace))
        elif args.command == "list":
            _emit(list_handoffs(args.workspace))
        elif args.command == "latest":
            _emit(latest_handoff(args.workspace))
    except Exception as exc:
        print(f"handoff_store error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()

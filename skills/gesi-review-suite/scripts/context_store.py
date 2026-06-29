#!/usr/bin/env python3
"""Load, save, and log redacted session context for a GESI review workspace."""

from __future__ import annotations

import argparse
import json
import pathlib
import tempfile
from datetime import UTC, datetime
from typing import Any


CONTEXT_FILENAME = "context.json"
LOG_FILENAME = "operations.jsonl"
ALLOWED_LOG_KEYS = {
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
SENSITIVE_LOG_KEYS = {
    "raw_answer",
    "raw_answers",
    "answers",
    "source_file_contents",
    "source_contents",
    "sensitive_snippet",
    "row_values",
    "raw_rows",
}


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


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


def load_context(workspace_path: str) -> dict:
    """Load context from <workspace_path>/context.json, returning {} when absent."""
    context_path = pathlib.Path(workspace_path) / CONTEXT_FILENAME
    if not context_path.exists():
        return {}
    data = json.loads(context_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("context.json must contain a JSON object")
    return data


def save_context(data: dict, workspace_path: str) -> None:
    """Merge and atomically persist session context."""
    if not isinstance(data, dict):
        raise TypeError("context data must be a dict")
    workspace = pathlib.Path(workspace_path)
    current = load_context(str(workspace))
    current.update(data)
    _atomic_write_json(workspace / CONTEXT_FILENAME, current)


def _redacted_log_entry(entry: dict) -> dict:
    clean: dict[str, Any] = {
        "timestamp": entry.get("timestamp") or _utc_now(),
        "stage": str(entry.get("stage", "unknown")),
        "status": str(entry.get("status", "unknown")),
    }
    for key in ("path", "reason", "session_id"):
        if key in entry and entry[key] is not None:
            clean[key] = str(entry[key])
    warnings = entry.get("warning_ids", [])
    if warnings is None:
        warnings = []
    if not isinstance(warnings, list):
        warnings = [str(warnings)]
    clean["warning_ids"] = [str(item) for item in warnings]
    if "source_hashes" in entry:
        hashes = entry["source_hashes"]
        clean["source_hashes"] = [str(item) for item in hashes] if isinstance(hashes, list) else [str(hashes)]
    if "source_file_count" in entry:
        clean["source_file_count"] = int(entry["source_file_count"])
    if entry.get("error") is not None:
        clean["error"] = "[redacted]"
    for key in SENSITIVE_LOG_KEYS:
        clean.pop(key, None)
    return {key: value for key, value in clean.items() if key in ALLOWED_LOG_KEYS}


def append_operational_log(workspace_path: str, entry: dict) -> str:
    """Append a redacted operational entry to logs/operations.jsonl."""
    log_dir = pathlib.Path(workspace_path) / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / LOG_FILENAME
    clean = _redacted_log_entry(entry)
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(clean, sort_keys=True) + "\n")
    return str(log_path)


def _parse_data_json(value: str) -> dict:
    data = json.loads(value)
    if not isinstance(data, dict):
        raise argparse.ArgumentTypeError("--data-json must decode to a JSON object")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Load, save, or log GESI review session context.")
    parser.add_argument("--command", choices=["load", "save", "log"], help="Command mode.")
    parser.add_argument("--workspace-path", "--workspace", dest="workspace_path", help="Path to session workspace.")
    parser.add_argument("--data-json", type=_parse_data_json, help="JSON object for save or log commands.")

    subparsers = parser.add_subparsers(dest="subcommand")
    load_parser = subparsers.add_parser("load", help="Load context from workspace")
    load_parser.add_argument("--workspace", required=True, help="Path to session workspace")

    save_parser = subparsers.add_parser("save", help="Save a key-value pair to context")
    save_parser.add_argument("--workspace", required=True, help="Path to session workspace")
    save_parser.add_argument("--key", required=True, help="Context key to set")
    save_parser.add_argument("--value", required=True, help="Value to set, parsed as JSON when possible")

    log_parser = subparsers.add_parser("log", help="Append a redacted operational log entry")
    log_parser.add_argument("--workspace", required=True, help="Path to session workspace")
    log_parser.add_argument("--data-json", required=True, type=_parse_data_json, help="JSON object to log")

    args = parser.parse_args()
    command = args.command or args.subcommand
    workspace_path = args.workspace_path or getattr(args, "workspace", None)
    if not command:
        parser.error("a command is required")
    if not workspace_path:
        parser.error("--workspace-path is required")

    if command == "load":
        print(json.dumps({"status": "loaded", "data": load_context(workspace_path)}, indent=2, sort_keys=True))
    elif command == "save":
        if args.command:
            data = args.data_json or {}
        else:
            try:
                value = json.loads(args.value)
            except json.JSONDecodeError:
                value = args.value
            data = {args.key: value}
        save_context(data, workspace_path)
        print(json.dumps({"status": "saved", "data": load_context(workspace_path)}, indent=2, sort_keys=True))
    elif command == "log":
        data = args.data_json or {}
        log_path = append_operational_log(workspace_path, data)
        print(json.dumps({"status": "logged", "log_path": log_path}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

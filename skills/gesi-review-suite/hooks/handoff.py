"""Stage handoff hook for the GESI review workflow."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any


_ROOT = pathlib.Path(__file__).resolve().parents[1]
_SCRIPTS_DIR = _ROOT / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import handoff_store  # noqa: E402


def write_handoff(stage: str, data: dict, workspace_path: str) -> str:
    """Delegate canonical storage and return the latest compatibility pointer path."""
    handoff_store.write_handoff(stage, data, workspace_path)
    return str((pathlib.Path(workspace_path).expanduser().resolve() / "stage_handoff.json"))


def _read_json(path: pathlib.Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Write a schema-valid stage handoff and update the latest pointer."
    )
    parser.add_argument("--stage", required=True, help="Completing stage name")
    parser.add_argument("--workspace-path", required=True, help="Session workspace path")
    parser.add_argument("--data-file", required=True, help="Path to handoff data JSON file")
    args = parser.parse_args()

    try:
        data = _read_json(pathlib.Path(args.data_file).expanduser().resolve())
        pointer_path = write_handoff(args.stage, data, args.workspace_path)
        print(
            json.dumps(
                {
                    "status": "ok",
                    "stage": args.stage,
                    "handoff_path": pointer_path,
                },
                indent=2,
                sort_keys=True,
            )
        )
    except Exception as exc:
        print(f"handoff hook error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()

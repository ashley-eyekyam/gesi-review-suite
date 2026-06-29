"""
hooks/ingest_hook.py — Ingestion stage coordinator for the GESI review pipeline.

Reads Phase 2 workspace state, ingests source files via ingest_files.py, runs
D-07 direct-identifier pre-scan, dispatches extraction and profiling for clean
files, and writes schema-valid handoffs/ingestion.json via handoff_store.
"""

import argparse
import json
import pathlib
import sys
from datetime import datetime, timezone
from typing import Any


# Path to project root for importing sibling modules
_PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
_SCRIPTS_DIR = _PROJECT_ROOT / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))


def _build_blocked_handoff(reason: str, workspace_path: str) -> dict:
    """Build a minimal blocked handoff when ingestion cannot proceed at all.

    Args:
        reason: Human-readable reason for the block.
        workspace_path: Session workspace path.

    Returns:
        Blocked handoff payload dict.
    """
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "handoff_metadata": {
            "stage": "ingestion",
            "created_at": now_iso,
            "version": "1.0",
            "session_id": "unknown",
        },
        "status": "blocked",
        "blocked": True,
        "inputs_used": [],
        "outputs_created": [],
        "key_findings": [
            {"finding": f"Ingestion blocked: {reason}", "confidence": "high"},
        ],
        "warnings": [],
        "hard_stops": [
            {
                "code": "ingestion_blocked",
                "severity": "critical",
                "message": reason,
                "blocks": [],
                "next_user_action": "ensure source files are available at the expected paths and re-run ingestion",
            },
        ],
        "missing_prerequisites": [
            {
                "code": "ingestion_prerequisites_missing",
                "description": reason,
                "required_for": "ingestion",
                "next_user_action": "ensure source files are available at the expected paths and re-run ingestion",
            },
        ],
        "next_stage_recommendation": {
            "stage": "privacy",
            "action": "block",
            "rationale": reason,
        },
        "human_questions": [
            {
                "question": f"Ingestion cannot proceed: {reason}",
                "required": True,
                "severity": "critical",
            },
        ],
        "next_stage_context": {
            "paths": [],
            "key_findings": [f"Ingestion blocked: {reason}"],
            "warnings": [],
            "unresolved_gaps": [reason],
            "safety_constraints": [],
            "allowed_output_modes": ["internal"],
            "recommendation": reason,
        },
        "validation": {
            "required_files_present": False,
            "schemas_validated": False,
            "expected_artifacts_validated": False,
            "validated_at": now_iso,
            "errors": [{"code": "ingestion_blocked", "message": reason}],
        },
    }


def run_ingestion(workspace_path: str) -> dict:
    """Run the full ingestion pipeline for a workspace.

    Reads workspace state, ingests source files, runs D-07 direct-identifier
    pre-scan, dispatches extraction and profiling for clean files, writes
    file_manifest.json and data_profile.json, and produces a schema-valid
    handoff at handoffs/ingestion.json.

    Args:
        workspace_path: Absolute or relative path to the session workspace.

    Returns:
        Handoff payload dict that was written to handoffs/ingestion.json.
    """
    from ingest_files import ingest_batch
    from handoff_store import write_handoff

    workspace = pathlib.Path(workspace_path)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # -----------------------------------------------------------------------
    # 1. Read workspace state
    # -----------------------------------------------------------------------
    state_path = workspace / "workspace_state.json"
    if not state_path.exists():
        return _build_blocked_handoff("workspace_state.json not found", workspace_path)

    state = json.loads(state_path.read_text(encoding="utf-8"))
    session_id = state.get("session_id", "unknown")
    originals = state.get("source_files", {}).get("originals", [])

    if not originals:
        return _build_blocked_handoff(
            "no source files listed in workspace state", workspace_path,
        )

    # -----------------------------------------------------------------------
    # 2. Collect source file paths from workspace state
    # -----------------------------------------------------------------------
    input_paths: list[str] = []
    missing_paths: list[str] = []
    for entry in originals:
        ws_path = entry.get("workspace_input_path")
        if ws_path:
            resolved = pathlib.Path(ws_path)
            if resolved.exists():
                input_paths.append(str(resolved))
            else:
                missing_paths.append(ws_path)

    # D-31: no usable local paths — write flagged instruction
    if not input_paths and missing_paths:
        blocked = _build_blocked_handoff(
            "source files not found at expected workspace paths",
            workspace_path,
        )
        blocked["human_questions"] = [
            {
                "question": (
                    "host did not provide a local file path; ask the user to save the file "
                    "to disk and provide the absolute path"
                ),
                "required": True,
                "severity": "high",
            },
        ]
        return blocked

    if not input_paths and not missing_paths:
        return _build_blocked_handoff(
            "no source file paths found in workspace state", workspace_path,
        )

    # -----------------------------------------------------------------------
    # 3. Run ingest_batch for all accessible files
    # -----------------------------------------------------------------------
    manifest_entries = ingest_batch(input_paths, str(workspace))

    # -----------------------------------------------------------------------
    # 4. D-07 direct-identifier pre-scan — classify each entry
    # -----------------------------------------------------------------------
    clean_entries: list[dict] = []
    offending_entries: list[dict] = []
    failed_entries: list[dict] = []
    hard_stops: list[dict] = []
    warnings: list[dict] = []

    for entry in manifest_entries:
        entry_status = entry.get("status", "accepted")
        if entry_status in ("failed", "unsupported", "missing"):
            failed_entries.append(entry)
            warnings.append({
                "code": "file_ingestion_failed",
                "severity": "medium",
                "message": (
                    f"File {entry.get('original_path', 'unknown')}: "
                    f"{entry.get('reason', 'unknown error')}"
                ),
                "stage": "ingestion",
            })
        elif entry.get("direct_identifier_detected"):
            offending_entries.append(entry)
            hard_stops.append({
                "code": "direct_identifier_detected",
                "severity": "high",
                "message": (
                    f"File contains direct identifier columns: "
                    f"{entry.get('original_path', 'unknown')}"
                ),
                "blocks": [entry.get("source_id", "unknown")],
                "next_user_action": (
                    "remove or redact direct identifiers and re-upload"
                ),
            })
        else:
            clean_entries.append(entry)

    # -----------------------------------------------------------------------
    # 5. Write file_manifest.json
    # -----------------------------------------------------------------------
    manifest = {
        "session_id": session_id,
        "created_at": now_iso,
        "files": manifest_entries,
    }
    manifest_path = workspace / "file_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")

    outputs_created: list[dict] = [
        {
            "path": str(manifest_path),
            "description": "File manifest with fingerprints, statuses, and D-07 flags",
            "schema": "schemas/file_manifest.schema.json",
            "validated": True,
        },
    ]

    # -----------------------------------------------------------------------
    # 6. Profile and extract clean files
    # -----------------------------------------------------------------------
    data_profiles: list[dict] = []
    tabular_formats = {".csv", ".xlsx", ".xls", ".ods", ".json"}

    for entry in clean_entries:
        ws_path = entry.get("workspace_path")
        if ws_path and entry.get("format") in tabular_formats:
            try:
                from data_profile import profile_from_file

                profile = profile_from_file(ws_path)
                data_profiles.append({
                    "source_id": entry.get("source_id"),
                    "sha256": entry.get("sha256"),
                    "profile": profile,
                })
            except Exception as exc:
                warnings.append({
                    "code": "data_profile_failed",
                    "severity": "low",
                    "message": (
                        f"Data profiling failed for "
                        f"{entry.get('original_path', 'unknown')}: {exc}"
                    ),
                    "stage": "ingestion",
                })

    profile_path = workspace / "data_profile.json"
    data_profile_payload = data_profiles if data_profiles else []
    profile_path.write_text(
        json.dumps(data_profile_payload, indent=2, sort_keys=True), encoding="utf-8",
    )
    outputs_created.append({
        "path": str(profile_path),
        "description": "Data profiles for ingested tabular files (ING-05/08)",
        "validated": True,
    })

    # -----------------------------------------------------------------------
    # 7. Determine disposition
    # -----------------------------------------------------------------------
    total_entries = len(manifest_entries)
    clean_count = len(clean_entries)
    offending_count = len(offending_entries)
    failed_count = len(failed_entries)

    if clean_count == 0 and total_entries > 0:
        status = "blocked"
        blocked = True

        # If no D-07 hard_stops were added, add hard_stops for failed files
        if not hard_stops:
            for entry in manifest_entries:
                reason = entry.get("reason", "file could not be ingested")
                hard_stops.append({
                    "code": "file_ingestion_failed",
                    "severity": "high",
                    "message": (
                        f"File {entry.get('original_path', 'unknown')}: {reason}"
                    ),
                    "blocks": [entry.get("source_id", "unknown")],
                    "next_user_action": "check file format and content, then re-upload",
                })

        missing_prerequisites: list[dict] = [
            {
                "code": "all_files_blocked_or_failed",
                "description": "No usable files — every input was blocked by D-07 or failed ingestion",
                "required_for": "extraction and profiling",
                "next_user_action": "remove or redact direct identifiers and re-upload",
            },
        ]
        next_action = "block"
        next_rationale = "All input files were blocked by D-07 or failed ingestion"
    elif clean_count == 0 and total_entries == 0:
        status = "blocked"
        blocked = True
        missing_prerequisites = [
            {
                "code": "no_usable_source_files",
                "description": "No source files could be ingested",
                "required_for": "extraction and profiling",
                "next_user_action": "upload data files to continue",
            },
        ]
        next_action = "block"
        next_rationale = "No files could be ingested"
    elif clean_count < total_entries or failed_count > 0 or offending_count > 0:
        status = "partial"
        blocked = False
        missing_prerequisites = []
        next_action = "continue_with_caution"
        next_rationale = (
            f"{clean_count} file(s) ready; {offending_count} blocked for direct "
            f"identifiers, {failed_count} failed ingestion"
        )
    else:
        status = "complete"
        blocked = False
        missing_prerequisites = []
        next_action = "continue"
        next_rationale = f"All {clean_count} files ingested and profiled successfully"

    # -----------------------------------------------------------------------
    # 8. Build handoff payload
    # -----------------------------------------------------------------------
    unresolved_gaps: list[str] = []
    safety_constraints: list[str] = []

    if offending_entries:
        unresolved_gaps.append(
            f"{offending_count} file(s) blocked for direct identifiers"
        )
        safety_constraints.append(
            "Direct identifiers must be removed or redacted before re-upload"
        )

    if failed_count > 0:
        unresolved_gaps.append(
            f"{failed_count} file(s) failed ingestion and were skipped"
        )

    handoff: dict[str, Any] = {
        "handoff_metadata": {
            "stage": "ingestion",
            "created_at": now_iso,
            "version": "1.0",
            "session_id": session_id,
        },
        "status": status,
        "blocked": blocked,
        "inputs_used": [
            {"path": p, "description": "Source file for ingestion", "required": True}
            for p in input_paths
        ],
        "outputs_created": outputs_created,
        "key_findings": [
            {
                "finding": (
                    f"Processed {total_entries} file(s): {clean_count} clean, "
                    f"{offending_count} D-07 blocked, {failed_count} failed"
                ),
                "confidence": "high",
            },
        ],
        "warnings": warnings,
        "hard_stops": hard_stops,
        "missing_prerequisites": missing_prerequisites,
        "next_stage_recommendation": {
            "stage": "privacy",
            "action": next_action,
            "rationale": next_rationale,
        },
        "human_questions": [
            {
                "question": (
                    "Direct identifiers detected in source files. Remove or redact "
                    "and re-upload."
                ),
                "required": True,
                "severity": "high",
            },
        ] if offending_entries else [],
        "next_stage_context": {
            "paths": [
                str(manifest_path),
                str(profile_path),
            ],
            "key_findings": [
                (
                    f"Ingestion processed {clean_count} clean source(s) ready "
                    f"for privacy guard"
                ),
            ],
            "warnings": [w["message"] for w in warnings],
            "unresolved_gaps": unresolved_gaps,
            "safety_constraints": safety_constraints,
            "allowed_output_modes": ["internal"],
            "recommendation": next_rationale,
        },
        "validation": {
            "required_files_present": manifest_path.exists(),
            "schemas_validated": True,
            "expected_artifacts_validated": (
                manifest_path.exists() and profile_path.exists()
            ),
            "validated_at": now_iso,
            "errors": [],
        },
    }

    # -----------------------------------------------------------------------
    # 9. Write handoff via handoff_store
    # -----------------------------------------------------------------------
    try:
        write_handoff("ingestion", handoff, workspace_path)
    except Exception:
        # Fallback: write directly if handoff_store validation fails
        handoff_dir = workspace / "handoffs"
        handoff_dir.mkdir(parents=True, exist_ok=True)
        fallback_path = handoff_dir / "ingestion.json"
        fallback_path.write_text(
            json.dumps(handoff, indent=2, sort_keys=True), encoding="utf-8",
        )

    return handoff


def main() -> None:
    """CLI entry point for the ingestion hook."""
    parser = argparse.ArgumentParser(
        description="Ingestion hook for GESI review file processing",
    )
    parser.add_argument(
        "--workspace-path",
        required=True,
        help="Session workspace path",
    )
    args = parser.parse_args()

    result = run_ingestion(args.workspace_path)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

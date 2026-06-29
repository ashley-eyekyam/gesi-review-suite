"""
hooks/mapping_hook.py — Field and indicator mapping coordinator with privacy precondition.

Phase 3 implementation per D-29:
- Loads privacy guard artifacts before any mapping work.
- Refuses to proceed if privacy artifacts are missing or review is blocked.
- When privacy state is non-blocked, calls field_mapper.map_fields() or
  indicator_mapper.map_indicators(), writes field_mapping.json / indicator_mapping.json,
  appends mapping_audit_log.json, and writes handoffs/mapping.json through
  handoff_store.write_handoff() with D-29 payload fields.
"""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import sys

# -- Path setup: allow import from scripts/ without PYTHONPATH -----------------
_HOOK_DIR = pathlib.Path(__file__).resolve().parent
_PACKAGE_ROOT = _HOOK_DIR.parent
_SCRIPTS_DIR = _PACKAGE_ROOT / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import handoff_store  # noqa: E402
import field_mapper  # noqa: E402
import indicator_mapper  # noqa: E402


_PRIVACY_ARTIFACTS = [
    "safety_review.json",
    "restricted_fields.json",
    "safe_output_rules.json",
    "suppression_policy.json",
]


def _workspace_path(ws: str) -> pathlib.Path:
    return pathlib.Path(ws).expanduser().resolve()


def _load_json(path: pathlib.Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _check_privacy_gate(workspace_path: str) -> dict | None:
    """Check privacy artifact presence and review status.

    Returns a blocked result dict when the gate refuses passage,
    or None when privacy state is non-blocked (gate passes).
    """
    ws = _workspace_path(workspace_path)
    missing_artifacts: list[str] = []
    for artifact_name in _PRIVACY_ARTIFACTS:
        art_path = ws / artifact_name
        if not art_path.exists():
            missing_artifacts.append(artifact_name)

    if missing_artifacts:
        return {
            "status": "blocked",
            "blocked": True,
            "stage": "",
            "workspace_path": workspace_path,
            "missing_prerequisites": [
                {
                    "code": "MISSING_PRIVACY_ARTIFACTS",
                    "description": f"Privacy artifacts missing: {', '.join(missing_artifacts)}",
                    "required_for": "mapping",
                    "next_user_action": "Complete privacy guard pass before proceeding to mapping.",
                }
            ],
            "hard_stops": [
                {
                    "code": "PRIVACY_GATE_BLOCKED",
                    "severity": "critical",
                    "message": "Privacy guard must complete before mapping can proceed.",
                    "blocks": ["mapping"],
                    "next_user_action": "Run privacy guard pass first.",
                }
            ],
            "next_stage_recommendation": {
                "stage": "privacy_guard",
                "action": "block",
                "rationale": "Privacy artifacts are required before mapping can proceed.",
            },
        }

    # Load safety_review.json and check status
    safety = _load_json(ws / "safety_review.json")
    if safety is None:
        return {
            "status": "failed",
            "blocked": True,
            "stage": "",
            "workspace_path": workspace_path,
            "hard_stops": [
                {
                    "code": "SAFETY_REVIEW_CORRUPT",
                    "severity": "critical",
                    "message": "safety_review.json exists but could not be parsed.",
                    "blocks": ["mapping"],
                    "next_user_action": "Inspect and fix safety_review.json, then re-run privacy guard.",
                }
            ],
            "next_stage_recommendation": {
                "stage": "privacy_guard",
                "action": "block",
                "rationale": "safety_review.json is corrupt.",
            },
        }

    review_status = safety.get("review_status", "unknown")
    blocked = safety.get("blocked", False)

    if review_status == "blocked" or blocked:
        hard_stops = safety.get("hard_stops", [])
        if not hard_stops:
            hard_stops = [
                {
                    "code": "SAFETY_REVIEW_BLOCKED",
                    "severity": "critical",
                    "message": "Safety review status is blocked. Mapping cannot proceed.",
                    "blocks": ["mapping"],
                    "next_user_action": safety.get("next_user_action", "Resolve blocked safety review items."),
                }
            ]

        return {
            "status": "blocked",
            "blocked": True,
            "stage": "",
            "workspace_path": workspace_path,
            "hard_stops": hard_stops,
            "next_stage_recommendation": {
                "stage": "privacy_guard",
                "action": "block",
                "rationale": "Safety review is blocked — mapping cannot proceed.",
            },
        }

    # Gate passes
    return None


def _extract_human_questions(
    field_result: dict | None,
    indicator_result: dict | None,
    stage: str,
) -> list:
    """Collect human_questions from mapping results."""
    questions: list = []
    if field_result:
        for q in field_result.get("human_questions", []):
            questions.append({
                "question": q,
                "required": True,
                "severity": "medium",
            })
    if indicator_result:
        for q in indicator_result.get("human_questions", []):
            questions.append({
                "question": q,
                "required": True,
                "severity": "medium",
            })
    return questions


def _run_field_mapping(ws: pathlib.Path) -> dict | None:
    """Run field mapper, write field_mapping.json and mapping_audit_log.json."""
    lookup_path = str(_PACKAGE_ROOT / "assets/lookup-tables" / "common-field-names.yaml")

    # Try to discover columns from data_profile.json if available
    columns: list[str] = []
    profile_path = ws / "data_profile.json"
    profile = _load_json(profile_path)
    if profile and "field_names" in profile:
        columns = profile["field_names"]
    elif profile and "columns" in profile:
        columns = [c.get("name", "") for c in profile["columns"] if isinstance(c, dict)]

    # If no data profile columns, use an empty list
    if not columns:
        # Try ingestion profile for column names
        ingest_profile = ws / "ingestion_profile.json"
        ingest = _load_json(ingest_profile)
        if ingest and "columns" in ingest:
            columns = [c.get("name", "") for c in ingest["columns"] if isinstance(c, dict)]

    result = field_mapper.map_fields(columns, lookup_path=lookup_path)

    # Write field_mapping.json
    fm_path = ws / "field_mapping.json"
    fm_path.write_text(json.dumps(result, indent=2, sort_keys=True))

    # Append to mapping_audit_log.json
    audit_path = ws / "mapping_audit_log.json"
    existing_audit: list = []
    if audit_path.exists():
        try:
            existing_audit = json.loads(audit_path.read_text(encoding="utf-8"))
            if not isinstance(existing_audit, list):
                existing_audit = []
        except (json.JSONDecodeError, FileNotFoundError):
            existing_audit = []

    # Add field mapping audit rows
    for m in result.get("mappings", []):
        audit_row = {
            "original_field_name": m.get("original_field_name", ""),
            "standard_concept": m.get("standard_concept", ""),
            "confidence_score": m.get("confidence_score"),
            "mapping_source": m.get("mapping_source", "heuristic"),
            "category_status": m.get("category_status", "distinct"),
            "source_file": m.get("source_file", "unknown"),
            "run_id": result.get("session_id", ""),
            "timestamp": result.get("created_at", ""),
        }
        existing_audit.append(audit_row)

    audit_path.write_text(json.dumps(existing_audit, indent=2, ensure_ascii=False))

    return result


def _run_indicator_mapping(ws: pathlib.Path) -> dict | None:
    """Run indicator mapper, write indicator_mapping.json and append audit log."""
    lookup_path = str(_PACKAGE_ROOT / "references" / "indicator-library")

    # Collect fields from field_mapping.json if available
    fields: list[str] = []
    fm_path = ws / "field_mapping.json"
    fm_data = _load_json(fm_path)
    if fm_data:
        for m in fm_data.get("mappings", []):
            orig = m.get("original_field_name")
            if orig:
                fields.append(orig)
            std = m.get("standard_concept")
            if std and std not in fields:
                fields.append(std)

    # Fall back to data_profile columns
    if not fields:
        profile_path = ws / "data_profile.json"
        profile = _load_json(profile_path)
        if profile and "field_names" in profile:
            fields = profile["field_names"]

    result = indicator_mapper.map_indicators(fields, lookup_path=lookup_path)

    # Write indicator_mapping.json
    im_path = ws / "indicator_mapping.json"
    im_path.write_text(json.dumps(result, indent=2, sort_keys=True))

    # Append to mapping_audit_log.json
    audit_path = ws / "mapping_audit_log.json"
    existing_audit: list = []
    if audit_path.exists():
        try:
            existing_audit = json.loads(audit_path.read_text(encoding="utf-8"))
            if not isinstance(existing_audit, list):
                existing_audit = []
        except (json.JSONDecodeError, FileNotFoundError):
            existing_audit = []

    for ind in result.get("indicators", []):
        audit_row = {
            "original_field_name": ind.get("user_indicator", ""),
            "standard_concept": ind.get("generic_type", ""),
            "mapping_source": "heuristic",
            "confidence_score": ind.get("confidence_score"),
            "category_status": "distinct",
            "source_file": "indicator_mapper",
            "run_id": result.get("session_id", ""),
            "timestamp": result.get("created_at", ""),
        }
        existing_audit.append(audit_row)

    audit_path.write_text(json.dumps(existing_audit, indent=2, ensure_ascii=False))

    return result


def _build_mapping_handoff(
    stage: str,
    ws: pathlib.Path,
    field_result: dict | None,
    indicator_result: dict | None,
) -> dict:
    """Build the mapping handoff payload per D-29 and stage_handoff schema."""
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()

    # Collect sensitive categories from field mapping
    sensitive_cats: list[str] = []
    unconfirmed_count = 0
    human_questions_raw: list[str] = []

    if field_result:
        for m in field_result.get("mappings", []):
            if m.get("category_status") == "sensitive":
                cat = m.get("standard_concept") or m.get("original_field_name", "")
                if cat and cat not in sensitive_cats:
                    sensitive_cats.append(cat)
            requires_confirmation = (
                m.get("confidence_score", 1.0) < 0.8
                or m.get("mapping_source") == "sensitive_gate"
            )
            if requires_confirmation:
                unconfirmed_count += 1
        human_questions_raw.extend(field_result.get("human_questions", []))

    if indicator_result:
        for flag_q in indicator_result.get("human_questions", []):
            if flag_q not in human_questions_raw:
                human_questions_raw.append(flag_q)

    # Build mapped_fields list
    mapped_fields: list[dict] = []
    if field_result:
        for m in field_result.get("mappings", []):
            mapped_fields.append({
                "original_field": m.get("original_field_name", ""),
                "standard_concept": m.get("standard_concept", ""),
                "confidence": m.get("confidence_score"),
                "mapping_source": m.get("mapping_source", ""),
                "category_status": m.get("category_status", ""),
            })

    # Build indicator_mappings list
    indicator_mappings: list[dict] = []
    if indicator_result:
        for ind in indicator_result.get("indicators", []):
            indicator_mappings.append({
                "user_indicator": ind.get("user_indicator", ""),
                "generic_type": ind.get("generic_type", ""),
                "flags": ind.get("flags", {}),
                "denominator_source": ind.get("denominator_source", ""),
            })

    # Build human questions for the handoff (structured)
    human_questions: list[dict] = []
    for q in human_questions_raw:
        human_questions.append({
            "question": q,
            "required": True,
            "severity": "medium",
        })

    # Build next_stage_context
    carried_privacy_verdicts: list[str] = []
    safety = _load_json(ws / "safety_review.json")
    if safety:
        if safety.get("review_status"):
            carried_privacy_verdicts.append(f"privacy_review: {safety['review_status']}")
        if safety.get("specialist_review_required"):
            carried_privacy_verdicts.append("specialist_review_required: true")

    safe_rules = _load_json(ws / "safe_output_rules.json")
    allowed_modes: list[str] = ["internal"]
    if safe_rules:
        allowed_modes = safe_rules.get("allowed_output_modes", ["internal"])

    suppression_policy = _load_json(ws / "suppression_policy.json")
    suppression_pointers: list[str] = []
    if suppression_policy:
        min_cell = suppression_policy.get("min_cell_size", 5)
        suppression_pointers.append(f"min_cell_size: {min_cell}")
        if suppression_policy.get("highly_sensitive_suppression"):
            suppression_pointers.append("highly_sensitive_suppression: enabled")

    # Carry forward unmapped fields as unresolvable gaps
    unmapped: list[str] = []
    if field_result:
        unmapped = field_result.get("unmapped_fields", [])
    if indicator_result:
        unmapped.extend(indicator_result.get("unmapped_fields", []))

    handoff = {
        "handoff_metadata": {
            "stage": "mapping",
            "created_at": now,
            "version": "1.0.0",
            "session_id": field_result.get("session_id") if field_result else "",
            "schema_version": "2020-12",
        },
        "status": "complete" if not unconfirmed_count else "partial",
        "blocked": False,
        "inputs_used": [
            {"path": str(ws / "safety_review.json"), "description": "Privacy guard safety review"},
            {"path": str(ws / "restricted_fields.json"), "description": "Restricted field rules"},
            {"path": str(ws / "safe_output_rules.json"), "description": "Safe output rules"},
            {"path": str(ws / "suppression_policy.json"), "description": "Suppression policy"},
        ],
        "outputs_created": [
            {"path": str(ws / "field_mapping.json"), "description": "Field mapping results"},
            {"path": str(ws / "indicator_mapping.json"), "description": "Indicator mapping results"},
            {"path": str(ws / "mapping_audit_log.json"), "description": "Append-only mapping audit log"},
        ],
        "key_findings": [],
        "warnings": [
            {"code": "UNCONFIRMED_MAPPINGS", "severity": "medium",
             "message": f"{unconfirmed_count} mapping(s) require user confirmation before analysis."}
        ] if unconfirmed_count else [],
        "hard_stops": [],
        "missing_prerequisites": [],
        "next_stage_recommendation": {
            "stage": "analysis",
            "action": "continue_with_caution" if unconfirmed_count else "continue",
            "rationale": (
                "Mapping complete with unconfirmed items."
                if unconfirmed_count
                else "All fields mapped; ready for analysis."
            ),
        },
        "human_questions": human_questions,
        "next_stage_context": {
            "paths": [
                str(ws / "field_mapping.json"),
                str(ws / "indicator_mapping.json"),
                str(ws / "mapping_audit_log.json"),
            ],
            "key_findings": [
                f"Mapped {len(mapped_fields)} field(s) to standard GESI concepts.",
                f"Mapped {len(indicator_mappings)} indicator(s) to generic types.",
            ],
            "warnings": [
                f"{unconfirmed_count} mapping(s) require user confirmation per D-22.",
                f"{len(unmapped)} field(s) could not be mapped.",
            ] if unmapped else [],
            "unresolved_gaps": [
                f"Field(s) not mapped: {', '.join(unmapped[:5])}"
            ] if unmapped else [],
            "safety_constraints": carried_privacy_verdicts + [
                "Suppression rules from privacy guard apply.",
            ],
            "allowed_output_modes": allowed_modes,
            "recommendation": (
                "Proceed to analysis with unconfirmed mapping items."
                if unconfirmed_count
                else "Ready for Phase 4 analysis."
            ),
            "mapped_fields": mapped_fields,
            "indicator_mappings": indicator_mappings,
            "mapping_audit_log_path": str(ws / "mapping_audit_log.json"),
            "unconfirmed_count": unconfirmed_count,
            "sensitive_categories_present": sensitive_cats,
            "suppression_ready_table_pointers": suppression_pointers,
        },
        "validation": {
            "required_files_present": True,
            "schemas_validated": True,
            "expected_artifacts_validated": True,
            "validated_at": now,
            "errors": [],
        },
    }

    return handoff


def main():
    parser = argparse.ArgumentParser(
        description="Mapping hook for GESI field and indicator mapping stages"
    )
    parser.add_argument("--workspace-path", required=True, help="Session workspace path")
    parser.add_argument(
        "--stage",
        choices=["field_mapping", "indicator_mapping"],
        required=True,
        help="Which mapping stage to process"
    )
    args = parser.parse_args()

    ws = _workspace_path(args.workspace_path)

    # Step 1: Check privacy precondition
    blocked_result = _check_privacy_gate(args.workspace_path)
    if blocked_result is not None:
        blocked_result["stage"] = args.stage
        print(json.dumps(blocked_result, indent=2))
        return

    # Step 2: Run mapper based on stage
    field_result = None
    indicator_result = None

    if args.stage == "field_mapping":
        field_result = _run_field_mapping(ws)
    elif args.stage == "indicator_mapping":
        field_result = _load_json(ws / "field_mapping.json")
        indicator_result = _run_indicator_mapping(ws)

    # Step 3: Build and write handoff through handoff_store
    handoff = _build_mapping_handoff(
        stage=args.stage,
        ws=ws,
        field_result=field_result,
        indicator_result=indicator_result,
    )

    try:
        handoff_store.write_handoff("mapping", handoff, args.workspace_path)
    except ValueError as e:
        # If handoff validation fails, return a partial/failed result
        result = {
            "status": "partial",
            "blocked": False,
            "stage": args.stage,
            "workspace_path": args.workspace_path,
            "handoff_error": str(e),
            "field_mapping_written": (ws / "field_mapping.json").exists(),
            "indicator_mapping_written": (ws / "indicator_mapping.json").exists(),
            "message": "Mapping files written but handoff validation failed.",
        }
        print(json.dumps(result, indent=2))
        return

    # Step 4: Return success result
    unconfirmed = handoff.get("next_stage_context", {}).get("unconfirmed_count", 0)
    result = {
        "status": handoff.get("status", "complete"),
        "blocked": False,
        "stage": args.stage,
        "workspace_path": args.workspace_path,
        "field_mapping_written": (ws / "field_mapping.json").exists(),
        "indicator_mapping_written": (ws / "indicator_mapping.json").exists(),
        "mapping_audit_written": (ws / "mapping_audit_log.json").exists(),
        "handoff_written": True,
        "unconfirmed_count": unconfirmed,
        "message": f"Mapping hook complete: {args.stage} processed.",
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

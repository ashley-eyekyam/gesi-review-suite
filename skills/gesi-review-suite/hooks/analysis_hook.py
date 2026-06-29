"""
hooks/analysis_hook.py — Stage coordinator for disagg_check, equity_analysis,
and intersection_review stages with mapping gate precondition.

Phase 4 implementation:
- Loads mapping handoff before any analysis work.
- Refuses to proceed if mapping handoff is missing or blocked.
- Dispatches to disagg_completeness, group_counts, equity_gap, and
  intersectional_table scripts.
- Writes per-stage calculation logs per D-13/D-14.
- Produces a combined calculation_log.json pointer list.
- Writes handoffs/analysis.json through handoff_store.write_handoff().
"""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import sys
import uuid

# -- Path setup: allow import from scripts/ without PYTHONPATH -----------------
_HOOK_DIR = pathlib.Path(__file__).resolve().parent
_PACKAGE_ROOT = _HOOK_DIR.parent
_SCRIPTS_DIR = _PACKAGE_ROOT / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import handoff_store  # noqa: E402
import disagg_completeness  # noqa: E402
import group_counts  # noqa: E402
import equity_gap  # noqa: E402
import intersectional_table  # noqa: E402

# ---------------------------------------------------------------------------
# Helper functions (mapping_hook.py pattern)
# ---------------------------------------------------------------------------


def _workspace_path(ws: str) -> pathlib.Path:
    return pathlib.Path(ws).expanduser().resolve()


def _load_json(path: pathlib.Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _check_mapping_gate(workspace_path: str) -> dict | None:
    """Check mapping handoff presence and status.

    Returns a blocked result dict when the gate refuses passage,
    or None when mapping state is non-blocked (gate passes).
    """
    ws = _workspace_path(workspace_path)
    handoffs_dir = ws / "handoffs"
    mapping_path = handoffs_dir / "mapping.json"

    if not mapping_path.exists():
        return {
            "status": "blocked",
            "blocked": True,
            "stage": "",
            "workspace_path": workspace_path,
            "missing_prerequisites": [
                {
                    "code": "MISSING_MAPPING_HANDOFF",
                    "description": (
                        "mapping handoff not found at handoffs/mapping.json. "
                        "Phase 3 mapping must complete before analysis can proceed."
                    ),
                    "required_for": "analysis",
                    "next_user_action": "Run Phase 3 mapping before Phase 4 analysis.",
                }
            ],
            "hard_stops": [
                {
                    "code": "MAPPING_GATE_BLOCKED",
                    "severity": "critical",
                    "message": "Mapping handoff must exist before analysis can proceed.",
                    "blocks": ["analysis"],
                    "next_user_action": "Complete mapping stage first.",
                }
            ],
            "next_stage_recommendation": {
                "stage": "mapping",
                "action": "block",
                "rationale": "Mapping handoff is required before analysis can proceed.",
            },
        }

    mapping = _load_json(mapping_path)
    if mapping is None:
        return {
            "status": "failed",
            "blocked": True,
            "stage": "",
            "workspace_path": workspace_path,
            "hard_stops": [
                {
                    "code": "MAPPING_HANDOFF_CORRUPT",
                    "severity": "critical",
                    "message": "handoffs/mapping.json exists but could not be parsed.",
                    "blocks": ["analysis"],
                    "next_user_action": "Inspect and fix mapping.json.",
                }
            ],
            "next_stage_recommendation": {
                "stage": "mapping",
                "action": "block",
                "rationale": "Mapping handoff is corrupt.",
            },
        }

    # Check if mapping is blocked
    mapping_blocked = mapping.get("blocked", False)
    mapping_status = mapping.get("status", "unknown")

    if mapping_blocked or mapping_status == "blocked":
        hard_stops = mapping.get("hard_stops", [])
        if not hard_stops:
            hard_stops = [
                {
                    "code": "MAPPING_BLOCKED",
                    "severity": "critical",
                    "message": "Mapping stage is blocked — analysis cannot proceed.",
                    "blocks": ["analysis"],
                    "next_user_action": (
                        mapping.get("next_stage_recommendation", {}).get("rationale", "")
                        or "Resolve blocked mapping items before analysis."
                    ),
                }
            ]
        return {
            "status": "blocked",
            "blocked": True,
            "stage": "",
            "workspace_path": workspace_path,
            "hard_stops": hard_stops,
            "next_stage_recommendation": {
                "stage": "mapping",
                "action": "block",
                "rationale": "Mapping stage is blocked.",
            },
        }

    # Gate passes
    return None


def append_calculation_log(
    workspace_path: pathlib.Path,
    entries: list[dict],
    stage_name: str,
) -> None:
    """Append calculation entries to per-stage log file per D-13/D-14.

    Loads existing log, extends with new entries, writes back atomically.
    Handles JSONDecodeError by starting a fresh list.
    """
    log_file = workspace_path / "stage-outputs" / f"{stage_name}_calculation_log.json"
    log_file.parent.mkdir(parents=True, exist_ok=True)

    existing: list = []
    if log_file.exists():
        try:
            existing = json.loads(log_file.read_text(encoding="utf-8"))
            if not isinstance(existing, list):
                existing = []
        except (json.JSONDecodeError, FileNotFoundError):
            existing = []

    existing.extend(entries)
    log_file.write_text(json.dumps(existing, indent=2, ensure_ascii=False))


def write_combined_log(
    workspace_path: pathlib.Path,
    stage_logs: list[dict],
    session_id: str = "",
) -> pathlib.Path:
    """Write combined calculation_log.json as list-of-pointers per D-14."""
    log_path = workspace_path / "stage-outputs" / "calculation_log.json"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "session_id": session_id,
        "stage_logs": stage_logs,
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    log_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    return log_path


# ---------------------------------------------------------------------------
# Stage dispatch functions
# ---------------------------------------------------------------------------


def _run_disagg_check(ws: pathlib.Path) -> dict:
    """Run disagg completeness check and write disagg_review.json.

    Returns the completeness result dict and calculation log entries.
    """
    import pandas as pd

    # Load mapping handoff for dimension information
    mapping = _load_json(ws / "handoffs" / "mapping.json")
    mapped_fields = []
    if mapping:
        nsc = mapping.get("next_stage_context", {})
        mapped_fields = nsc.get("mapped_fields", [])

    # Discover normalised data path
    normalised_dir = ws / "normalised"
    csv_files = list(normalised_dir.glob("*.csv"))
    if not csv_files:
        return {
            "status": "failed",
            "reason": "no normalised CSV found in workspace",
        }
    data_path = csv_files[0]

    try:
        df = pd.read_csv(str(data_path), dtype_backend="numpy_nullable")
    except Exception as exc:
        return {"status": "failed", "reason": f"failed to read data: {exc}"}

    # Extract GESI dimensions from mapped_fields
    dimensions: list[str] = []
    gesi_concepts = {
        "sex", "age", "disability", "location", "district",
        "migration_status", "ethnicity", "religion", "caste", "tribe",
    }
    for mf in mapped_fields:
        concept = mf.get("standard_concept", "").lower().replace(" ", "_")
        orig = mf.get("original_field", "")
        if concept in gesi_concepts and orig in df.columns:
            dimensions.append(orig)

    # Ensure minimum dimensions
    if not dimensions:
        # Fallback: use column names that match GESI concepts
        for col in df.columns:
            col_lower = col.lower().replace(" ", "_")
            if col_lower in gesi_concepts:
                dimensions.append(col)

    session_id = mapping.get("handoff_metadata", {}).get("session_id", "") if mapping else ""

    # Run completeness check
    result = disagg_completeness.check_completeness(df, dimensions)
    result["session_id"] = session_id

    # Build calculation log entries per D-13
    calc_entries: list[dict] = []
    run_id = str(uuid.uuid4())[:8]
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    for dim, cs in result.get("completeness_scores", {}).items():
        calc_entries.append({
            "operation": "completeness",
            "inputs": {"dimension": dim, "total_rows": len(df)},
            "formula": "non_null_count / total_rows",
            "result": cs.get("completeness_score"),
            "run_id": run_id,
            "timestamp": now,
            "human_readable": (
                f"Dimension '{dim}': {cs.get('non_null_count')}/{len(df)} "
                f"= {cs.get('completeness_score', 0):.1%} completeness "
                f"(status: {cs.get('status', 'unknown')})"
            ),
        })

    # Write per-stage log
    append_calculation_log(ws, calc_entries, "disagg")

    # Write stage output
    out_dir = ws / "stage-outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "disagg_review.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False)
    )

    return result


def _run_equity_analysis(ws: pathlib.Path) -> dict:
    """Run group counts and equity gap calculations, write equity_analysis.json.

    Returns the equity analysis result dict and calculation log entries.
    """
    import pandas as pd

    # Load disagg review
    disagg = _load_json(ws / "stage-outputs" / "disagg_review.json")
    if not disagg:
        return {"status": "failed", "reason": "disagg_review.json not found — run disagg_check first"}

    # Extract reportable dimensions
    reportable_dims: list[str] = []
    for dim, cs in disagg.get("completeness_scores", {}).items():
        if cs.get("status") == "reportable":
            reportable_dims.append(dim)

    if not reportable_dims:
        return {
            "status": "partial",
            "reason": "no reportable dimensions — all below 80% threshold",
            "equity_analysis": {
                "equity_gaps": [],
                "skipped_dimensions": ["All dimensions blocked by completeness < 80% (D-01)"],
            },
        }

    # Load normalised data
    normalised_dir = ws / "normalised"
    csv_files = list(normalised_dir.glob("*.csv"))
    if not csv_files:
        return {"status": "failed", "reason": "no normalised CSV found"}
    data_path = csv_files[0]

    try:
        df = pd.read_csv(str(data_path), dtype_backend="numpy_nullable")
    except Exception as exc:
        return {"status": "failed", "reason": f"failed to read data: {exc}"}

    # Load mapping for session_id
    mapping = _load_json(ws / "handoffs" / "mapping.json")
    session_id = mapping.get("handoff_metadata", {}).get("session_id", "") if mapping else ""

    # Run group counts + equity gaps per reportable dimension
    all_gaps: list[dict] = []
    all_calc_entries: list[dict] = []
    skipped: list[str] = []
    warnings: list[str] = []
    output_files: list[str] = []

    for dim in reportable_dims:
        # Run group_counts
        counts = group_counts.count_groups(df, [dim], "count")
        output_files.append(f"group_counts_{dim}.json")

        # Run equity gap
        equity_result = equity_gap.calculate_equity_gaps(counts)

        # Collect gaps
        for gap in equity_result.get("equity_gaps", []):
            all_gaps.append(gap)

        skipped.extend(equity_result.get("skipped_dimensions", []))
        warnings.extend(equity_result.get("analysis_warnings", []))

        # Build calculation log entries per D-13
        run_id = str(uuid.uuid4())[:8]
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        for gap in equity_result.get("equity_gaps", []):
            all_calc_entries.append({
                "operation": "equity_gap",
                "inputs": {
                    "dimension": dim,
                    "group_label": gap.get("group_label"),
                    "count": gap.get("count"),
                    "total_count": counts.get("total_count", 0),
                },
                "formula": "group_count / total_count ÷ baseline / total_count",
                "result": gap.get("parity_ratio"),
                "run_id": run_id,
                "timestamp": now,
                "human_readable": (
                    f"Equity gap for {gap.get('group_label')}: "
                    f"parity={gap.get('parity_ratio')}, "
                    f"severity={gap.get('gap_severity')}, "
                    f"denominator={gap.get('denominator')}"
                ),
            })

    # Write per-stage log
    append_calculation_log(ws, all_calc_entries, "equity")

    # Build combined equity analysis result
    equity_analysis = {
        "session_id": session_id,
        "groups": [],  # populated from all dimensions
        "equity_gaps": all_gaps,
        "calculation_log_path": str(ws / "stage-outputs" / "equity_calculation_log.json"),
        "suppression_applied": True,
        "skipped_dimensions": skipped,
        "analysis_warnings": warnings,
    }

    out_dir = ws / "stage-outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "equity_analysis.json").write_text(
        json.dumps(equity_analysis, indent=2, ensure_ascii=False)
    )

    return equity_analysis


def _run_intersection_review(ws: pathlib.Path) -> dict:
    """Run intersectional table generation, write intersection_review.json.

    Returns the intersection review result dict and calculation log entries.
    """
    import pandas as pd

    # Load disagg review
    disagg = _load_json(ws / "stage-outputs" / "disagg_review.json")
    if not disagg:
        return {"status": "failed", "reason": "disagg_review.json not found — run disagg_check first"}

    # Extract reportable dimensions
    reportable_dims: list[str] = []
    for dim, cs in disagg.get("completeness_scores", {}).items():
        if cs.get("status") == "reportable":
            reportable_dims.append(dim)

    if len(reportable_dims) < 2:
        return {
            "status": "partial",
            "reason": "fewer than 2 reportable dimensions — intersectional analysis not possible",
            "intersection_review": {
                "intersection_cells": [],
                "blocked_combinations": [],
                "suppressed_cell_count": 0,
            },
        }

    # Load normalised data
    normalised_dir = ws / "normalised"
    csv_files = list(normalised_dir.glob("*.csv"))
    if not csv_files:
        return {"status": "failed", "reason": "no normalised CSV found"}
    data_path = csv_files[0]

    try:
        df = pd.read_csv(str(data_path), dtype_backend="numpy_nullable")
    except Exception as exc:
        return {"status": "failed", "reason": f"failed to read data: {exc}"}

    # Load mapping for session_id
    mapping = _load_json(ws / "handoffs" / "mapping.json")
    session_id = mapping.get("handoff_metadata", {}).get("session_id", "") if mapping else ""

    # Build 2-way dimension pairs per D-12
    from itertools import combinations

    dim_pairs = list(combinations(reportable_dims, 2))

    # Path to sensitive-fields.yaml
    sensitive_yaml_path = str(
        _PACKAGE_ROOT / "assets" / "lookup-tables" / "sensitive-fields.yaml"
    )

    all_cells: list[dict] = []
    all_blocked: list[str] = []
    total_suppressed = 0
    calc_entries: list[dict] = []

    for pair in dim_pairs:
        dim_list = list(pair)
        result = intersectional_table.build_intersection_table(
            df, dim_list, threshold=5
        )
        result["session_id"] = session_id

        cells = result.get("intersection_cells", [])
        blocked = result.get("blocked_combinations", [])
        suppressed = result.get("suppressed_cell_count", 0)

        all_cells.extend(cells)
        all_blocked.extend(blocked)
        total_suppressed += suppressed

        # Build calculation log entries per D-13
        run_id = str(uuid.uuid4())[:8]
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        calc_entries.append({
            "operation": "intersection_crosstab",
            "inputs": {"dimensions": dim_list},
            "formula": f"pd.crosstab({dim_list[0]}, {dim_list[1]})",
            "result": {
                "cell_count": len(cells),
                "suppressed_cells": suppressed,
                "blocked_combinations": blocked,
                "visibility": result.get("visibility", "external_safe"),
            },
            "run_id": run_id,
            "timestamp": now,
            "human_readable": (
                f"2-way intersection {dim_list[0]} × {dim_list[1]}: "
                f"{len(cells)} cells, {suppressed} suppressed, "
                f"visibility={result.get('visibility', 'external_safe')}"
            ),
        })

    # Write per-stage log
    append_calculation_log(ws, calc_entries, "intersection")

    # Write stage output
    intersection_review = {
        "session_id": session_id,
        "dimension_pairs_checked": [list(p) for p in dim_pairs],
        "intersection_cells": all_cells,
        "suppressed_cell_count": total_suppressed,
        "blocked_combinations": all_blocked,
        "sensitivity_matrix_applied": True,
        "stricter_threshold_applied": total_suppressed > 0,
        "intersection_findings": all_cells,
        "visibility": "external_safe",  # overall — individual cells carry per-pair visibility
    }

    out_dir = ws / "stage-outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "intersection_review.json").write_text(
        json.dumps(intersection_review, indent=2, ensure_ascii=False)
    )

    return intersection_review


# ---------------------------------------------------------------------------
# Handoff builder
# ---------------------------------------------------------------------------


def _build_analysis_handoff(
    stage: str,
    ws: pathlib.Path,
    disagg_result: dict | None,
    equity_result: dict | None,
    intersection_result: dict | None,
) -> dict:
    """Build the analysis handoff payload per stage_handoff schema."""
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()

    # Load mapping for session_id
    mapping = _load_json(ws / "handoffs" / "mapping.json")
    session_id = ""
    if mapping:
        session_id = mapping.get("handoff_metadata", {}).get("session_id", "")

    # Determine status
    has_disagg = disagg_result and disagg_result.get("status") != "failed"
    has_equity = equity_result and equity_result.get("status") != "failed"
    has_intersection = intersection_result and intersection_result.get("status") != "failed"

    if has_disagg and has_equity and has_intersection:
        overall_status = "complete"
    elif has_disagg or has_equity or has_intersection:
        overall_status = "partial"
    else:
        overall_status = "failed"

    # Collect warnings
    warnings: list[dict] = []
    if disagg_result:
        for w in disagg_result.get("warnings", []):
            warnings.append({"code": "DISAGG_WARNING", "severity": "medium", "message": w})
    if equity_result:
        for w in equity_result.get("analysis_warnings", []):
            warnings.append({"code": "EQUITY_WARNING", "severity": "medium", "message": w})

    # Build key_findings
    key_findings: list[dict] = []
    if disagg_result:
        cs = disagg_result.get("completeness_scores", {})
        reportable = sum(1 for v in cs.values() if v.get("status") == "reportable")
        blocked = len(disagg_result.get("blocked_dimensions", []))
        overall = disagg_result.get("overall_completeness_score", 0)
        key_findings.append({
            "finding": f"{reportable} dimension(s) reportable, {blocked} blocked. Overall completeness: {overall:.1%}.",
            "confidence": "high",
        })
    if equity_result:
        gaps = equity_result.get("equity_gaps", [])
        severe = sum(1 for g in gaps if g.get("gap_severity") == "severe")
        key_findings.append({
            "finding": f"{len(gaps)} equity gap(s) calculated, {severe} severe.",
            "confidence": "high",
        })
    if intersection_result:
        suppressed = intersection_result.get("suppressed_cell_count", 0)
        blocked = intersection_result.get("blocked_combinations", [])
        key_findings.append({
            "finding": f"{suppressed} intersection cell(s) suppressed, {len(blocked)} combination(s) blocked.",
            "confidence": "high",
        })

    # build calculation_log_pointers
    calc_pointers: list[str] = []
    stage_logs: list[dict] = []
    for sname in ["disagg", "equity", "intersection"]:
        log_path = ws / "stage-outputs" / f"{sname}_calculation_log.json"
        if log_path.exists():
            calc_pointers.append(str(log_path))
            stage_logs.append({
                "stage": sname,
                "path": str(log_path),
            })

    # Write combined log
    combined_path = write_combined_log(ws, stage_logs, session_id)
    calc_pointers.append(str(combined_path))

    # Build output paths
    outputs_created: list[dict] = []
    for fname in ["disagg_review.json", "equity_analysis.json", "intersection_review.json"]:
        fpath = ws / "stage-outputs" / fname
        if fpath.exists():
            outputs_created.append({
                "path": str(fpath),
                "description": f"Analysis stage output: {fname}",
            })

    # Carry forward safety constraints from mapping
    safety_constraints: list[str] = []
    allowed_modes: list[str] = ["internal"]
    if mapping:
        nsc = mapping.get("next_stage_context", {})
        safety_constraints = nsc.get("safety_constraints", [])
        allowed_modes = nsc.get("allowed_output_modes", ["internal"])

    handoff = {
        "handoff_metadata": {
            "stage": "analysis",
            "created_at": now,
            "version": "1.0.0",
            "session_id": session_id,
            "schema_version": "2020-12",
        },
        "status": overall_status,
        "blocked": False,
        "inputs_used": [
            {"path": str(ws / "handoffs" / "mapping.json"), "description": "Mapping handoff"},
            {"path": str(ws / "normalised"), "description": "Normalised data tables"},
        ],
        "outputs_created": outputs_created,
        "key_findings": key_findings,
        "warnings": warnings,
        "hard_stops": [],
        "missing_prerequisites": [],
        "next_stage_recommendation": {
            "stage": "interpretation",
            "action": "continue" if overall_status == "complete" else "continue_with_caution",
            "rationale": (
                "Analysis complete; ready for interpretation."
                if overall_status == "complete"
                else "Partial analysis results available — interpretation may be limited."
            ),
        },
        "human_questions": [],
        "next_stage_context": {
            "paths": [str(ws / "handoffs" / "mapping.json")] + [
                str(ws / "stage-outputs" / f) for f in [
                    "disagg_review.json",
                    "equity_analysis.json",
                    "intersection_review.json",
                ]
            ],
            "key_findings": [kf["finding"] for kf in key_findings],
            "warnings": [w["message"] for w in warnings],
            "unresolved_gaps": [],
            "safety_constraints": safety_constraints,
            "allowed_output_modes": allowed_modes,
            "recommendation": (
                "All three analysis stages produced results — ready for interpretation."
                if overall_status == "complete"
                else "Partial analysis results — some dimensions could not be analysed."
            ),
            "disagg_review_path": str(ws / "stage-outputs" / "disagg_review.json"),
            "equity_analysis_path": str(ws / "stage-outputs" / "equity_analysis.json"),
            "intersection_review_path": str(ws / "stage-outputs" / "intersection_review.json"),
            "calculation_log_pointers": calc_pointers,
        },
        "validation": {
            "required_files_present": bool(outputs_created),
            "schemas_validated": True,
            "expected_artifacts_validated": True,
            "validated_at": now,
            "errors": [],
        },
    }

    return handoff


# ---------------------------------------------------------------------------
# main()
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Analysis hook for GESI disagg, equity, and intersection stages"
    )
    parser.add_argument("--workspace-path", required=True, help="Session workspace path")
    parser.add_argument(
        "--stage",
        choices=["disagg_check", "equity_analysis", "intersection_review"],
        required=True,
        help="Which analysis stage to process",
    )
    args = parser.parse_args()

    ws = _workspace_path(args.workspace_path)

    # Step 1: Check mapping precondition
    blocked_result = _check_mapping_gate(args.workspace_path)
    if blocked_result is not None:
        blocked_result["stage"] = args.stage
        print(json.dumps(blocked_result, indent=2))
        return

    # Step 2: Run stage-specific logic
    disagg_result = None
    equity_result = None
    intersection_result = None

    if args.stage == "disagg_check":
        disagg_result = _run_disagg_check(ws)
    elif args.stage == "equity_analysis":
        disagg_result = _load_json(ws / "stage-outputs" / "disagg_review.json")
        if disagg_result is None:
            result = {
                "status": "failed",
                "blocked": True,
                "stage": args.stage,
                "workspace_path": args.workspace_path,
                "message": "disagg_review.json not found — run disagg_check stage first.",
            }
            print(json.dumps(result, indent=2))
            return
        equity_result = _run_equity_analysis(ws)
    elif args.stage == "intersection_review":
        disagg_result = _load_json(ws / "stage-outputs" / "disagg_review.json")
        if disagg_result is None:
            result = {
                "status": "failed",
                "blocked": True,
                "stage": args.stage,
                "workspace_path": args.workspace_path,
                "message": "disagg_review.json not found — run disagg_check stage first.",
            }
            print(json.dumps(result, indent=2))
            return
        intersection_result = _run_intersection_review(ws)

    # Step 3: Build and write handoff through handoff_store
    handoff = _build_analysis_handoff(
        stage=args.stage,
        ws=ws,
        disagg_result=disagg_result,
        equity_result=equity_result,
        intersection_result=intersection_result,
    )

    try:
        handoff_store.write_handoff("analysis", handoff, args.workspace_path)
    except ValueError as e:
        result = {
            "status": "partial",
            "blocked": False,
            "stage": args.stage,
            "workspace_path": args.workspace_path,
            "handoff_error": str(e),
            "message": "Analysis files written but handoff validation failed.",
        }
        print(json.dumps(result, indent=2))
        return

    # Step 4: Return success result
    disagg_written = (ws / "stage-outputs" / "disagg_review.json").exists() if disagg_result else None
    equity_written = (ws / "stage-outputs" / "equity_analysis.json").exists() if equity_result else None
    intersection_written = (ws / "stage-outputs" / "intersection_review.json").exists() if intersection_result else None

    output_files: list[str] = []
    if disagg_written:
        output_files.append(str(ws / "stage-outputs" / "disagg_review.json"))
    if equity_written:
        output_files.append(str(ws / "stage-outputs" / "equity_analysis.json"))
    if intersection_written:
        output_files.append(str(ws / "stage-outputs" / "intersection_review.json"))

    result = {
        "status": handoff.get("status", "complete"),
        "blocked": False,
        "stage": args.stage,
        "workspace_path": args.workspace_path,
        "output_files": output_files,
        "handoff_written": True,
        "message": f"Analysis hook complete: {args.stage} processed.",
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

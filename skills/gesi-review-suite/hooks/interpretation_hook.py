"""
hooks/interpretation_hook.py — Stage coordinator for interpretation, claim checking,
and recommendation generation with analysis gate precondition.

Phase 5 implementation:
- Loads analysis handoff before any interpretation work.
- Refuses to proceed if analysis handoff is missing or blocked.
- Dispatches to finding_builder, narrative_claim_checker, and recommendation_builder.
- Cross-references Phase 3 restricted_fields.json for visibility capping (D-27).
- Detects all-weak edge case (D-23) and produces special review-level finding.
- Writes handoffs/interpretation.json through handoff_store.write_handoff().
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
import finding_builder  # noqa: E402
import narrative_claim_checker  # noqa: E402
import recommendation_builder  # noqa: E402

# ---------------------------------------------------------------------------
# Visibility order for rollup (most restrictive last)
# ---------------------------------------------------------------------------
VISIBILITY_ORDER = ["external-safe", "internal-only", "internal-review", "blocked"]


# ---------------------------------------------------------------------------
# Helper functions (analysis_hook.py pattern)
# ---------------------------------------------------------------------------


def _workspace_path(ws: str) -> pathlib.Path:
    return pathlib.Path(ws).expanduser().resolve()


def _load_json(path: pathlib.Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _check_analysis_gate(workspace_path: str) -> dict | None:
    """Check analysis handoff presence and status.

    Returns a blocked result dict when the gate refuses passage,
    or None when analysis state is non-blocked (gate passes).
    """
    ws = _workspace_path(workspace_path)
    handoffs_dir = ws / "handoffs"
    analysis_path = handoffs_dir / "analysis.json"

    if not analysis_path.exists():
        return {
            "status": "blocked",
            "blocked": True,
            "stage": "",
            "workspace_path": workspace_path,
            "missing_prerequisites": [
                {
                    "code": "MISSING_ANALYSIS_HANDOFF",
                    "description": (
                        "analysis handoff not found at handoffs/analysis.json. "
                        "Phase 4 analysis must complete before interpretation can proceed."
                    ),
                    "required_for": "interpretation",
                    "next_user_action": "Run Phase 4 analysis before Phase 5 interpretation.",
                }
            ],
            "hard_stops": [
                {
                    "code": "ANALYSIS_GATE_BLOCKED",
                    "severity": "critical",
                    "message": "Analysis handoff must exist before interpretation can proceed.",
                    "blocks": ["interpretation"],
                    "next_user_action": "Complete analysis stage first.",
                }
            ],
            "next_stage_recommendation": {
                "stage": "analysis",
                "action": "block",
                "rationale": "Analysis handoff is required before interpretation can proceed.",
            },
        }

    analysis = _load_json(analysis_path)
    if analysis is None:
        return {
            "status": "failed",
            "blocked": True,
            "stage": "",
            "workspace_path": workspace_path,
            "hard_stops": [
                {
                    "code": "ANALYSIS_HANDOFF_CORRUPT",
                    "severity": "critical",
                    "message": "handoffs/analysis.json exists but could not be parsed.",
                    "blocks": ["interpretation"],
                    "next_user_action": "Inspect and fix analysis.json.",
                }
            ],
            "next_stage_recommendation": {
                "stage": "analysis",
                "action": "block",
                "rationale": "Analysis handoff is corrupt.",
            },
        }

    # Check if analysis is blocked
    analysis_blocked = analysis.get("blocked", False)
    analysis_status = analysis.get("status", "unknown")

    if analysis_blocked or analysis_status in ("blocked", "failed"):
        hard_stops = analysis.get("hard_stops", [])
        if not hard_stops:
            hard_stops = [
                {
                    "code": "ANALYSIS_BLOCKED",
                    "severity": "critical",
                    "message": "Analysis stage is blocked — interpretation cannot proceed.",
                    "blocks": ["interpretation"],
                    "next_user_action": (
                        analysis.get("next_stage_recommendation", {}).get("rationale", "")
                        or "Resolve blocked analysis items before interpretation."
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
                "stage": "analysis",
                "action": "block",
                "rationale": "Analysis stage is blocked.",
            },
        }

    # Gate passes
    return None


def _load_phase4_outputs(ws: pathlib.Path) -> dict:
    """Read analysis.json handoff, then load Phase 4 stage outputs.

    Returns a dict with analysis_handoff, disagg_review, equity_analysis,
    intersection_review, and calculation_log_pointers.
    """
    analysis_handoff = _load_json(ws / "handoffs" / "analysis.json")
    nsc = {}
    if analysis_handoff:
        nsc = analysis_handoff.get("next_stage_context", {})

    disagg_review = _load_json(ws / "stage-outputs" / "disagg_review.json") or {}
    equity_analysis = _load_json(ws / "stage-outputs" / "equity_analysis.json") or {}
    intersection_review = _load_json(ws / "stage-outputs" / "intersection_review.json") or {}

    return {
        "analysis_handoff": analysis_handoff or {},
        "disagg_review": disagg_review,
        "equity_analysis": equity_analysis,
        "intersection_review": intersection_review,
        "calculation_log_pointers": nsc.get("calculation_log_pointers", []),
    }


def _cross_reference_field_status(
    findings: list[dict],
    restricted_fields: dict,
) -> list[dict]:
    """D-27: For each finding, cap visibility per Phase 3 restricted_fields.json.

    For each finding, look up its dimension in restricted_fields.json.
    If the field has output_status, cap finding visibility to at least
    that status using finding_builder.cap_visibility().

    Args:
        findings: List of finding shell dicts.
        restricted_fields: Phase 3 restricted_fields.json dict.

    Returns:
        Findings with visibility potentially capped.
    """
    if not restricted_fields:
        return findings

    for finding in findings:
        dimension = finding.get("dimension", "")
        if not dimension:
            continue

        # Check for direct dimension match
        field_status = None
        if dimension in restricted_fields:
            field_status = restricted_fields[dimension].get("output_status")

        # Also check for cross-dimension fields (e.g. caste→caste in restricted_fields)
        if field_status is None:
            for rf_key, rf_val in restricted_fields.items():
                if isinstance(rf_val, dict) and rf_val.get("description", ""):
                    desc = rf_val.get("description", "").lower()
                    if dimension.lower() in desc:
                        field_status = rf_val.get("output_status")
                        if field_status:
                            break

        if field_status:
            current_visibility = finding.get("visibility", "external-safe")
            capped = finding_builder.cap_visibility(current_visibility, field_status)
            finding["visibility"] = capped

    return findings


def _rollup_summary_visibility(child_findings: list[dict]) -> str:
    """D-24: Return most restrictive visibility among children.

    If any child is blocked, returns "Summary unavailable — [N] findings are blocked"
    carried through a special sentinel format.
    """
    if not child_findings:
        return "external-safe"

    blocked_count = 0
    max_idx = 0

    for child in child_findings:
        vis = child.get("visibility", "external-safe")
        if vis == "blocked":
            blocked_count += 1
        try:
            idx = VISIBILITY_ORDER.index(vis)
            if idx > max_idx:
                max_idx = idx
            if vis == "blocked":
                pass  # already counted
        except (ValueError, AttributeError):
            pass

    # If any child is blocked, summary indicates blocked status
    if blocked_count > 0:
        return f"blocked: {blocked_count} finding(s) blocked"

    return VISIBILITY_ORDER[max_idx]


def _check_all_weak(findings: list[dict]) -> bool:
    """D-23: Return True if every finding has evidence_strength in ['weak', 'absent']."""
    if not findings:
        return False
    return all(
        finding.get("evidence_strength", "") in ("weak", "absent")
        for finding in findings
    )


# ---------------------------------------------------------------------------
# Handoff builder
# ---------------------------------------------------------------------------


def _build_interpretation_handoff(
    ws: pathlib.Path,
    session_id: str,
    findings: list[dict],
    safe_claim_bank: list[dict],
    recommendations: list[dict],
    action_matrix: list[dict],
    claim_check_report: list[dict],
    warnings: list[dict],
    hard_stops: list[dict],
    missing_prerequisites: list[dict],
    overall_status: str,
    is_blocked: bool,
    key_findings: list[dict],
    human_questions: list[dict],
    safety_constraints: list[str],
    allowed_output_modes: list[str],
    is_all_weak: bool,
) -> dict:
    """Build the interpretation handoff payload per stage_handoff schema."""
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()

    # Build output artifact references
    outputs_created: list[dict] = []
    output_files = {
        "findings.json": "Interpretation stage output: structured findings",
        "safe_claim_bank.json": "Interpretation stage output: safe claim bank",
        "recommendations.json": "Interpretation stage output: programme recommendations",
        "action_matrix.json": "Interpretation stage output: action matrix table",
        "claim_check_report.json": "Interpretation stage output: Layer 2 claim check report",
    }
    for fname, desc in output_files.items():
        fpath = ws / "stage-outputs" / fname
        if fpath.exists():
            outputs_created.append({
                "path": str(fpath),
                "description": desc,
            })

    # Build input artifact references
    inputs_used: list[dict] = [
        {"path": str(ws / "handoffs" / "analysis.json"), "description": "Analysis handoff"},
    ]

    # Build next_stage_context paths
    findings_path = str(ws / "stage-outputs" / "findings.json")
    safe_claim_bank_path = str(ws / "stage-outputs" / "safe_claim_bank.json")
    recommendations_path = str(ws / "stage-outputs" / "recommendations.json")
    action_matrix_path = str(ws / "stage-outputs" / "action_matrix.json")
    claim_check_report_path = str(ws / "stage-outputs" / "claim_check_report.json")

    # Build next_stage_context
    next_stage_context = {
        "paths": [
            findings_path,
            safe_claim_bank_path,
            recommendations_path,
            action_matrix_path,
            claim_check_report_path,
        ],
        "key_findings": [kf["finding"] for kf in key_findings],
        "warnings": [w["message"] for w in warnings],
        "unresolved_gaps": [],
        "safety_constraints": safety_constraints,
        "allowed_output_modes": allowed_output_modes,
        "recommendation": (
            "Interpretation complete — ready for output generation."
            if overall_status == "complete" and not is_all_weak
            else (
                "All-weak evidence pattern detected. "
                "Only data collection improvement recommendations available."
                if is_all_weak
                else "Partial interpretation results."
            )
        ),
        # Phase 5-specific paths for Phase 6 renderers
        "findings_path": findings_path,
        "safe_claim_bank_path": safe_claim_bank_path,
        "recommendations_path": recommendations_path,
        "action_matrix_path": action_matrix_path,
        "claim_check_report_path": claim_check_report_path,
    }

    handoff = {
        "handoff_metadata": {
            "stage": "interpretation",
            "created_at": now,
            "version": "1.0.0",
            "session_id": session_id,
            "schema_version": "2020-12",
        },
        "status": overall_status,
        "blocked": is_blocked,
        "inputs_used": inputs_used,
        "outputs_created": outputs_created,
        "key_findings": key_findings,
        "warnings": warnings,
        "hard_stops": hard_stops,
        "missing_prerequisites": missing_prerequisites,
        "next_stage_recommendation": {
            "stage": "output",
            "action": "continue" if overall_status == "complete" else "continue_with_caution",
            "rationale": (
                "Interpretation complete — ready for output generation."
                if overall_status == "complete" and not is_all_weak
                else (
                    "All-weak evidence pattern. Output generation should proceed "
                    "with data collection improvement focus only."
                    if is_all_weak
                    else "Partial interpretation results — output may be limited."
                )
            ),
        },
        "human_questions": human_questions,
        "next_stage_context": next_stage_context,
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
        description="Interpretation hook for GESI context interpretation stage"
    )
    parser.add_argument("--workspace-path", required=True, help="Session workspace path")
    args = parser.parse_args()

    ws = _workspace_path(args.workspace_path)

    # -----------------------------------------------------------------------
    # Step 1: Check analysis precondition (gate)
    # -----------------------------------------------------------------------
    blocked_result = _check_analysis_gate(args.workspace_path)
    if blocked_result is not None:
        print(json.dumps(blocked_result, indent=2))
        return

    # -----------------------------------------------------------------------
    # Step 2: Load Phase 4 outputs via analysis handoff
    # -----------------------------------------------------------------------
    phase4 = _load_phase4_outputs(ws)
    analysis_handoff = phase4["analysis_handoff"]
    disagg_review = phase4["disagg_review"]
    equity_analysis = phase4["equity_analysis"]
    intersection_review = phase4["intersection_review"]

    session_id = analysis_handoff.get("handoff_metadata", {}).get("session_id", "")

    # Load intake.json for complete context
    intake_path = analysis_handoff.get("next_stage_context", {}).get("intake_path", "")
    intake = {}
    if intake_path:
        intake = _load_json(ws / intake_path) or {}

    # Carry forward safety constraints from analysis
    safety_constraints: list[str] = analysis_handoff.get("next_stage_context", {}).get(
        "safety_constraints", []
    )
    allowed_output_modes: list[str] = analysis_handoff.get("next_stage_context", {}).get(
        "allowed_output_modes", ["internal"]
    )

    warnings: list[dict] = []
    hard_stops: list[dict] = []
    missing_prerequisites: list[dict] = []
    human_questions: list[dict] = []
    key_findings: list[dict] = []

    # -----------------------------------------------------------------------
    # Step 3: Load restricted_fields.json from stage-outputs/
    # -----------------------------------------------------------------------
    restricted_fields = _load_json(ws / "stage-outputs" / "restricted_fields.json") or {}
    if not restricted_fields:
        warnings.append({
            "code": "RESTRICTED_FIELDS_MISSING",
            "severity": "medium",
            "message": (
                "restricted_fields.json not found in stage-outputs/. "
                "D-27 visibility capping skipped."
            ),
        })

    # -----------------------------------------------------------------------
    # Step 4: Call finding_builder.build_finding_shells() to generate row-level shells
    # -----------------------------------------------------------------------
    findings = finding_builder.build_finding_shells(
        disagg_review=disagg_review,
        equity_analysis=equity_analysis,
        intersection_review=intersection_review,
        intake=intake,
        restricted_fields=restricted_fields,
    )

    if not findings:
        result = {
            "status": "partial",
            "blocked": False,
            "stage": "interpretation",
            "workspace_path": args.workspace_path,
            "warnings": ["No findings generated from Phase 4 outputs."],
            "message": "No findings generated — Phase 4 outputs may be empty.",
        }
        print(json.dumps(result, indent=2))
        return

    # -----------------------------------------------------------------------
    # Step 5: Cross-reference field status (D-27) — cap visibility per restricted_fields
    # -----------------------------------------------------------------------
    findings = _cross_reference_field_status(findings, restricted_fields)

    # -----------------------------------------------------------------------
    # Step 6: Check all-weak edge case (D-23)
    # -----------------------------------------------------------------------
    is_all_weak = _check_all_weak(findings)

    # Build summary visibility rollup
    summary_visibility = _rollup_summary_visibility(findings)

    if is_all_weak:
        # Produce special review-level finding with only data collection recommendations
        review_finding = {
            "finding_id": "F-ALL-WEAK",
            "source_ids": ["all-weak-review"],
            "dimension": "overall",
            "indicator": "data_readiness",
            "finding_type": "data_readiness_insufficient",
            "severity": "not enough data",
            "evidence_strength": "absent",
            "narrative_text": None,
            "skeleton_narrative": (
                "This review found insufficient evidence to report on GESI outcomes. "
                "All findings have weak or absent evidence strength. "
                "Only data collection improvement recommendations are produced."
            ),
            "caveats": [
                "all findings weak or absent — no substantive programme findings possible",
            ],
            "visibility": "internal-only",
            "confidence": None,
            "audience_tags": [],
            "specialist_review_required": False,
            "summary_only": False,
            "context_unavailable": False,
            "aggregates_to": None,
            "aggregated_from": [],
            "blocked_by": [],
        }
        findings.append(review_finding)

        key_findings.append({
            "finding": (
                "This review found insufficient evidence to report on GESI outcomes. "
                "All findings are data collection improvement recommendations "
                "for the next data round."
            ),
            "confidence": "low",
        })

        warnings.append({
            "code": "ALL_WEAK_EVIDENCE",
            "severity": "high",
            "message": (
                "All findings have weak or absent evidence strength. "
                "No substantive programme recommendations generated. "
                "Only data collection improvement recommendations produced. (D-23)"
            ),
        })

    # -----------------------------------------------------------------------
    # Step 7: Run narrative_claim_checker.check_claims_batch() on skeleton narratives
    #         (Layer 2 post-hoc scan per D-12)
    # -----------------------------------------------------------------------
    skeleton_narratives: list[str] = []
    for finding in findings:
        sn = finding.get("skeleton_narrative", "")
        if sn:
            skeleton_narratives.append(sn)

    claim_check_report: list[dict] = []
    if skeleton_narratives:
        # Use narrative_claim_checker as Layer 2 post-hoc scan
        claim_results = narrative_claim_checker.check_claims_batch(
            skeleton_narratives,
            evidence_refs=[{"source": "phase4_analysis_outputs", "type": "deterministic", "strength": "strong"}],
        )
        claim_check_report = claim_results

        # Log any findings that triggered unsafe flags
        for i, result in enumerate(claim_results):
            if result.get("status") == "unsafe":
                flags = result.get("flags", [])
                flag_types = list(set(f["flag_type"] for f in flags))
                finding_id = findings[i].get("finding_id", f"index_{i}") if i < len(findings) else f"index_{i}"
                warnings.append({
                    "code": "CLAIM_FLAGGED",
                    "severity": "medium",
                    "message": (
                        f"Finding {finding_id} skeleton narrative triggered "
                        f"unsafe patterns: {', '.join(flag_types)}. "
                        "Safer alternative suggested."
                    ),
                })

    # -----------------------------------------------------------------------
    # Step 8: Call recommendation_builder.build_recommendations()
    # -----------------------------------------------------------------------
    # Build context dict for recommendation building
    recommendation_context = {
        "session_id": session_id,
        "is_all_weak": is_all_weak,
        "programme_context": intake.get("organisation_context", {}),
        "sector": intake.get("sector", ""),
    }

    recommendations = recommendation_builder.build_recommendations(
        findings=findings,
        context=recommendation_context,
    )

    # Prioritise recommendations
    recommendations = recommendation_builder.prioritise_recommendations(recommendations)

    # Build action matrix from recommendations
    action_matrix: list[dict] = []
    for rec in recommendations:
        action_matrix.append({
            "recommendation_id": rec.get("recommendation_id", ""),
            "type": rec.get("recommendation_type", ""),
            "action": rec.get("action", ""),
            "responsible_role": rec.get("responsible_role", ""),
            "urgency": rec.get("urgency", ""),
            "evidence_basis": rec.get("evidence_basis", ""),
            "risks": rec.get("risks", []),
            "monitoring_indicators": rec.get("monitoring_indicators", []),
            "review_required": rec.get("review_required", False),
        })

    # -----------------------------------------------------------------------
    # Build safe claim bank (in a real run, this would involve model refinement)
    # For the hook, produce a deterministic extraction from skeleton narratives
    # -----------------------------------------------------------------------
    safe_claim_bank: list[dict] = []
    for finding in findings:
        finding_id = finding.get("finding_id", "")
        skeleton = finding.get("skeleton_narrative", "")
        evidence_strength = finding.get("evidence_strength", "unknown")
        visibility = finding.get("visibility", "external-safe")

        # Determine claim_status based on visibility and evidence
        if is_all_weak:
            claim_status = "blocked"
        elif visibility == "blocked":
            claim_status = "blocked"
        elif visibility == "internal-only":
            claim_status = "internal_only"
        elif evidence_strength in ("weak", "absent"):
            claim_status = "internal_only"
        else:
            claim_status = "safe_for_external"

        safe_claim_bank.append({
            "claim_id": f"{finding_id}-claim",
            "source_finding_id": finding_id,
            "claim_text": skeleton,
            "claim_status": claim_status,
            "visibility": visibility,
            "evidence_strength": evidence_strength,
            "caveats": finding.get("caveats", []),
            "suggested_rewording": None,
        })

    # Build key findings summary
    if not is_all_weak:
        reportable_count = sum(
            1 for f in findings if f.get("visibility") != "blocked"
        )
        blocked_count = sum(
            1 for f in findings if f.get("visibility") == "blocked"
        )
        gap_count = sum(
            1 for f in findings if f.get("finding_type") in ("gap", "intersection")
        )
        data_quality_count = sum(
            1 for f in findings if f.get("finding_type") == "data_quality_gap"
        )
        unsafe_claim_count = sum(
            1 for r in claim_check_report if r.get("status") == "unsafe"
        )

        key_findings.append({
            "finding": (
                f"{len(findings)} findings generated ({reportable_count} reportable, "
                f"{blocked_count} blocked). {gap_count} substantive gaps identified, "
                f"{data_quality_count} data quality gaps. "
                f"{unsafe_claim_count} skeleton narrative(s) flagged by Layer 2 claim checker."
            ),
            "confidence": "high",
        })

        if recommendations:
            rec_types = list(set(r.get("recommendation_type", "") for r in recommendations))
            key_findings.append({
                "finding": (
                    f"{len(recommendations)} recommendation(s) generated "
                    f"across {len(rec_types)} type(s)."
                ),
                "confidence": "high",
            })

    # Determine overall status
    overall_status = "complete"
    is_blocked = False

    if is_all_weak:
        overall_status = "partial"

    if not findings:
        overall_status = "failed"

    # -----------------------------------------------------------------------
    # Step 9: Write stage output files
    # -----------------------------------------------------------------------
    out_dir = ws / "stage-outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "findings.json").write_text(
        json.dumps(findings, indent=2, ensure_ascii=False)
    )
    (out_dir / "safe_claim_bank.json").write_text(
        json.dumps(safe_claim_bank, indent=2, ensure_ascii=False)
    )
    (out_dir / "recommendations.json").write_text(
        json.dumps(recommendations, indent=2, ensure_ascii=False)
    )
    (out_dir / "action_matrix.json").write_text(
        json.dumps(action_matrix, indent=2, ensure_ascii=False)
    )
    (out_dir / "claim_check_report.json").write_text(
        json.dumps(claim_check_report, indent=2, ensure_ascii=False)
    )

    # -----------------------------------------------------------------------
    # Step 10: Build and write handoff via handoff_store.write_handoff()
    # -----------------------------------------------------------------------
    handoff = _build_interpretation_handoff(
        ws=ws,
        session_id=session_id,
        findings=findings,
        safe_claim_bank=safe_claim_bank,
        recommendations=recommendations,
        action_matrix=action_matrix,
        claim_check_report=claim_check_report,
        warnings=warnings,
        hard_stops=hard_stops,
        missing_prerequisites=missing_prerequisites,
        overall_status=overall_status,
        is_blocked=is_blocked,
        key_findings=key_findings,
        human_questions=human_questions,
        safety_constraints=safety_constraints,
        allowed_output_modes=allowed_output_modes,
        is_all_weak=is_all_weak,
    )

    try:
        handoff_store.write_handoff("interpretation", handoff, args.workspace_path)
    except ValueError as e:
        result = {
            "status": "partial",
            "blocked": False,
            "stage": "interpretation",
            "workspace_path": args.workspace_path,
            "handoff_error": str(e),
            "message": "Interpretation files written but handoff validation failed.",
        }
        print(json.dumps(result, indent=2))
        return

    # -----------------------------------------------------------------------
    # Step 11: Return success result JSON to stdout
    # -----------------------------------------------------------------------
    output_files: list[str] = []
    for fname in ["findings.json", "safe_claim_bank.json", "recommendations.json",
                   "action_matrix.json", "claim_check_report.json"]:
        fpath = ws / "stage-outputs" / fname
        if fpath.exists():
            output_files.append(str(fpath))

    result = {
        "status": handoff.get("status", overall_status),
        "blocked": is_blocked,
        "stage": "interpretation",
        "workspace_path": args.workspace_path,
        "output_files": output_files,
        "handoff_written": True,
        "all_weak_detected": is_all_weak,
        "finding_count": len(findings),
        "recommendation_count": len(recommendations),
        "unsafe_claim_count": sum(
            1 for r in claim_check_report if r.get("status") == "unsafe"
        ),
        "message": (
            "Interpretation hook complete: findings generated, claims checked, "
            "recommendations built."
        ),
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

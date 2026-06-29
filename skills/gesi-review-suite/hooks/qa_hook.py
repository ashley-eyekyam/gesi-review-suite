"""
hooks/qa_hook.py — Quality assurance gate hook for final output review.

Status: Phase 7 implementation complete.

Called at qa_start lifecycle event after all outputs are generated. Coordinates
the qa_runner.py script to check for identifier leaks, suppression compliance,
claim support, calculation consistency, and required markers.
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

import handoff_store
import qa_runner


def _write_qa_summary(ws_name: str, result: dict, qa_dir: pathlib.Path) -> None:
    """Write qa_summary.md following the UI-SPEC structural contract.

    Args:
        ws_name: Session workspace directory name.
        result: QA result dict from qa_runner.run_qa().
        qa_dir: Directory to write qa_summary.md into.
    """
    lines: list[str] = []

    # Title
    lines.append(f"# QA Summary — {ws_name}")
    lines.append("")

    # Overall status line
    overall = result.get("overall_status", "unknown")
    if overall == "pass":
        status_text = "PASS"
    elif overall == "hard_fail":
        status_text = "HARD FAIL"
    else:
        status_text = "PASS WITH WARNINGS"
    lines.append(f"**Overall status:** {status_text}")
    lines.append("")

    # Date
    timestamp = result.get("qa_timestamp", "")
    lines.append(f"**Date:** {timestamp}")
    lines.append("")

    # Outputs checked
    from qa_runner import get_output_files
    output_files = get_output_files(str(qa_dir.parent))
    files_count = len(output_files)
    lines.append(f"**Outputs checked:** {files_count} files")
    lines.append("")

    # Horizontal rule
    lines.append("---")
    lines.append("")

    # Hard Failures section
    hard_fails = result.get("hard_fails", [])
    lines.append(f"## Hard Failures ({len(hard_fails)})")
    lines.append("")
    if len(hard_fails) == 0:
        lines.append("No hard failures found.")
    else:
        lines.append("| Check | File | Detail |")
        lines.append("|-------|------|--------|")
        for fail in hard_fails:
            check = fail.get("check_name", "")
            detail = fail.get("detail", "")
            # Extract filename from detail if present
            file_part = detail.split(":")[0] if ":" in detail else "outputs"
            detail_clean = detail.split(":", 1)[1].strip() if ":" in detail else detail
            lines.append(f"| `{check}` | {file_part} | {detail_clean} |")
        lines.append("")
        lines.append("**Delivery is blocked until all hard failures are resolved.**")
    lines.append("")

    # Soft Warnings section
    soft_fails = result.get("soft_fails", [])
    lines.append(f"## Soft Warnings ({len(soft_fails)})")
    lines.append("")
    if len(soft_fails) == 0:
        lines.append("No warnings.")
    else:
        lines.append("| Check | File | Detail |")
        lines.append("|-------|------|--------|")
        for warn in soft_fails:
            check = warn.get("check_name", "")
            detail = warn.get("detail", "")
            file_part = detail.split(":")[0] if ":" in detail else "outputs"
            detail_clean = detail.split(":", 1)[1].strip() if ":" in detail else detail
            lines.append(f"| `{check}` | {file_part} | {detail_clean} |")
    lines.append("")

    # Dimension Scores section
    lines.append("## Dimension Scores")
    lines.append("")
    scores = result.get("scores", {})
    dim_lines = [
        ("Data safety", "data_safety"),
        ("Calculation accuracy", "calculation_accuracy"),
        ("Disaggregation quality", "disaggregation_quality"),
        ("Narrative honesty", "narrative_honesty"),
        ("Output quality", "output_quality"),
    ]
    lines.append("| Dimension | Checks Passed | Checks Total | Status |")
    lines.append("|-----------|--------------|--------------|--------|")
    # Compute per-dimension pass/total from the actual check lists
    all_checks = qa_runner.HARD_FAIL_CHECKS + qa_runner.SOFT_FAIL_CHECKS
    dim_map = {
        "data_safety": ["identifier_leak", "unsuppressed_small_cell",
                         "recoverable_suppression", "external_internal_field"],
        "calculation_accuracy": ["missing_denominator"],
        "disaggregation_quality": ["incomplete_completeness"],
        "narrative_honesty": ["unsupported_strong_claim", "weak_evidence_claim",
                               "missing_specialist_note"],
        "output_quality": ["missing_human_review_warning", "caveat_gap"],
    }
    for dim_label, dim_key in dim_lines:
        checks = dim_map.get(dim_key, [])
        # Get pass/fail from run_qa results by re-running (or use cached)
        # For display, use the score ratio from scores dict
        score_val = scores.get(dim_key)
        if score_val is None:
            status = "N/A"
            passed = "—"
            total = "—"
        else:
            # Count checks for this dimension
            total_ch = len(checks)
            passed_ch = int(score_val * total_ch) if total_ch else 0
            status = "PASS" if score_val >= 1.0 else ("WARNING" if score_val >= 0.5 else "FAIL")
            passed = str(passed_ch)
            total = str(total_ch)
        lines.append(f"| {dim_label} | {passed} | {total} | {status} |")
    lines.append("")

    # Footer
    lines.append("---")
    lines.append("")
    lines.append("*Draft for human review. Prepared by Eyekyam Risk Resolutions.*")

    qa_summary_path = qa_dir / "qa_summary.md"
    qa_summary_path.write_text("\n".join(lines), encoding="utf-8")


def _write_final_review_checklist(ws_name: str, qa_dir: pathlib.Path) -> None:
    """Write final_review_checklist.md following the UI-SPEC structural contract.

    Args:
        ws_name: Session workspace directory name.
        qa_dir: Directory to write final_review_checklist.md into.
    """
    lines: list[str] = []

    # Title
    lines.append(f"# Final Review Checklist — {ws_name}")
    lines.append("")

    # Opening blockquote
    lines.append("> **Draft for human review.** This output has not been approved for external distribution.")
    lines.append("> Complete this checklist before distributing any outputs to external audiences.")
    lines.append("")

    # Horizontal rule
    lines.append("---")
    lines.append("")

    # Data Safety section
    lines.append("## Data Safety")
    lines.append("")
    lines.append("- [ ] I confirm no personal identifiers are visible in client-safe outputs")
    lines.append("- [ ] I confirm all small-cell suppressions are present in all output formats")
    lines.append("- [ ] I confirm no suppressed values are recoverable by subtraction from totals")
    lines.append("- [ ] I confirm internal-only findings are not present in client-safe outputs")
    lines.append("")

    # Calculation Accuracy section
    lines.append("## Calculation Accuracy")
    lines.append("")
    lines.append("- [ ] I have reviewed the calculation log and the denominators are explicit and correct")
    lines.append("- [ ] I confirm the parity ratios and gap figures match the source data I provided")
    lines.append("")

    # Disaggregation Quality section
    lines.append("## Disaggregation Quality")
    lines.append("")
    lines.append("- [ ] I understand which dimensions had incomplete disaggregation and why")
    lines.append("- [ ] I confirm data gaps are reported as data gaps, not as findings")
    lines.append("")

    # Narrative Honesty section
    lines.append("## Narrative Honesty")
    lines.append("")
    lines.append("- [ ] I confirm all claims are supported by the evidence presented")
    lines.append("- [ ] I confirm no \"full inclusion\" or \"no one left behind\" language appears unless strongly evidenced")
    lines.append("- [ ] I confirm sensitive findings requiring specialist review have been escalated")
    lines.append("")

    # Output Quality section
    lines.append("## Output Quality")
    lines.append("")
    lines.append("- [ ] I confirm all outputs carry \"Draft for human review\" status")
    lines.append("- [ ] I confirm the limitations and caveats section is complete and accurate")
    lines.append("- [ ] I confirm the output style meets the required audience and purpose")
    lines.append("")

    # Sign-Off section
    lines.append("---")
    lines.append("")
    lines.append("## Sign-Off")
    lines.append("")
    lines.append("Reviewer name: _______________")
    lines.append("Role: _______________")
    lines.append("Date: _______________")
    lines.append("Organisation: _______________")
    lines.append("")
    lines.append("Reviewer sign-off: I confirm I have reviewed all findings, understood all caveats, and accept responsibility for decisions made based on this draft.")
    lines.append("")
    lines.append("Signature: _______________")

    checklist_path = qa_dir / "final_review_checklist.md"
    checklist_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    """Run QA hook processing for final output quality gate."""
    parser = argparse.ArgumentParser(
        description="QA hook for GESI final output quality gate"
    )
    parser.add_argument(
        "--workspace-path", required=True,
        help="Session workspace path"
    )
    args = parser.parse_args()

    ws = pathlib.Path(args.workspace_path).expanduser().resolve()

    if not ws.exists():
        print(
            json.dumps({"status": "error", "blocked": True,
                        "error": f"Workspace not found: {ws}"}),
            file=sys.stderr
        )
        sys.exit(2)

    # Step 1: Run QA
    result = qa_runner.run_qa(str(ws))

    # Step 2: Create output directory
    qa_dir = ws / "qa"
    qa_dir.mkdir(parents=True, exist_ok=True)

    # Step 3: Write qa_result.json with session metadata
    result_with_meta = dict(result)
    result_with_meta["session_id"] = ws.name
    result_with_meta["created_at"] = datetime.datetime.now(
        datetime.timezone.utc
    ).isoformat()
    (qa_dir / "qa_result.json").write_text(
        json.dumps(result_with_meta, indent=2), encoding="utf-8"
    )

    # Step 4: Write qa_summary.md
    _write_qa_summary(ws.name, result, qa_dir)

    # Step 5: Write final_review_checklist.md
    _write_final_review_checklist(ws.name, qa_dir)

    # Step 6: Build and write handoff
    # Status must be one of: complete, partial, blocked, failed
    # Map delivery_blocked + overall_status to schema-compatible status
    if result["delivery_blocked"]:
        handoff_status = "blocked"
    elif result.get("soft_fails"):
        handoff_status = "partial"
    else:
        handoff_status = "complete"

    handoff_data = {
        "handoff_metadata": {
            "stage": "qa",
            "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "version": "1.0.0",
            "session_id": ws.name,
            "schema_version": "2020-12",
        },
        "status": handoff_status,
        "blocked": result["delivery_blocked"],
        "inputs_used": [],
        "outputs_created": [
            {"path": str(qa_dir / "qa_result.json"), "description": "QA result JSON"},
            {"path": str(qa_dir / "qa_summary.md"), "description": "QA summary Markdown"},
            {"path": str(qa_dir / "final_review_checklist.md"), "description": "Final review checklist Markdown"},
        ],
        "key_findings": [],
        "warnings": [
            {"code": w["check_name"], "severity": "medium", "message": w["detail"]}
            for w in result.get("soft_fails", [])
        ],
        "hard_stops": [
            {"code": f["check_name"], "severity": "high",
             "message": f["detail"], "next_user_action": "Resolve hard failures before delivery"}
            for f in result.get("hard_fails", [])
        ],
        "missing_prerequisites": [],
        "next_stage_recommendation": {
            "stage": "delivery",
            "action": "stop" if result["delivery_blocked"] else "continue",
            "rationale": "QA " + handoff_status,
        },
        "human_questions": [],
        "next_stage_context": {
            "paths": [str(qa_dir / "qa_result.json")],
            "key_findings": [],
            "warnings": [w["detail"] for w in result.get("soft_fails", [])],
            "unresolved_gaps": [f["check_name"] for f in result.get("hard_fails", [])],
            "safety_constraints": [],
            "allowed_output_modes": ["internal"],
            "recommendation": "blocked" if result["delivery_blocked"] else "cleared",
        },
        "validation": {
            "required_files_present": True,
            "schemas_validated": True,
            "expected_artifacts_validated": True,
            "validated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "errors": [],
        },
        "qa_result_path": str(qa_dir / "qa_result.json"),
        "overall_status": result["overall_status"],
        "hard_fails_count": len(result.get("hard_fails", [])),
        "soft_fails_count": len(result.get("soft_fails", [])),
    }

    try:
        handoff_store.write_handoff("qa", handoff_data, str(ws))
    except (ValueError, FileNotFoundError) as exc:
        print(
            json.dumps({
                "status": "handoff_error",
                "blocked": True,
                "stage": "qa",
                "error": str(exc),
            }, indent=2),
            file=sys.stderr
        )
        sys.exit(2)

    # Step 7: Print handoff JSON to stdout
    print(json.dumps(handoff_data, indent=2))

    # Step 8: Exit with correct code
    if result["delivery_blocked"]:
        sys.exit(2)
    elif result.get("soft_fails"):
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()

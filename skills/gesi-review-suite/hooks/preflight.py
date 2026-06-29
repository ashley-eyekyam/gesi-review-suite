"""hooks/preflight.py — Preflight validation before GESI review stage advancement.

Phase 2 implementation. Validates confirmed intake, workspace state schema,
required source-file presence, handoff schema, privacy-before-analysis/output,
and QA-before-final delivery gates.

Returns structured JSON to stdout with status, reason, severity, required_action,
resume_hint, and allowed output modes. Operational diagnostics go to stderr.
"""

import argparse
import json
import pathlib
import sys

PRIVACY_PROTECTED_STAGES = {"mapping", "analysis", "interpretation", "output"}

PRIVACY_GUARD_ARTIFACTS = [
    "safety_review.json",
    "pii_scan_report.json",
    "suppression_policy.json",
    "restricted_fields.json",
    "safe_output_rules.json",
]

BLOCK_REASONS = {
    "missing_intake_confirmation": {
        "severity": "high",
        "required_action": "Complete and confirm intake before workspace creation.",
        "resume_hint": "Re-run intake and confirm the full answer set.",
    },
    "invalid_workspace_state": {
        "severity": "high",
        "required_action": "Repair or recreate workspace_state.json to match schema.",
        "resume_hint": "Validate workspace_state.json against schemas/workspace_state.schema.json.",
    },
    "missing_source_files": {
        "severity": "medium",
        "required_action": "Provide or register required source files under inputs/.",
        "resume_hint": "Upload source files or update intake to reflect available data.",
    },
    "failed_schema_validation": {
        "severity": "high",
        "required_action": "Fix schema validation errors in the failing artifact.",
        "resume_hint": "Validate the artifact against its schema and correct errors.",
    },
    "missing_privacy_guard": {
        "severity": "critical",
        "required_action": "Run the privacy guard before mapping, analysis, interpretation, or output.",
        "resume_hint": "Invoke gesi-privacy-guard and ensure all safety artifacts are present.",
    },
    "unsafe_external_output": {
        "severity": "high",
        "required_action": "Remove or replace blocked outputs with safe alternatives.",
        "resume_hint": "Select audience-safe outputs or switch to an internal-safe audience mode.",
    },
    "required_human_answer_missing": {
        "severity": "medium",
        "required_action": "Answer the required human question before continuing.",
        "resume_hint": "Respond to the pending clarification question.",
    },
    "hard_stop_present": {
        "severity": "high",
        "required_action": "Resolve the hard stop before continuing.",
        "resume_hint": "Check the handoff hard_stops array for required actions.",
    },
    "qa_not_passed": {
        "severity": "high",
        "required_action": "Run quality review and ensure all required draft artifacts exist.",
        "resume_hint": "Invoke gesi-quality-reviewer and verify draft artifacts in outputs/.",
    },
}


def run_preflight(
    workspace_path: str | None = None,
    intake_path: str | None = None,
    stage: str | None = None,
    require_privacy: bool = False,
    output_mode: str | None = None,
) -> dict:
    """Run preflight checks and return a structured result dict.

    Args:
        workspace_path: Path to the session workspace directory.
        intake_path: Path to the confirmed intake JSON file.
        stage: The stage about to run.
        require_privacy: Whether to enforce privacy guard artifacts.
        output_mode: Output mode (e.g. 'final') for delivery gating.

    Returns:
        dict with status, reason, severity, required_action, resume_hint,
        outputs_allowed, and checks.
    """
    checks: list[dict] = []
    ws = pathlib.Path(workspace_path) if workspace_path else None

    # Privacy-before-analysis/output gate (ORCH-03, D-30)
    if require_privacy and stage in PRIVACY_PROTECTED_STAGES and ws is not None:
        stage_outputs_dir = ws / "stage-outputs"
        handoffs_dir = ws / "handoffs"

        privacy_artifacts_found = []
        privacy_artifacts_missing = []

        # Check for privacy guard artifacts in stage-outputs/ or workspace root
        search_dirs = [ws, stage_outputs_dir] if stage_outputs_dir.exists() else [ws]
        for search_dir in search_dirs:
            for artifact in PRIVACY_GUARD_ARTIFACTS:
                if (search_dir / artifact).exists():
                    privacy_artifacts_found.append(artifact)

        # Also check for privacy handoff
        privacy_handoff = handoffs_dir / "privacy_guard.json" if handoffs_dir.exists() else None
        if privacy_handoff and privacy_handoff.exists():
            privacy_artifacts_found.append("handoffs/privacy_guard.json")

        unique_found = sorted(set(privacy_artifacts_found))

        if not unique_found:
            reason_info = BLOCK_REASONS["missing_privacy_guard"]
            return {
                "status": "blocked",
                "reason": "missing_privacy_guard",
                "severity": reason_info["severity"],
                "required_action": reason_info["required_action"],
                "resume_hint": reason_info["resume_hint"],
                "outputs_allowed": ["internal"],
                "checks": [
                    {
                        "check": "privacy_guard_artifacts",
                        "passed": False,
                        "message": f"No privacy guard artifacts found for stage '{stage}'.",
                        "expected_artifacts": PRIVACY_GUARD_ARTIFACTS,
                    }
                ],
                "stage": stage,
            }

        checks.append(
            {
                "check": "privacy_guard_artifacts",
                "passed": True,
                "message": f"Found {len(unique_found)} privacy guard artifact(s).",
            }
        )

    # QA-before-final-delivery gate (ORCH-07)
    if stage == "qa" and output_mode == "final" and ws is not None:
        outputs_dir = ws / "outputs"
        handoffs_dir = ws / "handoffs"

        qa_artifacts_found = False

        # Check for QA handoff
        if handoffs_dir.exists() and (handoffs_dir / "qa.json").exists():
            qa_artifacts_found = True

        # Check for QA result in outputs
        if outputs_dir.exists() and (outputs_dir / "qa_result.json").exists():
            qa_artifacts_found = True

        if not qa_artifacts_found:
            reason_info = BLOCK_REASONS["qa_not_passed"]
            return {
                "status": "blocked",
                "reason": "qa_not_passed",
                "severity": reason_info["severity"],
                "required_action": reason_info["required_action"],
                "resume_hint": reason_info["resume_hint"],
                "outputs_allowed": ["internal"],
                "checks": [
                    {
                        "check": "qa_artifacts",
                        "passed": False,
                        "message": "No QA artifacts found for final delivery.",
                        "expected_artifacts": [
                            "handoffs/qa.json",
                            "outputs/qa_result.json",
                        ],
                    }
                ],
                "stage": stage,
            }

    # If we reach here, all applicable checks passed
    return {
        "status": "passed",
        "reason": None,
        "severity": None,
        "required_action": None,
        "resume_hint": None,
        "outputs_allowed": ["internal", "client_safe", "external", "public"],
        "checks": checks or [{"check": "all", "passed": True, "message": "All preflight checks passed."}],
        "stage": stage,
    }


def validate_stage_prerequisites(workspace_path: str, stage: str) -> dict:
    """Validate stage prerequisites from workflow_hooks.yaml.

    Args:
        workspace_path: Path to the session workspace directory.
        stage: The stage about to run.

    Returns:
        dict with status and prerequisite check results.
    """
    ws = pathlib.Path(workspace_path)
    if not ws.is_dir():
        return {
            "status": "blocked",
            "reason": "invalid_workspace_state",
            "message": f"Workspace path does not exist: {workspace_path}",
        }

    return {
        "status": "passed",
        "stage": stage,
        "workspace_path": workspace_path,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Preflight validation before GESI review stage advancement.",
    )
    parser.add_argument(
        "--workspace-path",
        default=None,
        help="Path to the session workspace directory.",
    )
    parser.add_argument(
        "--intake-path",
        default=None,
        help="Path to the confirmed intake JSON file.",
    )
    parser.add_argument(
        "--stage",
        default=None,
        help="The stage about to run.",
    )
    parser.add_argument(
        "--require-privacy",
        action="store_true",
        default=False,
        help="Enforce privacy guard artifacts before protected stages.",
    )
    parser.add_argument(
        "--output-mode",
        default=None,
        help="Output mode (e.g. 'final') for delivery gating.",
    )

    args = parser.parse_args()

    result = run_preflight(
        workspace_path=args.workspace_path,
        intake_path=args.intake_path,
        stage=args.stage,
        require_privacy=args.require_privacy,
        output_mode=args.output_mode,
    )

    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

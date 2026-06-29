"""scripts/report_json_builder.py — Build a schema-valid JSON report model from workspace stage outputs.

Phase 6 implementation — reads all stage handoff files from the workspace and assembles
them into a single structured JSON report model that validates against
full_review_report.schema.json. This JSON model is then consumed by all rendering
scripts (render_docx, render_pdf, etc.).

Visibility filtering (D-03): blocked findings and claims are never included in any
model. internal-only findings are excluded from external-facing report types.
"""

import argparse
import json
import pathlib
import re
import sys
import uuid
from datetime import datetime, timezone
from typing import Any

import jsonschema

REPORT_TYPES = [
    "full_gesi_review",
    "donor_inclusion_annex",
    "management_brief",
    "proposal_evidence_pack",
    "data_collection_improvement_note",
]

# Output type → allowed finding visibility values.
# blocked is intentionally absent from every list — D-03 locked.
VISIBILITY_FILTER: dict[str, list[str]] = {
    "full_gesi_review": ["external-safe", "internal-only"],
    "management_brief": ["external-safe", "internal-only"],
    "donor_inclusion_annex": ["external-safe"],
    "proposal_evidence_pack": ["external-safe"],
    "data_collection_improvement_note": ["external-safe"],
}

# Output type → allowed claim_status values.
# blocked is intentionally absent from every list.
CLAIM_STATUS_FILTER: dict[str, list[str]] = {
    "full_gesi_review": ["safe_for_external", "safe_for_donor", "internal_only"],
    "management_brief": ["safe_for_external", "safe_for_donor", "internal_only"],
    "donor_inclusion_annex": ["safe_for_external", "safe_for_donor"],
    "proposal_evidence_pack": ["safe_for_external"],
    "data_collection_improvement_note": ["safe_for_external"],
}

# Report type → list of top-level section keys to include in the output dict.
# full_gesi_review includes all sections; narrower report types omit irrelevant
# sections (D-04).
SECTION_INCLUSION: dict[str, list[str]] = {
    "full_gesi_review": [
        "report_id", "report_type", "generated_at", "session_id",
        "draft_marker", "metadata", "programme_context", "executive_summary",
        "findings", "recommendations", "data_limitations", "safe_claims_bank",
        "human_review_checklist", "human_review", "output_metadata",
        "action_matrix", "suppression_log_path", "safety_review", "qa",
    ],
    "management_brief": [
        "report_id", "report_type", "generated_at", "session_id",
        "draft_marker", "metadata", "programme_context", "executive_summary",
        "findings", "recommendations", "data_limitations", "safe_claims_bank",
        "human_review_checklist", "human_review", "output_metadata",
        "action_matrix", "suppression_log_path", "qa",
    ],
    "donor_inclusion_annex": [
        "report_id", "report_type", "generated_at", "session_id",
        "draft_marker", "metadata", "programme_context", "executive_summary",
        "findings", "recommendations", "data_limitations", "safe_claims_bank",
        "human_review_checklist", "human_review", "output_metadata",
        "action_matrix", "suppression_log_path", "qa",
    ],
    "proposal_evidence_pack": [
        "report_id", "report_type", "generated_at", "session_id",
        "draft_marker", "metadata", "programme_context", "executive_summary",
        "findings", "safe_claims_bank",
        "human_review_checklist", "human_review", "output_metadata", "qa",
    ],
    "data_collection_improvement_note": [
        "report_id", "report_type", "generated_at", "session_id",
        "draft_marker", "metadata", "programme_context", "executive_summary",
        "data_limitations", "recommendations",
        "human_review_checklist", "human_review", "output_metadata", "qa",
    ],
}


# ── helpers ───────────────────────────────────────────────────────────────


def _workspace_path(workspace: str) -> pathlib.Path:
    """Resolve and return a safe workspace path."""
    if not workspace:
        raise ValueError("workspace path is required")
    return pathlib.Path(workspace).expanduser().resolve()


def _read_json(path: pathlib.Path) -> dict[str, Any]:
    """Read a JSON file, returning an empty dict when the file is missing."""
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    return data if isinstance(data, dict) else {}


def _read_json_list(path: pathlib.Path) -> list[Any]:
    """Read a JSON file, returning an empty list when the file is missing."""
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    return data if isinstance(data, list) else []


# ── filtering ─────────────────────────────────────────────────────────────


def filter_findings(findings: list[dict], report_type: str) -> list[dict]:
    """Return findings whose visibility is allowed for *report_type*.

    blocked visibility is never in any allowed list — enforced by omission from
    VISIBILITY_FILTER.
    """
    allowed = VISIBILITY_FILTER.get(report_type, ["external-safe"])
    return [f for f in findings if f.get("visibility") in allowed]


def filter_claims(claims: list[dict], report_type: str) -> list[dict]:
    """Return claims whose claim_status is allowed for *report_type*.

    blocked claim_status is never in any allowed list — enforced by omission.
    """
    allowed = CLAIM_STATUS_FILTER.get(report_type, ["safe_for_external"])
    return [c for c in claims if c.get("claim_status") in allowed]


# ── sanitisation ──────────────────────────────────────────────────────────


_BLOCKED_COUNT_PATTERN = re.compile(
    r"\bblocked\b\s+\d+\s+\bfindings?\b",
    re.IGNORECASE,
)


def _sanitise_summary_visibility(summary_text: str) -> str:
    """Replace blocked-finding count phrases with safe wording.

    Pitfall 6 protection (RESEARCH.md, line ~759): the Phase 5 executive
    summary may contain internal rollup strings like "blocked: 3 finding(s)".

    We replace any occurrence of the word "blocked" followed by a digit and
    "finding(s)" with: "Some findings could not be included in this output."
    """
    if not summary_text:
        return summary_text
    return _BLOCKED_COUNT_PATTERN.sub(
        "Some findings could not be included in this output",
        summary_text,
    )


# ── model assembly ───────────────────────────────────────────────────────


def build_report_json(workspace_path: str, report_type: str) -> dict[str, Any]:
    """Build a schema-valid JSON report model from workspace stage outputs.

    Args:
        workspace_path: Path to the session workspace folder.
        report_type: One of REPORT_TYPES.

    Returns:
        Schema-valid report dict matching full_review_report.schema.json.

    Raises:
        ValueError: If *report_type* is not a known value.
    """
    if report_type not in REPORT_TYPES:
        raise ValueError(
            f"report_type '{report_type}' not in REPORT_TYPES"
        )

    ws = _workspace_path(workspace_path)
    session_id = ws.name

    # ── load stage handoffs ────────────────────────────────────────────

    interpretation = _read_json(ws / "handoffs" / "interpretation.json")
    safety_review = _read_json(ws / "handoffs" / "safety_review.json")

    findings_raw = _read_json_list(ws / "stage-outputs" / "findings.json")
    claims_raw = _read_json_list(ws / "stage-outputs" / "safe_claim_bank.json")
    recommendations = _read_json_list(ws / "stage-outputs" / "recommendations.json")
    action_matrix = _read_json_list(ws / "stage-outputs" / "action_matrix.json")

    intake = _read_json(ws / "intake" / "intake.json")

    # ── apply visibility and claim filters ─────────────────────────────

    findings_filtered = filter_findings(findings_raw, report_type)
    claims_filtered = filter_claims(claims_raw, report_type)

    # ── extract / sanitise executive summary ───────────────────────────

    raw_summary = ""
    if isinstance(interpretation, dict):
        raw_summary = interpretation.get("executive_summary", "")
    if not isinstance(raw_summary, str):
        raw_summary = ""
    executive_summary = _sanitise_summary_visibility(raw_summary)

    # ── assemble data limitations ──────────────────────────────────────

    data_limitations: list[str] = []
    if not findings_raw:
        data_limitations.append(
            "No findings.json found in stage-outputs — findings list is empty."
        )
    if not recommendations:
        data_limitations.append(
            "No recommendations.json found in stage-outputs — recommendations list is empty."
        )
    if not claims_raw:
        data_limitations.append(
            "No safe_claim_bank.json found in stage-outputs — safe claims bank is empty."
        )

    # ── suppression log path ───────────────────────────────────────────

    suppression_log_path = None
    if isinstance(safety_review, dict):
        suppression_log_path = safety_review.get("suppression_log_path")

    # ── programme context ──────────────────────────────────────────────

    programme_context: dict[str, Any] = {}
    if isinstance(intake, dict):
        programme_context = intake

    # ── build the full model ───────────────────────────────────────────

    report_id = str(uuid.uuid4())
    generated_at = datetime.now(timezone.utc).isoformat()

    model: dict[str, Any] = {
        "report_id": report_id,
        "report_type": report_type,
        "generated_at": generated_at,
        "session_id": session_id,
        "draft_marker": "Draft for human review",
        "metadata": {
            "session_id": session_id,
            "created_at": generated_at,
            "project_name": programme_context.get("project_name", ""),
        },
        "programme_context": programme_context,
        "executive_summary": executive_summary,
        "findings": findings_filtered,
        "recommendations": recommendations,
        "data_limitations": data_limitations,
        "safe_claims_bank": claims_filtered,
        "human_review_checklist": [
            "Verify all findings with programme team before finalising.",
            "Check that suppression decisions are preserved in rendered outputs.",
            "Confirm no blocked or internal-only content appears in external-facing outputs.",
            "Review draft marker presence on every page and slide.",
        ],
        "human_review": {
            "required": True,
            "checklist": [
                "Verify all findings with programme team.",
            ],
        },
        "output_metadata": {
            "title": f"GESI Review — {report_type.replace('_', ' ').title()}",
            "audience": "internal",
            "report_type": report_type,
        },
        "action_matrix": action_matrix,
        "suppression_log_path": suppression_log_path,
        "safety_review": safety_review if isinstance(safety_review, dict) else {},
        "qa": {
            "draft_marker_verified": False,
            "suppression_labels_present": False,
            "no_raw_data": False,
            "status": "pending",
        },
    }

    # ── apply section inclusion filter ─────────────────────────────────

    included_sections = SECTION_INCLUSION.get(report_type, [])
    if included_sections:
        model = {k: v for k, v in model.items() if k in included_sections}

    return model


# ── schema validation ───────────────────────────────────────────────────


def _default_schema_path() -> pathlib.Path:
    """Return the default path to full_review_report.schema.json."""
    return (
        pathlib.Path(__file__).resolve().parents[1]
        / "schemas"
        / "full_review_report.schema.json"
    )


def validate_report_json(
    report_json: dict[str, Any],
    schema_path: str | None = None,
) -> dict[str, Any]:
    """Validate a report JSON dict against full_review_report.schema.json.

    Args:
        report_json: Report dict to validate.
        schema_path: Optional path to the schema file.  Defaults to the
            bundled full_review_report.schema.json.

    Returns:
        Dict with keys: ``valid`` (bool), ``errors`` (list of error strings).
    """
    sp = pathlib.Path(schema_path) if schema_path else _default_schema_path()
    schema = json.loads(sp.read_text(encoding="utf-8"))

    validator = jsonschema.Draft202012Validator(schema)
    errors: list[str] = []
    for err in sorted(validator.iter_errors(report_json), key=lambda e: list(e.path)):
        path_str = "/".join(str(p) for p in err.absolute_path) or "<root>"
        errors.append(f"{path_str}: {err.message}")

    return {"valid": len(errors) == 0, "errors": errors}


# ── CLI ──────────────────────────────────────────────────────────────────


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build a schema-valid JSON report model from workspace stage outputs.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python report_json_builder.py --workspace /ws "
            "--report-type donor_inclusion_annex --output report.json\n"
            "  python report_json_builder.py --workspace /ws "
            "--report-type full_gesi_review --validate --output report.json\n"
        ),
    )
    parser.add_argument(
        "--workspace", required=True,
        help="Path to session workspace directory",
    )
    parser.add_argument(
        "--report-type", dest="report_type",
        choices=REPORT_TYPES, default="full_gesi_review",
        help="Report type to build (default: full_gesi_review)",
    )
    parser.add_argument(
        "--validate", action="store_true",
        help="Validate output against full_review_report.schema.json before writing",
    )
    parser.add_argument(
        "--output", default=None,
        help="Optional path to write report JSON (default: stdout)",
    )

    args = parser.parse_args()

    result = build_report_json(args.workspace, args.report_type)
    if args.validate:
        validation = validate_report_json(result)
        if not validation["valid"]:
            print(f"Validation errors: {validation['errors']}", file=sys.stderr)
            sys.exit(1)

    output = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        pathlib.Path(args.output).write_text(output, encoding="utf-8")
        print(f"Report JSON written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

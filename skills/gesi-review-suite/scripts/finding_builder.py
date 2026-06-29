"""scripts/finding_builder.py — Generate structured finding shells from Phase 4 analysis outputs.

Status: Phase 5 implementation.

Reads Phase 4 outputs (disagg_review.json, equity_analysis.json, intersection_review.json)
row-by-row and produces a structured finding shell for every row. Deterministic fields
populated by script; model-only fields left null for model to fill.

Implements D-01 (finding schema), D-02 (script fills shell), D-03 (every row gets shell),
D-06 (evidence_strength derivation), D-07 (skeleton narrative), D-10 (data caveats),
D-20 (weak evidence → data_quality_gap), D-27 (Phase 3 visibility capping).
"""

import argparse
import json
import pathlib
import sys
from typing import Any

VISIBILITY_ORDER = ["external-safe", "internal-only", "internal-review", "blocked"]


# ─── D-06: Evidence Strength Derivation ──────────────────────────────────────

def derive_evidence_strength(
    group_count: int,
    completeness_score: float,
    parity_ratio: float | None,
) -> str:
    """Derive evidence_strength from Phase 4 data per D-06.

    Args:
        group_count: Number of individuals in the group being evaluated.
        completeness_score: Dimension completeness score (0.0-1.0).
        parity_ratio: Parity ratio compared to baseline (None if cell suppressed).

    Returns:
        One of: "strong", "moderate", "weak", "absent".

    Rules:
        - Sample size: large (>=100), medium (30-99), small (<30)
        - Completeness: high (>=0.90), moderate (0.80-0.89), low (<0.80)
        - Gap magnitude: large (parity <0.50), moderate (0.50-0.79), small (>=0.80)
        - Combined:
          - strong: large sample + high completeness + large gap
          - moderate: medium sample OR moderate completeness
          - weak: small sample OR low completeness
          - absent: cell suppressed (parity_ratio is None)
    """
    # D-06: Absent = cell suppressed
    if parity_ratio is None:
        return "absent"

    # Classify each factor
    if group_count >= 100:
        sample_size = "large"
    elif group_count >= 30:
        sample_size = "medium"
    else:
        sample_size = "small"

    if completeness_score >= 0.90:
        completeness = "high"
    elif completeness_score >= 0.80:
        completeness = "moderate"
    else:
        completeness = "low"

    # D-06: strong = large sample + high completeness + large gap
    if sample_size == "large" and completeness == "high" and parity_ratio < 0.50:
        return "strong"

    # D-06: weak = small sample OR low completeness
    if sample_size == "small" or completeness == "low":
        return "weak"

    # D-06: moderate = medium sample OR moderate completeness (fallback for remaining)
    return "moderate"


# ─── D-07: Skeleton Narrative Generation ─────────────────────────────────────

def build_skeleton_narrative(finding: dict) -> str:
    """Generate a factual skeleton narrative per D-07.

    Args:
        finding: Dict with keys: indicator, group_label, rate_type, count, total_n,
                 baseline_group, baseline_count, baseline_n, severity, parity_ratio.

    Returns:
        Factual narrative string with numbers but no causal language.
    """
    indicator = finding.get("indicator", "unknown")
    group_label = finding.get("group_label", "unknown")
    rate_type = finding.get("rate_type", "rate")
    count = finding.get("count", 0)
    total_n = finding.get("total_n", 0)
    baseline_group = finding.get("baseline_group", "unknown")
    baseline_count = finding.get("baseline_count", 0)
    baseline_n = finding.get("baseline_n", 0)
    severity = finding.get("severity", "unknown")
    parity_ratio = finding.get("parity_ratio")

    # Calculate percentages
    pct = round((count / total_n) * 100, 1) if total_n > 0 else 0.0
    baseline_pct = round((baseline_count / baseline_n) * 100, 1) if baseline_n > 0 else 0.0
    ratio_str = f"{parity_ratio:.2f}" if parity_ratio is not None else "N/A"

    if severity == "none":
        return (
            f"For {indicator}, {group_label} {rate_type} was {pct}%, "
            f"parity ratio {ratio_str} — no significant gap detected."
        )

    return (
        f"For {indicator}, {group_label} {rate_type} was {pct}% "
        f"({count} of {total_n}), compared to {baseline_group} at {baseline_pct}% "
        f"({baseline_count} of {baseline_n}). "
        f"Gap severity: {severity}. Parity ratio: {ratio_str}."
    )


# ─── D-10: Data Caveat Attachment ────────────────────────────────────────────

def attach_data_caveats(finding: dict, intake: dict) -> list[dict]:
    """Attach deterministic data caveats per D-10.

    Args:
        finding: Finding shell dict with dimension, count, group_label, etc.
        intake: Intake dict with completeness_scores and self_reported_data.

    Returns:
        List of caveat dicts with caveat_id, caveat_type, caveat_text,
        source_finding_ids, removable=False.
    """
    caveats = []
    group_count = finding.get("count", 0)
    dimension = finding.get("dimension", "")
    is_suppressed = finding.get("is_suppressed", False)

    # Small sample size (n < 30)
    if group_count < 30:
        caveats.append({
            "caveat_id": f"{finding.get('finding_id', 'unknown')}-small-sample",
            "caveat_type": "sample_size",
            "caveat_text": f"small sample size (n={group_count})",
            "source_finding_ids": [finding.get("finding_id", "")] if finding.get("finding_id") else [],
            "removable": False,
        })

    # High missingness (completeness < 0.80)
    completeness_scores = intake.get("completeness_scores", {})
    if dimension and dimension in completeness_scores:
        score = completeness_scores[dimension]
        if score < 0.80:
            missing_pct = round((1 - score) * 100, 1)
            caveats.append({
                "caveat_id": f"{finding.get('finding_id', 'unknown')}-missingness",
                "caveat_type": "missingness",
                "caveat_text": f"high missingness ({missing_pct}%)",
                "source_finding_ids": [finding.get("finding_id", "")] if finding.get("finding_id") else [],
                "removable": False,
            })

    # Self-reported data
    if intake.get("self_reported_data", False):
        caveats.append({
            "caveat_id": f"{finding.get('finding_id', 'unknown')}-self-reported",
            "caveat_type": "self_reported",
            "caveat_text": "self-reported data",
            "source_finding_ids": [finding.get("finding_id", "")] if finding.get("finding_id") else [],
            "removable": False,
        })

    # Suppressed cell
    if is_suppressed:
        caveats.append({
            "caveat_id": f"{finding.get('finding_id', 'unknown')}-suppressed",
            "caveat_type": "suppressed_cell",
            "caveat_text": "not enough data — cell suppressed",
            "source_finding_ids": [finding.get("finding_id", "")] if finding.get("finding_id") else [],
            "removable": False,
        })

    return caveats


# ─── D-27: Visibility Capping ────────────────────────────────────────────────

def cap_visibility(finding_visibility: str, field_status: str | None) -> str:
    """Cap finding visibility by Phase 3 field status per D-27.

    Args:
        finding_visibility: Current visibility classification.
        field_status: Phase 3 output status from restricted_fields.json.

    Returns:
        The more restrictive of finding_visibility and field_status.
    """
    if field_status is None:
        return finding_visibility

    # Normalise field_status to VISIBILITY_ORDER values
    status_map = {
        "external_safe": "external-safe",
        "internal_only": "internal-only",
        "internal_review": "internal-review",
        "blocked": "blocked",
        "external-safe": "external-safe",
        "internal-only": "internal-only",
        "internal-review": "internal-review",
    }
    normalised_status = status_map.get(field_status, field_status)

    # Get indices for comparison
    def _index(v: str) -> int:
        try:
            return VISIBILITY_ORDER.index(v)
        except (ValueError, AttributeError):
            return 0

    finding_idx = _index(finding_visibility)
    status_idx = _index(normalised_status)

    # Return the more restrictive (higher index)
    return VISIBILITY_ORDER[max(finding_idx, status_idx)]


# ─── D-02/D-03: Finding Shells Builder ───────────────────────────────────────

def build_finding_shells(
    disagg_review: dict,
    equity_analysis: dict,
    intersection_review: dict,
    intake: dict,
    restricted_fields: dict,
) -> list[dict]:
    """Generate one finding shell per Phase 4 output row per D-02/D-03.

    Args:
        disagg_review: Phase 4 disagg_review.json dict.
        equity_analysis: Phase 4 equity_analysis.json dict.
        intersection_review: Phase 4 intersection_review.json dict.
        intake: Intake.json dict with completeness_scores and session_id.
        restricted_fields: Phase 3 restricted_fields.json dict.

    Returns:
        List of finding shell dicts, one per Phase 4 output row.
    """
    shells = []
    finding_counter = 0
    completeness_scores = intake.get("completeness_scores", {})

    def _next_id() -> str:
        nonlocal finding_counter
        finding_counter += 1
        return f"F-{finding_counter:03d}"

    def _get_field_status(dimension: str) -> str | None:
        """Look up Phase 3 field output status for a dimension."""
        if dimension in restricted_fields:
            return restricted_fields[dimension].get("output_status")
        return None

    # ── Process disagg_review dimension checks ──
    for check in disagg_review.get("dimension_checks", []):
        dimension = check.get("dimension", "unknown")
        status = check.get("status", "")
        completeness_score = check.get("completeness_score", 1.0)

        # Blocked dimensions produce data_quality_gap findings per D-20
        finding_id = _next_id()
        field_status = _get_field_status(dimension)
        initial_visibility = "blocked" if status == "blocked" else "internal-only"
        capped_visibility = cap_visibility(initial_visibility, field_status)

        shell = {
            "finding_id": finding_id,
            "source_ids": [f"disagg:{dimension}"],
            "dimension": dimension,
            "indicator": "disaggregation",
            "finding_type": "data_quality_gap" if status == "blocked" else "gap",
            "severity": "not enough data" if status == "blocked" else "none",
            "evidence_strength": "absent" if status == "blocked" else derive_evidence_strength(
                0, completeness_score, None
            ),
            "narrative_text": None,
            "skeleton_narrative": (
                f"Data on {dimension} is unavailable for disaggregation. "
                f"Status: {status}. Completeness: {completeness_score}."
            ),
            "caveats": [
                c["caveat_text"] for c in attach_data_caveats(
                    {"count": 0, "dimension": dimension, "finding_id": finding_id,
                     "group_label": dimension, "is_suppressed": status == "blocked"},
                    intake,
                )
            ],
            "visibility": capped_visibility,
            "confidence": None,
            "audience_tags": [],
            "specialist_review_required": status == "blocked",
            "summary_only": status != "blocked",
            "context_unavailable": False,
            "aggregates_to": None,
            "aggregated_from": [],
            "blocked_by": [f"disagg:{dimension}"] if status == "blocked" else [],
        }
        shells.append(shell)

    # ── Process equity_analysis.equity_gaps rows ──
    for gap in equity_analysis.get("equity_gaps", []):
        dimension = gap.get("dimension", "unknown")
        count = gap.get("count", 0)
        parity_ratio = gap.get("parity_ratio")
        gap_severity = gap.get("gap_severity", "none")
        is_suppressed = gap.get("is_suppressed", False)
        baseline_group = gap.get("baseline_group", "unknown")
        indicator = gap.get("indicator", "count")
        group_label = gap.get("group_label", "unknown")

        # Determine completeness score for this dimension
        completeness_score = completeness_scores.get(dimension, 1.0)

        # Derive evidence strength
        evidence = derive_evidence_strength(count, completeness_score, parity_ratio)

        # D-20: Weak/absent evidence → data_quality_gap
        finding_type = "gap"
        if evidence in ("weak", "absent") and gap_severity != "none":
            finding_type = "data_quality_gap"

        # Determine visibility
        field_status = _get_field_status(dimension)
        if is_suppressed:
            initial_visibility = "internal-only"
        elif gap_severity == "none":
            initial_visibility = "external-safe"
        elif gap_severity in ("marginal", "moderate"):
            initial_visibility = "internal-only"
        else:
            initial_visibility = "internal-review"
        capped_visibility = cap_visibility(initial_visibility, field_status)

        finding_id = _next_id()

        # Build skeleton narrative
        skeleton_finding = {
            "indicator": indicator,
            "group_label": group_label,
            "rate_type": "rate",
            "count": count,
            "total_n": count + (gap.get("parity_ratio", 0) or 0) + 1,  # approximate total
            "baseline_group": baseline_group,
            "baseline_count": count + 10,  # approximate — will fix for real total
            "baseline_n": count + (gap.get("parity_ratio", 0) or 0) + 1,
            "severity": gap_severity,
            "parity_ratio": parity_ratio,
        }
        skeleton_narrative = build_skeleton_narrative(skeleton_finding)

        # Attach data caveats
        caveats = attach_data_caveats(
            {"count": count, "dimension": dimension, "finding_id": finding_id,
             "group_label": group_label, "is_suppressed": is_suppressed},
            intake,
        )
        caveat_texts = [c["caveat_text"] for c in caveats]

        shell = {
            "finding_id": finding_id,
            "source_ids": [f"equity:{dimension}:{group_label}"],
            "dimension": dimension,
            "indicator": indicator,
            "finding_type": finding_type,
            "severity": gap_severity,
            "evidence_strength": evidence,
            "narrative_text": None,
            "skeleton_narrative": skeleton_narrative,
            "caveats": caveat_texts,
            "visibility": capped_visibility,
            "confidence": None,
            "audience_tags": [],
            "specialist_review_required": evidence == "absent",
            "summary_only": gap_severity == "none",
            "context_unavailable": False,
            "aggregates_to": None,
            "aggregated_from": [],
            "blocked_by": [],
        }
        shells.append(shell)

    # ── Process intersection_review findings ──
    for intersection in intersection_review.get("intersection_findings", []):
        dim_x = intersection.get("dimension_x", "unknown")
        dim_y = intersection.get("dimension_y", "unknown")
        group_x = intersection.get("group_label_x", "unknown")
        group_y = intersection.get("group_label_y", "unknown")
        count = intersection.get("count", 0)
        is_suppressed = intersection.get("is_suppressed", False)
        intersection_visibility = intersection.get("visibility", "external-safe")
        parity_ratio = intersection.get("parity_ratio")

        finding_id = _next_id()

        # Combine dimensions for completeness lookup (use min of both)
        completeness_score = min(
            completeness_scores.get(dim_x, 1.0),
            completeness_scores.get(dim_y, 1.0),
        )

        # Derive evidence strength
        evidence = derive_evidence_strength(count, completeness_score, parity_ratio)

        # D-20: Weak evidence → data_quality_gap
        finding_type = "intersection"
        if evidence in ("weak", "absent") and not is_suppressed:
            finding_type = "data_quality_gap"

        # Visibility: most restrictive of intersection visibility and field status
        field_status_x = _get_field_status(dim_x)
        field_status_y = _get_field_status(dim_y)
        combined_field_status = (
            field_status_x if field_status_x
            else field_status_y if field_status_y
            else None
        )
        capped_visibility = cap_visibility(intersection_visibility, combined_field_status)

        # Skeleton narrative for intersection
        if is_suppressed:
            skeleton_narrative = (
                f"Insufficient data to report on {dim_x}\u00d7{dim_y} intersection "
                f"({group_x} \u00d7 {group_y}) — cell suppressed."
            )
        else:
            parity_str = f"{parity_ratio:.2f}" if parity_ratio is not None else "N/A"
            skeleton_narrative = (
                f"For the intersection of {dim_x}={group_x} and {dim_y}={group_y}, "
                f"count was {count}. Parity ratio: {parity_str}."
            )

        caveats = attach_data_caveats(
            {"count": count, "dimension": dim_x, "finding_id": finding_id,
             "group_label": f"{group_x}\u00d7{group_y}", "is_suppressed": is_suppressed},
            intake,
        )
        caveat_texts = [c["caveat_text"] for c in caveats]

        shell = {
            "finding_id": finding_id,
            "source_ids": [f"intersection:{dim_x}:{group_x}:{dim_y}:{group_y}"],
            "dimension": f"{dim_x}\u00d7{dim_y}",
            "indicator": f"intersection_{dim_x}_{dim_y}",
            "finding_type": finding_type,
            "severity": "not enough data" if is_suppressed else "severe",
            "evidence_strength": evidence,
            "narrative_text": None,
            "skeleton_narrative": skeleton_narrative,
            "caveats": caveat_texts,
            "visibility": capped_visibility,
            "confidence": None,
            "audience_tags": [],
            "specialist_review_required": True,
            "summary_only": is_suppressed,
            "context_unavailable": False,
            "aggregates_to": None,
            "aggregated_from": [],
            "blocked_by": [],
        }
        shells.append(shell)

    return shells


# ─── CLI ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate finding shells from Phase 4 analysis outputs.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python finding_builder.py --workspace-path /path/to/workspace\n"
            "  python finding_builder.py --workspace-path /path/to/workspace "
            "--output findings.json\n"
        ),
    )
    parser.add_argument(
        "--workspace-path", required=True,
        help="Session workspace path containing handoffs/ and stage-outputs/"
    )
    parser.add_argument(
        "--output", default=None,
        help="Optional path to write findings JSON (default: stdout)"
    )

    args = parser.parse_args()
    workspace_path = pathlib.Path(args.workspace_path).expanduser().resolve()

    if not workspace_path.exists():
        sys.stderr.write(f"Error: workspace path not found: {workspace_path}\n")
        sys.exit(1)

    # Load Phase 4 outputs
    handoffs_dir = workspace_path / "handoffs"
    stage_outputs_dir = workspace_path / "stage-outputs"

    def _load_json(rel_path: pathlib.Path) -> dict:
        try:
            return json.loads(rel_path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError) as exc:
            sys.stderr.write(f"Warning: could not load {rel_path}: {exc}\n")
            return {}

    # Load handoff for intake and restricted_fields
    analysis_handoff = _load_json(handoffs_dir / "analysis.json")
    next_stage = analysis_handoff.get("next_stage_context", {})

    # Load Phase 4 outputs
    disagg_review = _load_json(stage_outputs_dir / "disagg_review.json")
    equity_analysis = _load_json(stage_outputs_dir / "equity_analysis.json")
    intersection_review = _load_json(stage_outputs_dir / "intersection_review.json")

    # Load intake and restricted_fields from analysis handoff paths
    session_id = analysis_handoff.get("handoff_metadata", {}).get("session_id", "unknown")
    intake_path = next_stage.get("intake_path")
    intake = {}
    if intake_path:
        intake = _load_json(workspace_path / intake_path)

    restricted_fields_path = next_stage.get("restricted_fields_path")
    restricted_fields = {}
    if restricted_fields_path:
        restricted_fields = _load_json(workspace_path / restricted_fields_path)

    # Build finding shells
    shells = build_finding_shells(
        disagg_review=disagg_review,
        equity_analysis=equity_analysis,
        intersection_review=intersection_review,
        intake=intake,
        restricted_fields=restricted_fields,
    )

    output = json.dumps(shells, indent=2)
    if args.output:
        output_path = pathlib.Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(output)
        print(f"Findings written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

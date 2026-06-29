"""scripts/recommendation_builder.py — Build structured recommendations from GESI analysis findings.

Status: Phase 5 implementation complete.

Translates equity gap findings, disaggregation completeness gaps, and data quality
issues into actionable, evidence-linked recommendations with responsible roles,
urgency levels, monitoring indicators, and risk notes.

Implements D-28 (9-category vocabulary), D-29 (primary mapping), D-30 (1:1 cardinality),
D-31 (evidence basis always present), D-20 (weak evidence -> data collection recs),
D-21 (data collection rec structure).
"""

import argparse
import json
import pathlib
import sys
import uuid
from typing import Any


URGENCY_LEVELS = ["immediate", "short_term", "medium_term", "long_term"]

RECOMMENDATION_TYPES = [
    "programme_adaptation",
    "data_collection_improvement",
    "staffing_and_capacity",
    "partnership",
    "safeguarding",
    "monitoring_and_evaluation",
    "further_investigation",
    "donor_reporting_caveats",
    "specialist_review",
]

# D-29: Primary mapping from finding_type to recommendation_type.
PRIMARY_MAPPING = {
    "equity_gap": "programme_adaptation",
    "data_quality_gap": "data_collection_improvement",
    "data_readiness_insufficient": "data_collection_improvement",
}

# Severity to urgency mapping.
SEVERITY_URGENCY_MAP = {
    "severe": "immediate",
    "moderate": "short_term",
    "marginal": "medium_term",
    "none": "long_term",
    "not enough data": "short_term",
}


def match_recommendation_type(finding: dict) -> str:
    """D-29: Primary mapping from finding_type to recommendation_type.

    Args:
        finding: Finding dict with at least finding_type and optional visibility.

    Returns:
        recommendation_type string from RECOMMENDATION_TYPES.
    """
    ftype = finding.get("finding_type", "")
    visibility = finding.get("visibility", "")

    if ftype == "intersection":
        if visibility == "blocked":
            return "specialist_review"
        return "further_investigation"

    return PRIMARY_MAPPING.get(ftype, "further_investigation")


def derive_urgency(severity: str) -> str:
    """Map severity to urgency using SEVERITY_URGENCY_MAP.

    Args:
        severity: Severity string (severe, moderate, marginal, none, not enough data).

    Returns:
        Urgency string (immediate, short_term, medium_term, long_term).
    """
    return SEVERITY_URGENCY_MAP.get(severity, "medium_term")


def build_evidence_basis(finding: dict) -> str:
    """D-31: Build evidence basis string linking recommendation to finding.

    Format: "Linked to finding [finding_id]: [one-line summary]"

    For specialist_review: additionally cite the Phase 3 SAFE-08 trigger.
    For further_investigation: cite the suppression threshold.

    Args:
        finding: Finding dict with finding_id and narrative/skeleton info.

    Returns:
        Evidence basis string.
    """
    finding_id = finding.get("finding_id", "unknown")

    # Get one-line summary from skeleton_narrative or narrative_text or description
    summary = (
        finding.get("skeleton_narrative")
        or finding.get("narrative_text")
        or finding.get("description", "")
    )

    # Truncate to first sentence or 200 chars
    if summary:
        first_sentence = summary.split(".")[0].strip()
        if len(first_sentence) > 200:
            first_sentence = first_sentence[:197] + "..."
        summary = first_sentence
    else:
        summary = "no description available"

    basis = f"Linked to finding {finding_id}: {summary}"

    # For specialist_review: additionally cite Phase 3 SAFE-08 trigger
    rec_type = match_recommendation_type(finding)
    if rec_type == "specialist_review":
        basis += (
            " [Triggered by Phase 3 SAFE-08: sensitive intersection "
            "with blocked visibility]"
        )

    # For further_investigation: cite suppression threshold
    if rec_type == "further_investigation":
        basis += (
            " [Data suppressed — further investigation needed "
            "to assess this dimension]"
        )

    return basis


def build_data_collection_recommendation(finding: dict) -> dict:
    """D-21: Build a data collection improvement recommendation.

    Used when evidence_strength is 'weak' or 'absent' (D-20). Produces a distinct
    recommendation structure with fields specific to data collection improvements.

    Args:
        finding: Finding dict with dimension, indicator, completeness info.

    Returns:
        Data collection recommendation dict with D-21 required fields.
    """
    dimension = finding.get("dimension", "unknown")
    indicator = finding.get("indicator", "outcomes")
    completeness = finding.get("completeness", 0.0)

    # Determine collection method based on dimension type
    collection_methods = {
        "sex": "sex-disaggregated registration forms",
        "age": "age-verified registration with date-of-birth field",
        "disability": "Washington Group Short Set questions in survey instruments",
        "location": "geo-coded household survey with location tracking",
        "caste": "self-identification question with culturally appropriate categories",
        "ethnicity": "self-identification question with culturally appropriate categories",
    }
    suggested_method = collection_methods.get(
        dimension, "targeted data collection for this dimension"
    )

    # Determine question wording template based on dimension
    question_wording_templates = {
        "sex": (
            "What is your sex? "
            "(Male / Female / Non-binary / Prefer not to say)"
        ),
        "age": "What is your date of birth? (DD/MM/YYYY)",
        "disability": (
            "Do you have any difficulty [seeing/hearing/walking/"
            "remembering]? (No difficulty / Some difficulty / "
            "A lot of difficulty / Cannot do at all)"
        ),
        "location": "What is your current location/district/village?",
    }
    suggested_wording = question_wording_templates.get(
        dimension,
        f"Add culturally appropriate question for {dimension}",
    )

    return {
        "recommendation_id": str(uuid.uuid4()),
        "recommendation_type": "data_collection_improvement",
        "action": (
            f"Improve data collection for {dimension} to enable meaningful "
            f"{indicator} analysis in the next reporting cycle"
        ),
        "what_data_is_missing": f"{dimension} disaggregation for {indicator}",
        "current_completeness": completeness,
        "target_completeness": 0.80,
        "suggested_collection_method": suggested_method,
        "suggested_question_wording": suggested_wording,
        "responsible_role": "MEAL/M&E officer",
        "urgency": "short_term",
        "evidence_basis": build_evidence_basis(finding),
        "evidence_strength": finding.get("evidence_strength", "weak"),
        "monitoring_indicator": "disaggregation completeness score at next round",
        "monitoring_indicators": [
            f"{dimension} completeness score at next data collection round",
        ],
        "risks": [
            f"Without {dimension} data, equity analysis for this dimension"
            " remains incomplete",
            "Continued data gap may affect donor reporting compliance",
        ],
        "review_required": False,
        "specialist_review_required": False,
        "linked_finding_ids": [finding.get("finding_id", "unknown")],
    }


def build_recommendations(findings: list, context: dict) -> list:
    """Build structured recommendations from GESI analysis findings.

    D-29: Match finding types to recommendation types via PRIMARY_MAPPING.
    D-30: 1:1 default — each finding produces exactly one recommendation.
    D-20: Weak/absent evidence -> data_collection_improvement.
    D-31: Every recommendation has evidence_basis citing specific finding_id.

    Args:
        findings: List of finding dicts. Expected keys: finding_type, dimension,
            severity, evidence_strength, finding_id.
        context: Dict with programme context, sector, donor requirements.

    Returns:
        List of recommendation dicts.
    """
    recommendations = []

    for finding in findings:
        evidence_strength = finding.get("evidence_strength", "moderate")

        # D-20: Weak/absent evidence -> data_collection_improvement
        if evidence_strength in ("weak", "absent"):
            rec = build_data_collection_recommendation(finding)
            recommendations.append(rec)
            continue

        # D-29: Match recommendation type (allow model override per D-29)
        rec_type = (
            finding.get("recommendation_type_override")
            or match_recommendation_type(finding)
        )

        # D-31: Build evidence basis
        evidence_basis = build_evidence_basis(finding)

        # Derive urgency from severity
        severity = finding.get("severity", "moderate")
        urgency = derive_urgency(severity)

        # Build action text based on recommendation type
        action_templates = {
            "programme_adaptation": (
                "Review and adapt programme design to address identified "
                "{dimension} equity gaps in {indicator}"
            ),
            "data_collection_improvement": (
                "Strengthen {dimension}-disaggregated data collection "
                "for {indicator}"
            ),
            "staffing_and_capacity": (
                "Build staff capacity on {dimension}-sensitive programme "
                "delivery and monitoring"
            ),
            "partnership": (
                "Establish or strengthen partnerships with "
                "{dimension}-focused organisations to improve reach"
            ),
            "safeguarding": (
                "Review safeguarding protocols for {dimension}-related risks "
                "identified in the analysis"
            ),
            "monitoring_and_evaluation": (
                "Update M&E framework to include {dimension}-specific "
                "indicators and regular disaggregation checks"
            ),
            "further_investigation": (
                "Commission targeted further investigation into {dimension} "
                "{indicator} patterns using qualitative methods"
            ),
            "donor_reporting_caveats": (
                "Include caveats in donor reporting about limitations of "
                "{dimension} data and analysis confidence"
            ),
            "specialist_review": (
                "Engage a {dimension}-specialist reviewer to assess "
                "sensitive findings and advise on safe reporting"
            ),
        }

        template = action_templates.get(
            rec_type,
            "Investigate and address {dimension} {indicator} findings",
        )
        action = template.format(
            dimension=finding.get("dimension", "relevant"),
            indicator=finding.get("indicator", "outcomes"),
        )

        # Determine responsible role based on recommendation type
        role_map = {
            "programme_adaptation": "Programme manager",
            "data_collection_improvement": "MEAL/M&E officer",
            "staffing_and_capacity": "HR/training lead",
            "partnership": "Partnerships coordinator",
            "safeguarding": "Safeguarding focal point",
            "monitoring_and_evaluation": "MEAL/M&E officer",
            "further_investigation": "Research lead",
            "donor_reporting_caveats": "Programme manager",
            "specialist_review": "GESI specialist",
        }
        responsible_role = role_map.get(rec_type, "Programme manager")

        # Determine monitoring indicators
        monitoring_indicators = [
            f"{finding.get('dimension', 'relevant')} parity ratio "
            f"at next assessment",
        ]
        if rec_type == "data_collection_improvement":
            monitoring_indicators.append(
                "disaggregation completeness score at next round"
            )

        rec = {
            "recommendation_id": str(uuid.uuid4()),
            "recommendation_type": rec_type,
            "action": action,
            "responsible_role": responsible_role,
            "urgency": urgency,
            "evidence_basis": evidence_basis,
            "evidence_strength": evidence_strength,
            "risks": [
                f"Without {rec_type.replace('_', ' ')}, "
                f"{finding.get('dimension', 'relevant')} equity gaps "
                f"may persist",
            ],
            "monitoring_indicators": monitoring_indicators,
            "review_required": rec_type in ("safeguarding", "specialist_review"),
            "specialist_review_required": rec_type == "specialist_review",
            "linked_finding_ids": [finding.get("finding_id", "unknown")],
        }
        recommendations.append(rec)

    return recommendations


def prioritise_recommendations(recommendations: list) -> list:
    """Sort recommendations by urgency then evidence strength.

    Args:
        recommendations: List of recommendation dicts from build_recommendations().

    Returns:
        Same list sorted by urgency (immediate first) then evidence strength
        (strong before weak).
    """
    urgency_order = {
        "immediate": 0, "short_term": 1,
        "medium_term": 2, "long_term": 3,
    }
    strength_order = {
        "strong": 0, "moderate": 1, "weak": 2, "absent": 3,
    }

    return sorted(
        recommendations,
        key=lambda r: (
            urgency_order.get(r.get("urgency", "medium_term"), 99),
            strength_order.get(r.get("evidence_strength", "moderate"), 99),
        ),
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build structured recommendations from GESI analysis findings.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python recommendation_builder.py --findings gaps.json "
            "--context context.json --output recommendations.json\n"
        ),
    )
    parser.add_argument(
        "--findings", required=True,
        help="Path to findings JSON (from equity_gap.py or similar)",
    )
    parser.add_argument(
        "--context", required=True,
        help="Path to session context JSON from context_store.py",
    )
    parser.add_argument(
        "--output", default=None,
        help="Optional path to write recommendations JSON (default: stdout)",
    )
    parser.add_argument(
        "--workspace", default=None,
        help="Optional workspace path",
    )

    args = parser.parse_args()

    # Load findings
    findings_path = pathlib.Path(args.findings)
    findings = []
    if findings_path.exists():
        findings = json.loads(findings_path.read_text())

    # Load context
    context_path = pathlib.Path(args.context)
    context = {}
    if context_path.exists():
        context = json.loads(context_path.read_text())

    # Build and prioritise recommendations
    recommendations = build_recommendations(findings, context)
    prioritised = prioritise_recommendations(recommendations)

    output = json.dumps(prioritised, indent=2)

    if args.output:
        output_path = pathlib.Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(output)
        print(f"Recommendations written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

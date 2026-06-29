"""scripts/consent_checker.py — Check intake metadata for evidence of data collection consent.

Status: Phase 3 implementation.

Reviews intake context and available data documentation to assess whether
appropriate consent was obtained for sensitive categories. Flags gaps and
produces a structured consent review record for human review.
Detects identifiable-story consent gaps and forces internal_review for
missing consent per D-10.
"""

import argparse
import json
import pathlib
import re
import sys
from typing import Any


CONSENT_EVIDENCE_KEYS = [
    "consent_obtained",
    "consent_documentation_path",
    "ethics_approval",
    "data_sharing_agreement",
    "anonymisation_confirmed",
    "informed_consent",
    "verbal_consent",
    "written_consent",
    "community_consent",
    "parental_consent",
]

SENSITIVE_CATEGORIES = [
    "health_status",
    "disability",
    "sexual_orientation",
    "ethnicity",
    "religion",
    "migration_status",
    "political_opinion",
    "criminal_record",
    "gbv_survivor",
    "hiv_status",
    "caste",
    "tribe",
]

# Identifiable story evidence patterns — column names or narrative markers
# that suggest an individual can be identified from the evidence
IDENTIFIABLE_STORY_PATTERNS = [
    re.compile(r"(name|full_name|participant_name|first_name|last_name|surname)", re.IGNORECASE),
    re.compile(r"(photo|photograph|picture|face_image|portrait)", re.IGNORECASE),
    re.compile(r"(case_study|narrative|story|testimonial|quote|direct_quote)", re.IGNORECASE),
    re.compile(r"(household_gps|gps_lat|gps_long|exact_location|village_exact)", re.IGNORECASE),
    re.compile(r"(national_id|id_number|passport|biometric)", re.IGNORECASE),
]


def _has_consent_evidence(intake_context: dict, _depth: int = 0) -> tuple[bool, list[str]]:
    """Check if the intake context has consent-related fields with positive values.

    Args:
        intake_context: Dict to scan for consent evidence.
        _depth: Internal recursion depth guard (max 1 level).

    Returns:
        Tuple of (has_consent: bool, evidence_found: list[str]).
    """
    if _depth > 1:
        return False, []

    evidence_found = []
    has_consent = False

    for key in CONSENT_EVIDENCE_KEYS:
        value = intake_context.get(key)
        if value is not None and value is not False and value != "":
            evidence_found.append(key)
            # Check for positive consent indicators
            if isinstance(value, bool) and value is True:
                has_consent = True
            elif isinstance(value, str) and value.lower() in ("yes", "true", "granted", "obtained"):
                has_consent = True

    # Also check nested intake fields (Phase 2 intake schema structure)
    # Check nested intake fields (Phase 2 intake schema structure), max 1 level deep
    if not has_consent:
        for section_key in ("consent", "ethics", "safeguarding"):
            section = intake_context.get(section_key)
            if isinstance(section, dict) and section is not intake_context:
                section_ok, section_evidence = _has_consent_evidence(section, _depth=_depth + 1)
                if section_ok:
                    has_consent = True
                evidence_found.extend(section_evidence)

    return has_consent, evidence_found


def _detect_identifiable_stories(pii_scan_result: dict) -> list[dict]:
    """Detect evidence of identifiable stories in the PII scan result.

    Uses pii_findings to determine if there are columns or data that,
    combined with narrative content, could identify individuals.
    """
    identifiable_findings = []
    pii_findings = pii_scan_result.get("pii_findings", [])

    for finding in pii_findings:
        field = finding.get("field", "")
        pii_type = finding.get("pii_type", "")
        for pattern in IDENTIFIABLE_STORY_PATTERNS:
            if pattern.search(field):
                identifiable_findings.append({
                    "field": field,
                    "pii_type": pii_type,
                    "risk": "identifiable_story_risk",
                    "story_type": "named_individual",
                })
                break

    # Also check sensitive_fields
    sensitive_fields = pii_scan_result.get("sensitive_fields", [])
    for sf in sensitive_fields:
        for pattern in IDENTIFIABLE_STORY_PATTERNS:
            if pattern.search(sf):
                identifiable_findings.append({
                    "field": sf,
                    "pii_type": "sensitive",
                    "risk": "identifiable_story_risk",
                    "story_type": "named_individual",
                })
                break

    return identifiable_findings


def _check_context_for_sensitive_categories(intake_context: dict) -> list[str]:
    """Check intake context for mentions of sensitive categories."""
    triggered = []
    for category in SENSITIVE_CATEGORIES:
        # Check top-level keys
        if category in intake_context:
            triggered.append(category)
        # Check nested sections
        for section_key in ("purpose", "context", "scope", "data_types", "sensitive_data"):
            section = intake_context.get(section_key, {})
            if isinstance(section, dict) and category in section:
                triggered.append(category)
            elif isinstance(section, str) and category.lower() in section.lower():
                triggered.append(category)

    return triggered


def check_consent(
    intake_context: dict,
    pii_scan_result: dict,
    workspace_path: str | None = None,
) -> dict:
    """Check consent evidence for sensitive data categories present in the data.

    Args:
        intake_context: Dict from context_store.load_context() containing intake answers.
        pii_scan_result: Dict from pii_scan.scan_file() or scan_dataframe().
        workspace_path: Optional workspace path for logging consent check results.

    Returns:
        Dict with keys:
            consent_status (str): one of "adequate", "gap_flagged", "hard_stop",
            consent_gaps (list of dicts with category, gap_type, required_action),
            consent_evidence_found (list),
            human_review_required (bool),
            specialist_review_required (bool),
            identifiable_stories_found (list).
    """
    consent_gaps: list[dict] = []
    human_review_required = False
    specialist_review_required = False

    # Check consent evidence in intake context
    has_consent, evidence_found = _has_consent_evidence(intake_context)

    # Check for identifiable stories
    identifiable_stories = _detect_identifiable_stories(pii_scan_result)

    # Check intake context for sensitive category mentions
    triggered_categories = _check_context_for_sensitive_categories(intake_context)

    # Check pii_scan_result for sensitive fields
    pii_sensitive_fields = pii_scan_result.get("sensitive_fields", [])
    for sf in pii_sensitive_fields:
        if sf not in triggered_categories:
            triggered_categories.append(sf)

    # Determine status
    # If identifiable stories exist AND no consent evidence → consent gap
    if identifiable_stories and not has_consent:
        consent_gaps.append({
            "category": "identifiable_story",
            "gap_type": "missing_consent_for_identifiable_story",
            "required_action": (
                "Obtain informed consent from individuals whose stories "
                "can be identified, or anonymise the evidence to remove "
                "identifiable details."
            ),
        })
        human_review_required = True
        specialist_review_required = True

    # If sensitive categories present without consent evidence → flagged
    if triggered_categories and not has_consent:
        for cat in triggered_categories:
            consent_gaps.append({
                "category": cat,
                "gap_type": "missing_consent_for_sensitive_data",
                "required_action": (
                    f"Review whether informed consent covers sharing "
                    f"of '{cat}' data for the intended outputs. "
                    f"Obtain additional consent if needed."
                ),
            })
        human_review_required = True

    # GBV or child protection context triggers specialist review
    gbv_triggers = ["gbv_survivor", "gbv", "gender_based_violence", "child_protection",
                     "child_safeguarding", "violence", "abuse", "exploitation"]
    for trigger in gbv_triggers:
        if trigger in triggered_categories:
            specialist_review_required = True
            break
        # Check intake context text for GBV references
        for val in intake_context.values():
            if isinstance(val, str) and trigger in val.lower():
                specialist_review_required = True
                break

    # Determine final consent status
    if identifiable_stories and not has_consent:
        consent_status = "hard_stop"
    elif consent_gaps and not has_consent:
        consent_status = "gap_flagged"
    elif has_consent:
        consent_status = "adequate"
    else:
        consent_status = "gap_flagged"

    return {
        "consent_status": consent_status,
        "consent_gaps": consent_gaps,
        "consent_evidence_found": evidence_found,
        "human_review_required": human_review_required,
        "specialist_review_required": specialist_review_required,
        "identifiable_stories_found": identifiable_stories,
        "sensitive_categories_detected": triggered_categories,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check intake metadata for evidence of data collection consent.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python consent_checker.py --context context.json --pii-scan pii_result.json\n"
            "  python consent_checker.py --context context.json --pii-scan pii_result.json "
            "--workspace /ws --output consent_check.json\n"
        ),
    )
    parser.add_argument("--context", required=True,
                        help="Path to intake context JSON file")
    parser.add_argument("--pii-scan", required=True, dest="pii_scan",
                        help="Path to PII scan result JSON file")
    parser.add_argument("--workspace", default=None,
                        help="Optional workspace path for logging results")
    parser.add_argument("--output", default=None,
                        help="Optional path to write consent check JSON (default: stdout)")

    args = parser.parse_args()

    # Load input files
    with open(args.context, "r") as fh:
        intake_context = json.load(fh)
    with open(args.pii_scan, "r") as fh:
        pii_scan_result = json.load(fh)

    result = check_consent(intake_context, pii_scan_result, workspace_path=args.workspace)
    output = json.dumps(result, indent=2)
    if args.output:
        pathlib.Path(args.output).write_text(output)
        print(f"Consent check written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

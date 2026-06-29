"""scripts/narrative_claim_checker.py — Check narrative claims against evidence for safety and accuracy.

Status: Phase 5 implementation complete.

Reviews qualitative and narrative claims (from report drafts or context notes) against
available evidence references. Flags unsafe claims (unsupported causation, stigmatising
language, over-generalisation) and suggests safer alternatives.

Implements D-12 (two-layer defence — post-hoc scan), D-13 (flag -> safer alternative),
D-14 (six unsafe pattern categories), D-15 (numeric verification against source data).
"""

import argparse
import json
import pathlib
import re
import sys
from typing import Any


UNSAFE_CLAIM_PATTERNS = {
    "unsupported_causation": {
        "keywords": [
            "caused by", "because of", "resulted in", "led to", "due to",
            "driven by",
        ],
        "regex": [
            r"\b(caused|causes|causing)\b",
            r"\b(caused|causes|causing)\b.+\b(by|the)\b",
        ],
        "safe_alternative_template": "data suggests a pattern consistent with {indicator}"
    },
    "stigmatising_language": {
        "keywords": [
            "the disabled", "the poor", "the vulnerable",
            "victim", "sufferer", "handicapped",
        ],
        "regex": [],
        "safe_alternative_template": (
            "persons with disabilities / households experiencing poverty / "
            "individuals in vulnerable situations"
        )
    },
    "over_generalisation": {
        "keywords": [
            "fully inclusive", "fully included", "no one left behind",
            "women were empowered",
            "persons with disabilities benefited equally",
            "the project eliminated barriers",
            "completely resolved", "entirely successful",
        ],
        "regex": [
            r"\b(fully|completely|entirely|totally|absolutely)\b.+\b"
            r"(inclusive|included|eliminated|resolved|addressed|solved)\b"
        ],
        "safe_alternative_template": (
            "data indicates progress toward {indicator}, though gaps remain "
            "and further assessment is needed"
        )
    },
    "removes_agency": {
        "keywords": [
            "were given", "were provided", "received support",
        ],
        "regex": [
            r"\b(beneficiaries|participants|women|men|girls|boys)\b.+\b"
            r"(were given|were provided|received support)\b"
        ],
        "safe_alternative_template": (
            "{group} accessed {service} through {mechanism}, indicating "
            "active participation in the programme"
        )
    },
    "blames_community": {
        "keywords": [
            "community failed", "cultural barriers", "traditional practices prevented",
            "community resisted", "local customs hindered",
        ],
        "regex": [],
        "safe_alternative_template": (
            "systemic factors, including limited access to {service} and "
            "structural constraints, contributed to the observed pattern"
        )
    },
    "false_precision": {
        "keywords": [],
        "regex": [r"\d+\.\d{3,}%"],
        "safe_alternative_template": "approximately {percentage}%"
    },
}


def _scan_unsafe_patterns(text: str, patterns_dict: dict) -> list:
    """Scan text against all unsafe pattern categories.

    For each category, checks keywords (case-insensitive substring) and regex patterns.
    Records each match with flag_type, flagged_text, matching_rule, and suggested_replacement.

    Args:
        text: The claim text to scan.
        patterns_dict: UNSAFE_CLAIM_PATTERNS dict.

    Returns:
        List of flag dicts with: flag_type, flagged_text, matching_rule, suggested_replacement.
    """
    flags = []
    text_lower = text.lower()

    for category, pattern in patterns_dict.items():
        safe_template = pattern.get("safe_alternative_template", "")

        # Check keywords (case-insensitive substring)
        for keyword in pattern.get("keywords", []):
            if keyword.lower() in text_lower:
                flags.append({
                    "flag_type": category,
                    "flagged_text": keyword,
                    "matching_rule": f"keyword_match:{keyword}",
                    "suggested_replacement": safe_template,
                })

        # Check regex patterns
        for regex_pattern in pattern.get("regex", []):
            try:
                compiled = re.compile(regex_pattern, re.IGNORECASE)
                for match in compiled.finditer(text):
                    flagged_text = match.group(0)
                    # Avoid duplicates if keyword match already caught this
                    if not any(
                        f["flag_type"] == category
                        and f["flagged_text"] == flagged_text
                        for f in flags
                    ):
                        flags.append({
                            "flag_type": category,
                            "flagged_text": flagged_text,
                            "matching_rule": f"regex_match:{regex_pattern}",
                            "suggested_replacement": safe_template,
                        })
            except re.error:
                # Skip invalid regex patterns
                continue

    return flags


def _verify_numerics(claim_text: str, skeleton_data: dict) -> list:
    """Cross-reference numeric values in claim text against skeleton data (D-15).

    Extracts all percentage values from the claim text and checks them against
    the expected value in skeleton_data. Any mismatch is flagged as
    unsupported_numeric_claim.

    Args:
        claim_text: The claim text to verify.
        skeleton_data: Dict from skeleton_narrative with known correct values.

    Returns:
        List of flag dicts for numeric mismatches.
    """
    flags = []

    if not skeleton_data:
        return flags

    # Extract percentage values from claim text
    pct_matches = re.findall(r"(\d+(?:\.\d+)?)%", claim_text)

    # Check against known percentage values in skeleton_data
    expected_pct = skeleton_data.get("percentage")
    if expected_pct is not None and pct_matches:
        for pct_str in pct_matches:
            stated_value = float(pct_str)
            if abs(stated_value - expected_pct) > 0.5:
                flags.append({
                    "flag_type": "unsupported_numeric_claim",
                    "flagged_text": f"{pct_str}%",
                    "matching_rule": (
                        f"numeric_mismatch:stated={pct_str}%,"
                        f"expected={expected_pct}%"
                    ),
                    "suggested_replacement": f"approximately {expected_pct}%",
                })

    return flags


def _generate_safer_alternative(flags: list, skeleton_data: dict) -> str | None:
    """Generate safer alternative text from templates (D-13).

    For each flag, looks up the safe_alternative_template from UNSAFE_CLAIM_PATTERNS
    and substitutes actual values from skeleton_data into templates.

    Args:
        flags: List of flag dicts from _scan_unsafe_patterns or _verify_numerics.
        skeleton_data: Dict with known correct values for template substitution.

    Returns:
        Safer alternative text string, or None if no flags.
    """
    if not flags:
        return None

    # Collect unique safe alternatives
    alternatives = []
    seen = set()

    for flag in flags:
        replacement = flag.get("suggested_replacement", "")
        if replacement and replacement not in seen:
            seen.add(replacement)
            # Try to substitute template variables from skeleton_data
            if skeleton_data:
                try:
                    replacement = replacement.format(**skeleton_data)
                except (KeyError, ValueError):
                    pass
            alternatives.append(replacement)

    if not alternatives:
        return None

    return " ".join(alternatives)


_EVIDENCE_STRENGTH_ORDER = {
    "strong": 3, "moderate": 2, "weak": 1, "absent": 0,
}


def _derive_evidence_strength(evidence_refs: list) -> str:
    """Derive evidence_strength from evidence references.

    Takes the strongest evidence across all refs (script can only downgrade).

    Args:
        evidence_refs: List of evidence reference dicts.

    Returns:
        One of: "strong", "moderate", "weak", "absent".
    """
    if not evidence_refs:
        return "absent"
    strengths = [
        r.get("strength", "moderate")
        for r in evidence_refs
        if isinstance(r, dict)
    ]
    if not strengths:
        return "absent"
    return max(strengths, key=lambda s: _EVIDENCE_STRENGTH_ORDER.get(s, 0))


def check_claim(claim_text: str, evidence_refs: list, skeleton_data: dict = None) -> dict:
    """Check a narrative claim for safety and evidential support.

    D-14: regex + keyword scanning against six unsafe pattern categories.
    D-15: cross-reference numeric claims against source skeleton data.
    D-13: generate safer alternative text for flagged claims.

    Args:
        claim_text: The narrative claim string to evaluate.
        evidence_refs: List of evidence reference dicts, each with keys:
            source, type, strength, caveats.
        skeleton_data: Optional dict with known correct values from the
            source skeleton narrative for numeric verification (D-15).

    Returns:
        Dict with keys:
            status (str): "safe" or "unsafe",
            safer_alternative (str or None): safer version of the claim,
            flags (list of dicts with flag_type, flagged_text, matching_rule,
                   suggested_replacement),
            evidence_strength (str): one of "strong", "moderate", "weak", "absent",
            caveats_required (list of caveat strings),
            human_review_required (bool).
    """
    flags = []

    # Step 1: Scan for unsafe patterns (D-14)
    pattern_flags = _scan_unsafe_patterns(claim_text, UNSAFE_CLAIM_PATTERNS)
    flags.extend(pattern_flags)

    # Step 2: Verify numerics if skeleton_data provided (D-15)
    if skeleton_data:
        numeric_flags = _verify_numerics(claim_text, skeleton_data)
        flags.extend(numeric_flags)

    # Step 3: Determine evidence_strength from evidence_refs
    evidence_strength = _derive_evidence_strength(evidence_refs)

    # Step 4: Determine status
    status = "unsafe" if flags else "safe"

    # Step 5: Generate safer alternative (D-13)
    safer_alternative = (
        _generate_safer_alternative(flags, skeleton_data)
        if flags else None
    )

    # Step 6: Determine human_review_required
    human_review_required = (
        evidence_strength in ("weak", "absent") or len(flags) >= 2
    )

    # Step 7: Build caveats
    caveats_required = []
    if evidence_strength in ("weak", "absent"):
        caveats_required.append(
            f"evidence strength is '{evidence_strength}' — "
            "findings should be interpreted with caution"
        )
    if len(flags) >= 2:
        caveats_required.append(
            "multiple unsafe patterns detected — human review recommended"
        )

    return {
        "status": status,
        "safer_alternative": safer_alternative,
        "flags": flags,
        "evidence_strength": evidence_strength,
        "caveats_required": caveats_required,
        "human_review_required": human_review_required,
    }


def check_claims_batch(claims: list, evidence_refs: list, skeleton_data_list: list = None) -> list:
    """Check a list of narrative claims in batch.

    Args:
        claims: List of claim text strings to check.
        evidence_refs: Evidence references to check against (shared across claims).
        skeleton_data_list: Optional list of skeleton_data dicts, one per claim.
            Must be same length as claims if provided.

    Returns:
        List of check_claim() result dicts, one per claim.
    """
    results = []
    for i, claim in enumerate(claims):
        skel = (
            skeleton_data_list[i]
            if skeleton_data_list and i < len(skeleton_data_list)
            else None
        )
        result = check_claim(claim, evidence_refs, skeleton_data=skel)
        results.append(result)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check narrative claims against evidence for safety and accuracy.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python narrative_claim_checker.py --claim 'Women participated less.' "
            "--evidence evidence.json\n"
            "  python narrative_claim_checker.py --input claims.json "
            "--evidence evidence.json --output checked_claims.json\n"
        ),
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--claim", help="Single narrative claim text to check")
    group.add_argument("--input", help="Path to JSON file containing list of claim strings")
    parser.add_argument("--evidence", default=None,
                        help="Path to evidence references JSON file")
    parser.add_argument("--workspace", default=None,
                        help="Optional workspace path")
    parser.add_argument("--output", default=None,
                        help="Optional path to write check results JSON (default: stdout)")

    args = parser.parse_args()

    evidence_refs = []
    if args.evidence:
        ev_path = pathlib.Path(args.evidence)
        if ev_path.exists():
            evidence_refs = json.loads(ev_path.read_text())

    if args.claim:
        result = check_claim(args.claim, evidence_refs)
        output = json.dumps(result, indent=2)
    elif args.input:
        inp_path = pathlib.Path(args.input)
        if inp_path.exists():
            raw = json.loads(inp_path.read_text())
            if isinstance(raw, list):
                results = check_claims_batch(raw, evidence_refs)
            else:
                results = check_claims_batch([raw], evidence_refs)
            output = json.dumps(results, indent=2)
        else:
            output = json.dumps({"error": "input file not found"}, indent=2)

    if args.output:
        out_path = pathlib.Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output)
        print(f"Claim check results written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

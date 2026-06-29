"""scripts/indicator_mapper.py — Map standard GESI fields to indicator taxonomy entries.

Phase 3 implementation per D-26:
- Loads the eight indicator-library fragments for generic-type matching.
- Maps fields to generic indicator types: count, access, completion, retention,
  outcome, satisfaction, leadership, reach, participation.
- Emits MAP-07 flags: unclear_denominator, uncalculable_indicator,
  missing_data_dictionary_context, donor_alignment_uncertain.
- Never fabricates denominators, donor requirements, or standards per MAP-08.
- build_indicator_plan() creates a calculation plan from available fields and
  data_profile metadata only, surfacing uncertainty flags.
"""

import argparse
import datetime
import json
import pathlib
import re
import sys
import uuid
from typing import Any

import yaml


DEFAULT_LOOKUP_PATH = "references/indicator-library/"

# Generic indicator types per MAP-06
GENERIC_TYPES = {
    "count",
    "access",
    "completion",
    "retention",
    "outcome",
    "satisfaction",
    "leadership",
}

# Keywords that help match fields to indicator types
_TYPE_KEYWORDS = {
    "count": ["count", "total", "number", "headcount", "enrolled", "participant", "beneficiary"],
    "access": ["access", "barrier", "reachable", "availability", "enabled", "attended", "served"],
    "completion": ["complete", "completion", "graduated", "finished", "dropout", "retained"],
    "retention": ["retention", "retained", "continuing", "ongoing", "remained"],
    "outcome": ["outcome", "result", "change", "impact", "improvement", "score", "endline"],
    "satisfaction": ["satisfied", "satisfaction", "feedback", "rating", "happy"],
    "leadership": ["leader", "committee", "decision", "governance", "board", "chair"],
}

# Indicator-library fragments that are loaded at runtime
_INDICATOR_FRAGMENTS: list[dict] = []


def _load_indicator_library(lookup_path: str | None = None) -> list[dict]:
    """Load indicator library fragments from the references directory.

    Each fragment is a Markdown file with YAML frontmatter. Returns a list of
    parsed frontmatter dicts with file stem as id_hint.
    """
    global _INDICATOR_FRAGMENTS
    if _INDICATOR_FRAGMENTS:
        return _INDICATOR_FRAGMENTS

    _INDICATOR_FRAGMENTS = []

    # Determine the library directory path
    base = pathlib.Path(lookup_path) if lookup_path else pathlib.Path(".")
    script_dir = pathlib.Path(__file__).parent.resolve()
    repo_root = script_dir.parent

    candidates = [
        base,
        repo_root / "references/indicator-library",
        pathlib.Path.cwd() / "references/indicator-library",
    ]

    lib_dir = None
    for c in candidates:
        if c.is_dir() and list(c.glob("*.md")):
            lib_dir = c
            break

    if lib_dir is None:
        return _INDICATOR_FRAGMENTS

    for md_file in sorted(lib_dir.glob("*.md")):
        if md_file.name == ".gitkeep":
            continue
        try:
            content = md_file.read_text(encoding="utf-8")
            # Parse YAML frontmatter (--- delimited)
            frontmatter = _parse_frontmatter(content)
            if frontmatter:
                frontmatter["_file"] = str(md_file)
                frontmatter["_stem"] = md_file.stem
                # Extract generic_type from the id or title
                type_hint = _infer_generic_type_from_fragment(frontmatter)
                if type_hint:
                    frontmatter["_generic_type"] = type_hint
                _INDICATOR_FRAGMENTS.append(frontmatter)
        except (OSError, yaml.YAMLError):
            continue

    return _INDICATOR_FRAGMENTS


def _parse_frontmatter(content: str) -> dict:
    """Parse YAML frontmatter from a Markdown file content."""
    content = content.strip()
    if not content.startswith("---"):
        return {}
    # Find the second --- delimiter
    second_delim = content.find("---", 3)
    if second_delim == -1:
        return {}
    yaml_block = content[3:second_delim].strip()
    try:
        return yaml.safe_load(yaml_block) or {}
    except yaml.YAMLError:
        return {}


def _infer_generic_type_from_fragment(frontmatter: dict) -> str | None:
    """Infer a generic indicator type from a fragment's id or title."""
    frag_id = str(frontmatter.get("id", ""))
    title = str(frontmatter.get("title", ""))

    # Check id pattern like KB-IND-ACCESS, KB-IND-REACH, etc.
    id_lower = frag_id.lower()
    for gtype in GENERIC_TYPES:
        gtype_norm = gtype.replace("_", "")
        # Check if the type is embedded in the id
        if gtype_norm in id_lower.replace("-", "").replace("_", ""):
            return gtype

    # Check title
    title_lower = title.lower()
    for gtype in GENERIC_TYPES:
        if gtype.replace("_", " ") in title_lower:
            return gtype

    return None


def _normalise_name(name: str) -> str:
    """Normalise a field name for matching."""
    name = name.lower().strip()
    name = re.sub(r"[_\-/\s]+", " ", name)
    name = re.sub(r"\s+", " ", name).strip()
    return name


def _detect_generic_type(field: str, fragments: list[dict]) -> str | None:
    """Detect the generic indicator type for a field name using keywords and fragments."""
    normalised = _normalise_name(field)

    # Check against type keywords
    scores: dict[str, float] = {}
    for gtype, keywords in _TYPE_KEYWORDS.items():
        score = 0.0
        for kw in keywords:
            kw_norm = _normalise_name(kw)
            if normalised == kw_norm:
                score = 1.0
                break
            if kw_norm in normalised:
                score = max(score, 0.8)
            # Check if any keyword token is in the field tokens
            field_tokens = set(normalised.split())
            kw_tokens = set(kw_norm.split())
            if field_tokens & kw_tokens:
                intersection = field_tokens & kw_tokens
                score = max(score, 0.6 + (len(intersection) * 0.1))
        if score > 0.0:
            scores[gtype] = max(scores.get(gtype, 0.0), score)

    if scores:
        return max(scores, key=scores.get)

    # Check against fragment dimensions
    for frag in fragments:
        applies_to = frag.get("applies_to", {})
        if isinstance(applies_to, dict):
            dimensions = applies_to.get("dimensions", [])
        else:
            dimensions = applies_to if isinstance(applies_to, list) else []
        for dim in dimensions:
            dim_norm = _normalise_name(str(dim))
            if normalised == dim_norm or dim_norm in normalised:
                gtype = frag.get("_generic_type")
                if gtype:
                    return gtype

    return None


def map_indicators(fields: list, lookup_path: str | None = None) -> dict:
    """Map standard GESI field names to indicator taxonomy entries.

    Args:
        fields: List of field name strings.
        lookup_path: Optional path to the indicator library directory.

    Returns:
        Dict matching the indicator_mapping.schema.json structure with:
            session_id, created_at, indicators (list of indicator dicts),
            unmapped_fields (list), human_questions (list).
    """
    # Load indicator library fragments
    fragments = _load_indicator_library(lookup_path)

    session_id = str(uuid.uuid4())
    created_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    indicators = []
    unmapped_fields = []
    human_questions = []

    # Track which flags are raised globally
    has_denominator_field = False
    has_data_dictionary = False
    has_donor_reference = False

    # Check fields for denominator-capable fields
    denominator_keywords = ["total", "denominator", "population", "all", "enrolled", "registered"]
    data_dictionary_keywords = ["data_dictionary", "codebook", "variable_def"]
    donor_keywords = ["donor", "framework", "standard", "reporting_req"]

    for field in fields:
        normalised = _normalise_name(field)

        # Check for special fields
        for dk in denominator_keywords:
            if dk in normalised:
                has_denominator_field = True
                break
        for dk in data_dictionary_keywords:
            if dk in normalised:
                has_data_dictionary = True
                break
        for dk in donor_keywords:
            if dk in normalised:
                has_donor_reference = True
                break

        # Detect generic type
        gtype = _detect_generic_type(field, fragments)

        if gtype:
            # Determine calculation method
            calc_method = _infer_calculation_method(gtype)

            entry = {
                "user_indicator": field,
                "generic_type": gtype,
                "calculation_method": calc_method,
                "denominator_source": "",
                "flags": {
                    "unclear_denominator": False,
                    "uncalculable_indicator": False,
                    "missing_data_dictionary_context": False,
                    "donor_alignment_uncertain": False,
                },
                "confidence_score": 0.8 if fragments else 0.5,
            }

            # Set MAP-07 flags per D-26
            if not has_denominator_field and gtype in ("count", "access", "completion", "retention", "outcome"):
                entry["flags"]["unclear_denominator"] = True

            if gtype == "outcome" and "score" not in normalised and "change" not in normalised:
                entry["flags"]["uncalculable_indicator"] = True

            if not has_data_dictionary:
                entry["flags"]["missing_data_dictionary_context"] = True

            if not has_donor_reference:
                entry["flags"]["donor_alignment_uncertain"] = True

            # Generate human questions for any raised flags
            for flag_name, flag_value in entry["flags"].items():
                if flag_value:
                    question = (
                        f"Indicator mapping flag: {flag_name} for field '{field}' "
                        f"(generic_type: {gtype}). Per D-26, this requires user review."
                    )
                    human_questions.append(question)

            indicators.append(entry)
        else:
            unmapped_fields.append(field)

    result = {
        "session_id": session_id,
        "created_at": created_at,
        "indicators": indicators,
        "unmapped_fields": unmapped_fields,
        "human_questions": human_questions,
    }

    return result


def _infer_calculation_method(generic_type: str) -> str:
    """Infer a reasonable calculation method for a generic indicator type.

    Never fabricates specific formulas — uses generic descriptions per D-26.
    """
    methods = {
        "count": "Count of unique individuals in the specified category",
        "access": "Percentage of target group who can access the service: (accessed / target_population) × 100",
        "completion": "Completion rate: (completed / enrolled) × 100",
        "retention": "Retention rate: (retained / enrolled) × 100",
        "outcome": "Change score or attainment rate: (achieved / eligible) × 100",
        "satisfaction": "Satisfaction rate or mean score: (satisfied / responded) × 100",
        "leadership": "Proportion of leadership roles held: (members / total_positions) × 100",
    }
    return methods.get(generic_type, "Calculation method not determined — requires user input")


def build_indicator_plan(indicator_mapping: dict, data_profile: dict) -> dict:
    """Build a calculation plan from confirmed indicator mappings and data profile.

    Args:
        indicator_mapping: Dict from map_indicators() with confirmed mappings.
        data_profile: Dict from data_profile.profile_dataframe() for available columns.

    Returns:
        Dict with keys:
            calculable_indicators (list), blocked_indicators (list with blocking_reason),
            data_gaps (list), plan_warnings (list).
    """
    indicators = indicator_mapping.get("indicators", [])
    field_names = data_profile.get("field_names", [])
    row_count = data_profile.get("row_count", 0)

    calculable_indicators = []
    blocked_indicators = []
    data_gaps = []
    plan_warnings = []

    for ind in indicators:
        generic_type = ind.get("generic_type", "unknown")
        flags = ind.get("flags", {})
        user_indicator = ind.get("user_indicator", "unknown")

        # Check for blocking flags
        blocking_reasons = []
        if flags.get("uncalculable_indicator"):
            blocking_reasons.append(f"Missing data fields required for {generic_type} calculation")
        if flags.get("unclear_denominator"):
            blocking_reasons.append("No denominator field detected — calculation requires explicit denominator")

        if blocking_reasons:
            blocked_indicators.append({
                "user_indicator": user_indicator,
                "generic_type": generic_type,
                "blocking_reason": "; ".join(blocking_reasons),
                "flags": flags,
            })
            data_gaps.append({
                "field": user_indicator,
                "gap_type": "calculation_blocked",
                "reason": "; ".join(blocking_reasons),
            })
        else:
            # Check if required fields exist in data_profile
            is_calculable = user_indicator in field_names or generic_type in [
                f.split("_")[0] for f in field_names if f
            ]
            if is_calculable:
                calculable_indicators.append({
                    "user_indicator": user_indicator,
                    "generic_type": generic_type,
                    "row_count": row_count,
                    "calculation_method": ind.get("calculation_method", ""),
                    "denominator_source": ind.get("denominator_source", ""),
                    "flags": flags,
                })
            else:
                blocked_indicators.append({
                    "user_indicator": user_indicator,
                    "generic_type": generic_type,
                    "blocking_reason": f"Field '{user_indicator}' not found in data profile columns",
                    "flags": flags,
                })

    # Check for cross-cutting data gaps
    if row_count == 0:
        plan_warnings.append("Data profile reports zero rows — indicators will produce empty results")

    # Generate warnings for missing metadata
    if not data_profile.get("has_data_dictionary", True):
        plan_warnings.append("No data dictionary available — indicator definitions cannot be confirmed per MAP-07")

    result = {
        "session_id": str(uuid.uuid4()),
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "calculable_indicators": calculable_indicators,
        "blocked_indicators": blocked_indicators,
        "data_gaps": data_gaps,
        "plan_warnings": plan_warnings,
    }

    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Map standard GESI fields to indicator taxonomy entries.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python indicator_mapper.py --fields sex age disability_status\n"
            "  python indicator_mapper.py --input field_mapping.json "
            "--output indicator_map.json\n"
        ),
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--fields", nargs="+", help="Standard GESI field names to map")
    group.add_argument("--input", help="Path to field mapping JSON from field_mapper.py")
    parser.add_argument("--lookup", default=None,
                        help=f"Path to indicator library directory (default: {DEFAULT_LOOKUP_PATH})")
    parser.add_argument("--workspace", default=None,
                        help="Optional workspace path")
    parser.add_argument("--output", default=None,
                        help="Optional path to write indicator map JSON (default: stdout)")

    args = parser.parse_args()

    fields = args.fields if args.fields else []
    if args.input:
        with open(args.input) as f:
            input_data = json.load(f)
            if isinstance(input_data, dict):
                # From field_mapper.py output — use mapped fields
                mappings = input_data.get("mappings", [])
                fields = [m.get("original_field_name", m.get("standard_concept", "")) for m in mappings]
                fields = [f for f in fields if f]
            elif isinstance(input_data, list):
                fields = input_data

    result = map_indicators(fields, lookup_path=args.lookup)
    output = json.dumps(result, indent=2)
    if args.output:
        pathlib.Path(args.output).write_text(output)
        print(f"Indicator map written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

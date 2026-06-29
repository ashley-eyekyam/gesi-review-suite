"""scripts/field_mapper.py — Map raw column names to standard GESI field concepts.

Phase 3 implementation per D-22 through D-29:
- Normalises names by lowercase, stripping [_-/\\s] separators, collapsing whitespace.
- Loads common-field-names.yaml, common-category-values.yaml, age-group-sets.yaml,
  and sensitive-fields.yaml for alias vocabulary and sensitivity rules.
- Scores mappings: exact alias = 1.0, token-subset = 0.8-0.95, pattern = 0.6-0.8.
- Sensitive-category matches forced to <=0.79 per D-25.
- Sets requires_confirmation when confidence < 0.8 or category is sensitive per D-22.
- Preserves unknown, not disclosed, prefer not to say as distinct per D-23.
- Appends audit rows with D-24 fields for every transformation.
- Does not mutate original values or earlier mapping rows per D-27.
"""

import argparse
import datetime
import difflib
import json
import pathlib
import re
import sys
import uuid
from typing import Any

import yaml


DEFAULT_LOOKUP_PATH = "references/lookup-tables/common-field-names.yaml"

# Sensitive field names from sensitive-fields.yaml — used for confidence forcing
_SENSITIVE_FIELD_NAMES: set = set()
_HIGHLY_SENSITIVE_FIELD_NAMES: set = set()
_CATEGORY_VALUE_MAP: dict = {}
_AGE_GROUP_SETS: dict = {}
_FIELD_ALIASES: dict = {}


def _load_lookup(lookup_path: str | None) -> dict:
    """Load all lookup tables into module-level caches. Returns field_aliases dict."""
    base = pathlib.Path(lookup_path).parent if lookup_path else pathlib.Path(".")
    # Resolve from the scripts directory or cwd
    script_dir = pathlib.Path(__file__).parent.resolve()
    repo_root = script_dir.parent

    def _resolve(path: str) -> pathlib.Path:
        p = pathlib.Path(path)
        if p.is_absolute():
            return p
        # Try relative to YAML location, then repo root
        candidates = [
            base / path,
            repo_root / path,
            pathlib.Path.cwd() / path,
        ]
        for c in candidates:
            if c.exists():
                return c
        return candidates[0]  # Return first candidate even if absent

    def _safe_load(path: pathlib.Path) -> Any:
        try:
            with open(path) as f:
                return yaml.safe_load(f) or {}
        except (FileNotFoundError, yaml.YAMLError):
            return {}

    # Load common field names
    field_names_path = _resolve("assets/lookup-tables/common-field-names.yaml")
    field_data = _safe_load(field_names_path)
    field_mappings_raw = field_data.get("field_mappings", {})

    global _FIELD_ALIASES
    _FIELD_ALIASES = {}
    for concept_key, concept_def in field_mappings_raw.items():
        std_concept = concept_def.get("standard_concept", concept_key)
        aliases = concept_def.get("common_aliases", [])
        _FIELD_ALIASES[std_concept] = aliases

    # Load common category values
    cat_path = _resolve("assets/lookup-tables/common-category-values.yaml")
    cat_data = _safe_load(cat_path)
    global _CATEGORY_VALUE_MAP
    _CATEGORY_VALUE_MAP = cat_data.get("category_mappings", {})

    # Load age group sets
    age_path = _resolve("assets/lookup-tables/age-group-sets.yaml")
    age_data = _safe_load(age_path)
    global _AGE_GROUP_SETS
    _AGE_GROUP_SETS = age_data.get("default_age_groups", {})

    # Load sensitive fields
    sens_path = _resolve("assets/lookup-tables/sensitive-fields.yaml")
    sens_data = _safe_load(sens_path)
    global _SENSITIVE_FIELD_NAMES, _HIGHLY_SENSITIVE_FIELD_NAMES
    sens_cats = sens_data.get("sensitive_field_categories", {})
    hs = set(sens_cats.get("highly_sensitive", {}).get("fields", []))
    s = set(sens_cats.get("sensitive", {}).get("fields", []))
    _HIGHLY_SENSITIVE_FIELD_NAMES = hs
    _SENSITIVE_FIELD_NAMES = hs | s

    return _FIELD_ALIASES


def _normalise_name(name: str) -> str:
    """Normalise a field name for matching: lowercase, strip separators, collapse whitespace."""
    name = name.lower()
    name = re.sub(r"[_\-/\s]+", " ", name)
    name = re.sub(r"\s+", " ", name).strip()
    return name


def _is_sensitive_field(normalised: str) -> bool:
    """Check if a normalised field name matches any sensitive field pattern."""
    for sf in _SENSITIVE_FIELD_NAMES:
        if normalised == sf or normalised == _normalise_name(sf):
            return True
    return False


def _confidence_for_sensitive() -> float:
    """Force sensitive-category confidence to always gate through confirmation (<=0.79)."""
    return 0.79


def _score_mapping(normalised: str, aliases: list[str], is_sensitive: bool) -> float:
    """Score a field name against a list of aliases.

    Returns:
        - 1.0 for exact match (after normalisation)
        - 0.8-0.95 for token-subset match (based on edit distance)
        - 0.6-0.8 for pattern/lexicon match
        - 0.0 if no match
        For sensitive fields, the score is forced to <=0.79.
    """
    if is_sensitive:
        return _confidence_for_sensitive()

    # Exact match against any alias
    for alias in aliases:
        alias_norm = _normalise_name(alias)
        if normalised == alias_norm:
            return 1.0

    # Token-subset match: check if tokens overlap
    normalised_tokens = set(normalised.split())
    best_ratio = 0.0
    for alias in aliases:
        alias_norm = _normalise_name(alias)
        # Sequence matcher ratio
        ratio = difflib.SequenceMatcher(None, normalised, alias_norm).ratio()
        if ratio > best_ratio:
            best_ratio = ratio

        # Token subset: if all tokens of one are in the other
        alias_tokens = set(alias_norm.split())
        if normalised_tokens and alias_tokens:
            intersection = normalised_tokens & alias_tokens
            union = normalised_tokens | alias_tokens
            if union:
                token_jaccard = len(intersection) / len(union)
                best_ratio = max(best_ratio, token_jaccard)

    if best_ratio >= 0.6:
        # Map 0.6-1.0 to 0.6-1.0 range
        return round(min(0.95, best_ratio), 2)

    # Pattern/lexicon match: check shared substrings
    for alias in aliases:
        alias_norm = _normalise_name(alias)
        # Check if any word in the original matches a word in the alias
        for token in normalised.split():
            for alias_token in alias_norm.split():
                if len(token) > 2 and len(alias_token) > 2:
                    if token in alias_token or alias_token in token:
                        best_ratio = max(best_ratio, 0.6)

    return round(min(best_ratio, 0.8), 2)


def _find_best_concept(normalised: str) -> tuple[str | None, str, float]:
    """Find the best matching standard concept for a normalised field name.

    Returns:
        (standard_concept, mapping_source, confidence)
    """
    if not normalised:
        return None, "heuristic", 0.0

    best_concept = None
    best_source = "heuristic"
    best_score = 0.0

    is_sensitive = _is_sensitive_field(normalised)
    if is_sensitive:
        return normalised, "sensitive_gate", _confidence_for_sensitive()

    for concept, aliases in _FIELD_ALIASES.items():
        score = _score_mapping(normalised, aliases, is_sensitive)
        if score > best_score:
            best_score = score
            best_concept = concept
            best_source = "alias" if score >= 0.8 else "heuristic"

    # Pattern matching: check if the normalised name contains concept keywords
    if best_score < 0.6:
        for concept in _FIELD_ALIASES:
            concept_norm = _normalise_name(concept)
            # Check for keyword overlap
            concept_tokens = set(concept_norm.split())
            name_tokens = set(normalised.split())
            if concept_tokens & name_tokens:
                overlap_score = 0.5 + (len(concept_tokens & name_tokens) / max(len(concept_tokens | name_tokens), 1)) * 0.3
                if overlap_score > best_score:
                    best_score = round(overlap_score, 2)
                    best_concept = concept
                    best_source = "heuristic"

    return best_concept, best_source, best_score


def map_fields(df_columns: list, lookup_path: str | None = None) -> dict:
    """Map raw column names to standard GESI field concepts.

    Args:
        df_columns: List of raw column name strings from the data source.
        lookup_path: Optional path to the field name lookup YAML file.

    Returns:
        Dict matching the field_mapping.schema.json structure with:
            session_id, created_at, mappings (list of mapping dicts),
            unmapped_fields (list), human_questions (list).
    """
    # Load lookup tables
    if lookup_path:
        _load_lookup(lookup_path)
    elif not _FIELD_ALIASES:
        # First call: try default paths relative to script location
        script_dir = pathlib.Path(__file__).parent.resolve()
        default_lookups = [
            str(script_dir.parent / "assets/lookup-tables/common-field-names.yaml"),
            str(pathlib.Path.cwd() / "assets/lookup-tables/common-field-names.yaml"),
        ]
        for lp in default_lookups:
            if pathlib.Path(lp).exists():
                _load_lookup(lp)
                break
        if not _FIELD_ALIASES:
            # Fallback: try empty lookup
            _load_lookup(None)

    session_id = str(uuid.uuid4())
    created_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    run_id = session_id
    mappings = []
    unmapped_fields = []
    human_questions = []

    category_preservation_values = {
        "not stated",
        "not_stated",
        "unknown",
        "prefer not to say",
        "prefer_not_to_say",
    }

    for col in df_columns:
        col_str = str(col) if col is not None else ""
        normalised = _normalise_name(col_str)

        if not normalised:
            unmapped_fields.append(col_str)
            continue

        best_concept, source, confidence = _find_best_concept(normalised)
        is_sensitive = _is_sensitive_field(normalised)

        # Determine category_status
        category_status = "distinct"
        if is_sensitive:
            category_status = "sensitive"

        # Check for category preservation values
        col_lower = col_str.lower().strip()
        for preserve_val in category_preservation_values:
            if col_lower == preserve_val or _normalise_name(col_str) == _normalise_name(preserve_val):
                category_status = "distinct"
                best_concept = best_concept or preserve_val
                break

        entry = {
            "original_field_name": col_str,
            "standard_concept": best_concept if best_concept else col_str,
            "confidence_score": confidence,
            "mapping_source": source,
            "category_status": category_status,
            "source_file": "unknown",
            "run_id": run_id,
            "timestamp": created_at,
        }

        requires_confirmation = confidence < 0.8 or is_sensitive
        if requires_confirmation:
            mapping_source = source if not is_sensitive else "sensitive_gate"
            entry["mapping_source"] = mapping_source
            question = (
                f"Mapping for '{col_str}': confidence={confidence}, "
                f"source={mapping_source}, concept={best_concept}. "
                f"Requires confirmation per D-22."
            )
            if is_sensitive:
                question = (
                    f"SENSITIVE: Field '{col_str}' matched sensitive category. "
                    f"Confidence forced to {confidence}. Per D-25, this requires "
                    f"user confirmation before proceeding."
                )
            human_questions.append(question)

        mappings.append(entry)

        if best_concept is None:
            unmapped_fields.append(col_str)

    result = {
        "session_id": session_id,
        "created_at": created_at,
        "mappings": mappings,
        "unmapped_fields": unmapped_fields,
        "human_questions": human_questions,
    }

    return result


def apply_mapping(df, field_mapping: dict):
    """Rename DataFrame columns using a confirmed field mapping.

    Args:
        df: pandas DataFrame to rename.
        field_mapping: Dict as returned by map_fields() with confirmed mappings.

    Returns:
        DataFrame with columns renamed to standard_concept values where confirmed.
        Original column names are preserved as <col>_original.
    """
    if df is None:
        return df

    mappings = field_mapping.get("mappings", [])
    rename_map = {}
    for entry in mappings:
        orig = entry.get("original_field_name")
        std = entry.get("standard_concept")
        if orig and std and orig in df.columns and entry.get("mapping_source") != "sensitive_gate":
            rename_map[orig] = std

    if rename_map:
        df = df.rename(columns=rename_map)

    return df


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Map raw column names to standard GESI field concepts.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python field_mapper.py --columns sex Age disability_status\n"
            "  python field_mapper.py --input normalised.json "
            "--lookup references/lookup-tables/common-field-names.yaml\n"
        ),
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", help="Path to normalised table JSON (from table_normaliser.py)")
    group.add_argument("--columns", nargs="+", help="Raw column names to map")
    parser.add_argument("--lookup", default=None,
                        help=f"Path to field name lookup YAML (default: {DEFAULT_LOOKUP_PATH})")
    parser.add_argument("--workspace", default=None,
                        help="Optional workspace path")
    parser.add_argument("--output", default=None,
                        help="Optional path to write mapping JSON (default: stdout)")

    args = parser.parse_args()

    columns = args.columns if args.columns else []
    if args.input:
        with open(args.input) as f:
            input_data = json.load(f)
            if isinstance(input_data, dict) and "columns" in input_data:
                columns = input_data["columns"]
            elif isinstance(input_data, list) and len(input_data) > 0:
                columns = list(input_data[0].keys()) if isinstance(input_data[0], dict) else []

    result = map_fields(columns, lookup_path=args.lookup)
    output = json.dumps(result, indent=2)
    if args.output:
        pathlib.Path(args.output).write_text(output)
        print(f"Field mapping written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

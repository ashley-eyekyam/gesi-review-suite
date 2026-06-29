"""scripts/data_profile.py — Generate a data quality profile for a DataFrame.

Status: Phase 3 implementation complete.

Produces ING-05 fields (row count, column count, field names, type guesses,
missingness, date ranges, geography levels, duplicate risk, candidate
disaggregation fields, candidate indicator fields) and ING-08 fields
(data_readiness_rating, data_dictionary_status, personal_identifier_warnings,
sensitive_field_warnings) with a traffic-light readiness rating.
"""

import argparse
import json
import pathlib
import sys
from typing import Any


# Sensitive field vocabulary (loaded from lookup tables)
_SENSITIVE_TERMS = [
    "gbv", "hiv", "religion", "caste", "tribe", "disability",
    "migration", "ethnicity", "income",
]

# GESI dimension keywords for candidate disaggregation detection
_GESI_DIMENSION_KEYWORDS = [
    "sex", "gender", "age", "disability", "location", "district",
    "region", "poverty", "vulnerability", "migration", "displaced",
    "caste", "tribe", "ethnicity", "race", "household", "livelihood",
]

# Indicator keywords for candidate indicator field detection
_INDICATOR_KEYWORDS = [
    "attended", "completed", "received", "participated", "enrolled",
    "retained", "graduated", "score", "outcome", "satisfaction",
    "access", "benefit", "leadership", "decision", "vote",
]


def _load_sensitive_field_patterns() -> dict:
    """Load PII and sensitive field patterns from lookup tables."""
    project_root = pathlib.Path(__file__).resolve().parents[1]
    import yaml
    yaml_path = project_root / "assets" / "lookup-tables" / "sensitive-fields.yaml"
    if not yaml_path.exists():
        return {}
    try:
        with open(yaml_path) as f:
            data = yaml.safe_load(f)
        return {
            "pii_patterns": data.get("pii_column_patterns", {}),
            "sensitive_categories": data.get("sensitive_field_categories", {}),
        }
    except Exception:
        return {}


def profile_dataframe(df) -> dict:
    """Generate a data quality profile for a pandas DataFrame.

    Args:
        df: pandas DataFrame to profile.

    Returns:
        Dict with ING-05 and ING-08 fields:
            row_count, column_count, field_names, field_type_guesses,
            missingness (dict), date_ranges (dict), geography_levels (list),
            duplicate_risk (dict), candidate_disaggregation_fields (list),
            candidate_indicator_fields (list),
            data_readiness_rating (str), data_dictionary_status (str),
            personal_identifier_warnings (list),
            sensitive_field_warnings (list).
    """
    profile: dict[str, Any] = {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "field_names": list(df.columns),
        "field_type_guesses": {},
        "missingness": {},
        "date_ranges": {},
        "geography_levels": [],
        "duplicate_risk": {},
        "candidate_disaggregation_fields": [],
        "candidate_indicator_fields": [],
        "data_readiness_rating": "green",
        "data_dictionary_status": "unknown",
        "personal_identifier_warnings": [],
        "sensitive_field_warnings": [],
    }

    if df.empty:
        profile["data_readiness_rating"] = "red"
        profile["data_dictionary_status"] = "absent"
        return profile

    # Field types and missingness
    for col in df.columns:
        dtype = str(df[col].dtype)
        profile["field_type_guesses"][col] = dtype

        null_count = int(df[col].isna().sum())
        null_rate = round(null_count / len(df), 4) if len(df) > 0 else 0
        profile["missingness"][col] = {
            "null_count": null_count,
            "null_rate": null_rate,
        }

    # Date range detection for date-like columns
    for col in df.columns:
        if df[col].dtype.kind in ("M",):
            try:
                dates = df[col].dropna()
                if not dates.empty:
                    profile["date_ranges"][col] = {
                        "min": str(dates.min()),
                        "max": str(dates.max()),
                    }
            except Exception:
                pass

    # Geography level detection
    geo_keywords = ["district", "region", "province", "zone", "area", "location", "village"]
    for col in df.columns:
        col_lower = col.lower().strip()
        for kw in geo_keywords:
            if kw in col_lower:
                unique_vals = df[col].dropna().nunique()
                profile["geography_levels"].append({
                    "field": col,
                    "unique_values": int(unique_vals),
                })
                break

    # Duplicate risk detection
    for col in df.columns:
        unique_count = int(df[col].nunique())
        if unique_count > 0 and unique_count == len(df):
            profile["duplicate_risk"][col] = {
                "unique_rate": 1.0,
                "risk": "high",
                "note": "all values unique — possible identifier column",
            }
        elif unique_count == 1:
            profile["duplicate_risk"][col] = {
                "unique_rate": round(unique_count / len(df), 4) if len(df) > 0 else 0,
                "risk": "low",
                "note": "constant value column",
            }

    # Candidate disaggregation fields
    for col in df.columns:
        col_lower = col.lower().strip()
        for kw in _GESI_DIMENSION_KEYWORDS:
            if kw in col_lower:
                unique_vals = int(df[col].nunique())
                profile["candidate_disaggregation_fields"].append({
                    "field": col,
                    "matched_keyword": kw,
                    "unique_values": unique_vals,
                })
                break

    # Candidate indicator fields
    for col in df.columns:
        col_lower = col.lower().strip()
        for kw in _INDICATOR_KEYWORDS:
            if kw in col_lower:
                unique_vals = int(df[col].nunique())
                profile["candidate_indicator_fields"].append({
                    "field": col,
                    "matched_keyword": kw,
                    "unique_values": unique_vals,
                })
                break

    # PII and sensitive field warnings
    sensitive_patterns = _load_sensitive_field_patterns()
    pii_patterns = sensitive_patterns.get("pii_patterns", {})
    all_pii_terms = []
    for category_terms in pii_patterns.values():
        if isinstance(category_terms, list):
            all_pii_terms.extend(t.lower() for t in category_terms)

    pii_detected = []
    sensitive_detected = []
    for col in df.columns:
        col_lower = col.lower().strip()
        for pii_term in all_pii_terms:
            # Match when PII term is a prefix/substring of column name
            # OR column name is a prefix of the PII term (catches 'phone' matching 'phone_number')
            if col_lower.startswith(pii_term) or pii_term.startswith(col_lower):
                pii_detected.append(col)
                break
        for sens_term in _SENSITIVE_TERMS:
            if sens_term in col_lower:
                sensitive_detected.append(col)
                break

    if pii_detected:
        profile["personal_identifier_warnings"] = [
            f"column '{c}' matches PII pattern" for c in pii_detected
        ]
    if sensitive_detected:
        profile["sensitive_field_warnings"] = [
            f"column '{c}' matches sensitive field pattern" for c in sensitive_detected
        ]

    # Data readiness rating
    pii_count = len(pii_detected)
    sens_count = len(sensitive_detected)
    null_threshold_cols = sum(
        1 for col, info in profile["missingness"].items()
        if info["null_rate"] > 0.5
    )

    if pii_count > 0:
        profile["data_readiness_rating"] = "red"
        profile["data_dictionary_status"] = "absent"
    elif null_threshold_cols > len(df.columns) * 0.3:
        profile["data_readiness_rating"] = "amber"
        profile["data_dictionary_status"] = "partial"
    elif sens_count > 0:
        profile["data_readiness_rating"] = "amber"
        profile["data_dictionary_status"] = "partial"
    else:
        profile["data_readiness_rating"] = "green"
        profile["data_dictionary_status"] = "present"

    return profile


def profile_from_file(source_path: str) -> dict:
    """Load a normalised table file and return its data profile.

    Args:
        source_path: Path to a CSV or JSON normalised table file.

    Returns:
        Data profile dict as from profile_dataframe().
    """
    import pandas as pd

    path = pathlib.Path(source_path)
    if not path.exists():
        return {
            "status": "failed",
            "reason": "file not found",
            "row_count": 0,
            "column_count": 0,
            "field_names": [],
        }

    suffix = path.suffix.lower()
    try:
        if suffix == ".csv":
            df = pd.read_csv(source_path, dtype_backend="numpy_nullable")
        elif suffix == ".json":
            df = pd.read_json(source_path, dtype_backend="numpy_nullable")
        else:
            df = pd.read_csv(source_path, dtype_backend="numpy_nullable")
    except Exception as exc:
        return {
            "status": "failed",
            "reason": f"failed to read file: {exc}",
            "row_count": 0,
            "column_count": 0,
            "field_names": [],
        }

    return profile_dataframe(df)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a data quality profile for a normalised table.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python data_profile.py --input normalised.json\n"
            "  python data_profile.py --input data.csv --output profile.json\n"
        ),
    )
    parser.add_argument("--input", required=True,
                        help="Path to normalised table file (CSV or JSON)")
    parser.add_argument("--output", default=None,
                        help="Optional path to write profile JSON (default: stdout)")
    parser.add_argument("--workspace", default=None,
                        help="Optional workspace path for logging profiling warnings")

    args = parser.parse_args()

    result = profile_from_file(args.input)
    output = json.dumps(result, indent=2)
    if args.output:
        pathlib.Path(args.output).write_text(output)
        print(f"Data profile written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

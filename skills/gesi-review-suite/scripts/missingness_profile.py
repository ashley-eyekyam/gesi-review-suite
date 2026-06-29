"""scripts/missingness_profile.py — Profile missing data patterns in a GESI dataset.

Status: Phase 3 implementation complete.

Analyses a normalised DataFrame for missing values across GESI dimensions.
Produces a structured missingness report that feeds into disaggregation
completeness checks and data limitation notes.
"""

import argparse
import json
import pathlib
import sys
from typing import Any


GESI_DIMENSIONS = [
    "sex", "gender", "age", "disability", "location", "poverty_vulnerability",
    "migration_displacement", "caste", "tribe", "ethnicity", "race",
    "household_type", "livelihood_group",
]

# Column name keywords for auto-detecting GESI dimensions
_GESI_KEYWORD_MAP: dict[str, str] = {
    "sex": "sex_or_gender",
    "gender": "sex_or_gender",
    "male": "sex_or_gender",
    "female": "sex_or_gender",
    "age": "age",
    "disability": "disability",
    "disabled": "disability",
    "location": "location",
    "district": "location",
    "region": "location",
    "poverty": "poverty_vulnerability",
    "vulnerability": "poverty_vulnerability",
    "migration": "migration_displacement",
    "displaced": "migration_displacement",
    "caste": "caste",
    "tribe": "tribe",
    "ethnicity": "ethnicity",
    "race": "ethnicity",
    "household": "household_type",
    "livelihood": "livelihood_group",
    "income": "poverty_vulnerability",
}


def _detect_gesi_columns(df) -> dict[str, str]:
    """Auto-detect GESI dimension columns in a DataFrame.

    Args:
        df: pandas DataFrame to scan.

    Returns:
        Dict mapping detected column names to GESI dimension names.
    """
    detected: dict[str, str] = {}
    for col in df.columns:
        col_lower = col.lower().strip()
        # Check keyword matches first
        for kw, dim in _GESI_KEYWORD_MAP.items():
            if kw in col_lower:
                detected[col] = dim
                break

    return detected


def profile_missingness(df) -> dict:
    """Profile missing data patterns in a pandas DataFrame.

    Args:
        df: pandas DataFrame to profile for missingness.

    Returns:
        Dict with keys:
            total_rows (int), missing_summary (dict mapping column to dict with
            null_count, null_rate, is_gesi_dimension),
            gesi_dimensions_present (list), gesi_dimensions_missing (list),
            critical_missing (list), missingness_warnings (list).
    """
    result: dict[str, Any] = {
        "total_rows": int(len(df)),
        "missing_summary": {},
        "gesi_dimensions_present": [],
        "gesi_dimensions_missing": [],
        "critical_missing": [],
        "missingness_warnings": [],
    }

    if df.empty:
        result["missingness_warnings"].append("DataFrame is empty — no missingness to profile")
        return result

    # Detect GESI dimensions present in columns
    detected_gesi = _detect_gesi_columns(df)
    gesi_dimensions_found: set[str] = set(detected_gesi.values())

    # Per-column missingness
    for col in df.columns:
        null_count = int(df[col].isna().sum())
        null_rate = round(null_count / len(df), 4) if len(df) > 0 else 0
        is_gesi = col in detected_gesi

        result["missing_summary"][col] = {
            "null_count": null_count,
            "null_rate": null_rate,
            "is_gesi_dimension": is_gesi,
        }

        if is_gesi and null_rate > 0.3:
            dim_name = detected_gesi[col]
            result["critical_missing"].append({
                "column": col,
                "gesi_dimension": dim_name,
                "null_rate": null_rate,
                "warning": f"GESI dimension '{dim_name}' ({col}) has {null_rate:.0%} missing data",
            })

    # Populate GESI dimensions present/missing
    result["gesi_dimensions_present"] = sorted(gesi_dimensions_found)
    result["gesi_dimensions_missing"] = sorted(
        set(GESI_DIMENSIONS) - gesi_dimensions_found
    )

    # Overall warnings
    if result["critical_missing"]:
        result["missingness_warnings"].append(
            f"{len(result['critical_missing'])} GESI dimension(s) have >30% missing data"
        )

    # Check for all-null columns
    for col in df.columns:
        null_count = result["missing_summary"][col]["null_count"]
        if null_count == len(df):
            result["missingness_warnings"].append(
                f"column '{col}' is entirely null"
            )

    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Profile missing data patterns in a GESI dataset.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python missingness_profile.py --input normalised.json\n"
            "  python missingness_profile.py --input data.csv --output missingness.json\n"
        ),
    )
    parser.add_argument("--input", required=True,
                        help="Path to normalised table file (CSV or JSON)")
    parser.add_argument("--output", default=None,
                        help="Optional path to write missingness profile JSON (default: stdout)")
    parser.add_argument("--workspace", default=None,
                        help="Optional workspace path for logging warnings")
    parser.add_argument("--dimensions", nargs="*", default=None,
                        help="GESI dimension column names to check (default: auto-detect)")

    args = parser.parse_args()

    import pandas as pd

    path = pathlib.Path(args.input)
    suffix = path.suffix.lower()

    try:
        if suffix == ".csv":
            df = pd.read_csv(str(path), dtype_backend="numpy_nullable")
        elif suffix == ".json":
            df = pd.read_json(str(path), dtype_backend="numpy_nullable")
        else:
            df = pd.read_csv(str(path), dtype_backend="numpy_nullable")
    except Exception as exc:
        result = {
            "status": "failed",
            "reason": f"failed to read file: {exc}",
            "total_rows": 0,
        }
        output = json.dumps(result, indent=2)
        if args.output:
            pathlib.Path(args.output).write_text(output)
            print(f"Missingness profile written to {args.output}")
        else:
            print(output)
        return

    result = profile_missingness(df)
    output = json.dumps(result, indent=2)
    if args.output:
        pathlib.Path(args.output).write_text(output)
        print(f"Missingness profile written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

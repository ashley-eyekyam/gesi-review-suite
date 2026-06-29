"""scripts/disagg_completeness.py — Check disaggregation completeness across GESI dimensions.

Status: Phase 4 implementation complete.

Checks whether a dataset provides sufficient disaggregation across the standard GESI
dimensions required by the donor template or programme design. Produces a completeness
report with gap flags and recommended next steps.

Implements D-01 (80% threshold gate), D-02 (non-null rate only), D-03 (dimension-level
only), D-04 (single-dimension warning not block).
"""

import argparse
import json
import pathlib
import sys
from typing import Any


DEFAULT_REQUIRED_DIMENSIONS = [
    "sex", "age", "disability", "location",
]


def check_completeness(df, dimensions: list) -> dict:
    """Check disaggregation completeness across the specified GESI dimensions.

    Args:
        df: pandas DataFrame with normalised GESI dimension columns.
        dimensions: List of GESI dimension column names to check completeness for.

    Returns:
        Dict with keys:
            dimensions_checked (list),
            completeness_scores (dict of per-dimension objects),
            blocked_dimensions (list of strings),
            data_collection_recommendations (list of objects),
            warnings (list of strings),
            overall_completeness_score (float 0-1).
    """
    total_rows = len(df)
    completeness_scores: dict[str, dict[str, Any]] = {}
    blocked_dimensions: list[str] = []
    data_collection_recommendations: list[dict[str, str]] = []
    warnings: list[str] = []
    reportable_count = 0

    for dim in dimensions:
        if dim not in df.columns:
            completeness_scores[dim] = {
                "non_null_count": 0,
                "total_rows": total_rows,
                "completeness_score": 0.0,
                "status": "absent",
                "recommendation": f"Dimension column '{dim}' not found in dataset. Consider adding this field to future data collection instruments.",
            }
            data_collection_recommendations.append({
                "dimension": dim,
                "recommendation": f"Add '{dim}' field to data collection instruments for future rounds — dimension is absent from this dataset.",
            })
            continue

        null_count = int(df[dim].isna().sum())
        non_null_count = total_rows - null_count
        completeness = round(non_null_count / total_rows, 4) if total_rows > 0 else 0.0

        if completeness >= 0.80:
            status = "reportable"
            reportable_count += 1
            recommendation = (
                f"Dimension '{dim}' is {completeness:.1%} complete — "
                "safe for equity analysis with standard caveats."
            )
        elif completeness > 0:
            status = "blocked"
            recommendation = (
                f"Dimension '{dim}' is only {completeness:.1%} complete — "
                "below the 80% threshold for equity analysis. "
                "Consider improving data collection for this dimension in future rounds."
            )
            blocked_dimensions.append(dim)
            data_collection_recommendations.append({
                "dimension": dim,
                "recommendation": (
                    f"Improve data collection for '{dim}' — current completeness "
                    f"is {completeness:.1%}, below the 80% threshold per D-01. "
                    "Target at least 80% non-null rate in future data collection rounds."
                ),
            })
        else:
            status = "absent"
            recommendation = (
                f"Dimension '{dim}' has no non-null values in this dataset. "
                "Data collection for this dimension is absent or entirely missing."
            )
            data_collection_recommendations.append({
                "dimension": dim,
                "recommendation": f"Add '{dim}' data to future collection rounds — dimension has no usable records in this dataset.",
            })

        completeness_scores[dim] = {
            "non_null_count": non_null_count,
            "total_rows": total_rows,
            "completeness_score": completeness,
            "status": status,
            "recommendation": recommendation,
        }

    # D-04: Single-dimension warning
    if reportable_count == 1:
        warnings.append(
            "Single-dimension reporting may mask intersectional patterns — "
            "intersectional analysis requires at least 2 reportable dimensions."
        )

    # Overall completeness score (mean across all dimensions checked)
    if dimensions:
        overall_score = round(
            sum(cs["completeness_score"] for cs in completeness_scores.values()) / len(dimensions), 4
        )
    else:
        overall_score = 0.0

    return {
        "dimensions_checked": dimensions,
        "completeness_scores": completeness_scores,
        "blocked_dimensions": blocked_dimensions,
        "data_collection_recommendations": data_collection_recommendations,
        "warnings": warnings,
        "overall_completeness_score": overall_score,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check disaggregation completeness across GESI dimensions.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python disagg_completeness.py --input normalised.json "
            "--dimensions sex age disability\n"
            "  python disagg_completeness.py --input data.csv "
            "--output completeness.json\n"
        ),
    )
    parser.add_argument("--input", required=True,
                        help="Path to normalised table file (CSV or JSON)")
    parser.add_argument("--dimensions", nargs="*", default=DEFAULT_REQUIRED_DIMENSIONS,
                        help="GESI dimension column names to check "
                             f"(default: {DEFAULT_REQUIRED_DIMENSIONS})")
    parser.add_argument("--output", default=None,
                        help="Optional path to write completeness JSON (default: stdout)")
    parser.add_argument("--workspace", default=None,
                        help="Optional workspace path for logging warnings")
    parser.add_argument("--session-id", dest="session_id", default="disagg-run",
                        help="Session identifier (default: disagg-run)")

    args = parser.parse_args()

    import pandas as pd

    input_path = pathlib.Path(args.input)
    if not input_path.exists():
        sys.stderr.write(f"Error: input file not found: {args.input}\n")
        sys.exit(1)

    try:
        suffix = input_path.suffix.lower()
        if suffix == ".csv":
            df = pd.read_csv(str(input_path), dtype_backend="numpy_nullable")
        elif suffix == ".json":
            df = pd.read_json(str(input_path), dtype_backend="numpy_nullable")
        else:
            df = pd.read_csv(str(input_path), dtype_backend="numpy_nullable")
    except Exception as exc:
        sys.stderr.write(f"Error: failed to read file: {exc}\n")
        sys.exit(1)

    result = check_completeness(df, args.dimensions)
    result["session_id"] = args.session_id
    output = json.dumps(result, indent=2)
    if args.output:
        pathlib.Path(args.output).write_text(output)
        print(f"Completeness report written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

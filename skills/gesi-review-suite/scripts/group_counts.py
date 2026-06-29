"""scripts/group_counts.py — Count beneficiaries and participants by GESI dimension groups.

Status: Phase 4 implementation complete.

Computes group counts, percentages, and reach statistics for one or more GESI
dimension combinations. Produces a structured counts dict for equity gap analysis
and suppression checking. Integrates with Phase 3 small_cell_suppression and
complementary_suppression per ANAL-05.
"""

import argparse
import json
import pathlib
import sys
import uuid
from datetime import datetime, timezone
from typing import Any


def _build_group_label(row, dimensions) -> str:
    """Build a human-readable group label from dimension values."""
    parts = []
    for dim in dimensions:
        val = row[dim]
        if val is None or (isinstance(val, float) and val != val):  # NaN check
            val = "unknown"
        parts.append(f"{dim}={val}")
    return " \u00d7 ".join(parts)


def _build_calculation_entry(operation: str, inputs: Any, formula: str, result: Any) -> dict:
    """Build a calculation log entry per D-13 format."""
    return {
        "operation": operation,
        "inputs": inputs,
        "formula": formula,
        "result": result,
        "run_id": str(uuid.uuid4())[:8],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "human_readable": f"{operation}: {formula} => {result}",
    }


def count_groups(df, dimensions: list, output_col: str) -> dict:
    """Count groups in a DataFrame by GESI dimension combinations.

    Groups by the specified dimensions, computes counts and percentages,
    applies Phase 3 suppression (small_cell_suppression + complementary_suppression),
    and returns a structured dict with suppression metadata.

    Args:
        df: pandas DataFrame with normalised GESI dimension columns.
        dimensions: List of GESI dimension column names to group by.
        output_col: Column name to count (e.g., "participant_id", "beneficiary_count").

    Returns:
        Dict with keys:
            dimensions (list), total_count (int),
            groups (list of dicts with dimension values, count, percentage,
                   group_label, is_suppressed),
            suppression_applied (bool), suppression_log (list).
    """
    import pandas as pd
    from small_cell_suppression import suppress_table, SUPPRESSION_MARKER  # noqa: E402
    from complementary_suppression import apply_complementary_suppression  # noqa: E402

    total_count = len(df)

    # 1. Deterministic groupby count (pandas, not model arithmetic)
    groups = df.groupby(dimensions, dropna=False).size().reset_index(name="count")
    groups["percentage"] = groups["count"] / total_count if total_count > 0 else 0.0

    # 2. Build group label column for human-readable output
    groups["group_label"] = groups.apply(
        lambda row: _build_group_label(row, dimensions), axis=1
    )

    if total_count == 0:
        return {
            "dimensions": dimensions,
            "total_count": 0,
            "groups": [],
            "suppression_applied": False,
            "suppression_log": [],
        }

    # 3. Call suppression (Phase 3 integration)
    suppressed_df, suppression_log = suppress_table(
        groups,
        threshold=5,
        percentage_cols=["percentage"],
    )

    # 4. Call complementary suppression
    protected_df, full_log = apply_complementary_suppression(
        suppressed_df, suppression_log
    )

    # 5. Convert to dict records with is_suppressed boolean
    group_records = []
    for _, row in protected_df.iterrows():
        count_val = row["count"]
        pct_val = row["percentage"]
        is_suppressed = (isinstance(count_val, str) and count_val == SUPPRESSION_MARKER)

        # Build the dimension values dict for each group
        dim_values = {dim: str(row[dim]) if pd.notna(row[dim]) else None for dim in dimensions}

        record = {}
        # Include dimension columns first
        for dim in dimensions:
            record[dim] = str(row[dim]) if pd.notna(row[dim]) else None
        record["count"] = count_val if not is_suppressed else 0
        record["percentage"] = pct_val if not is_suppressed else 0.0
        record["group_label"] = row.get("group_label", "")
        record["is_suppressed"] = is_suppressed
        group_records.append(record)

    return {
        "dimensions": dimensions,
        "total_count": total_count,
        "groups": group_records,
        "suppression_applied": True,
        "suppression_log": full_log,
    }


def count_cross_tab(df, row_dimension: str, col_dimension: str, output_col: str) -> dict:
    """Build a cross-tabulation for two GESI dimensions.

    Args:
        df: pandas DataFrame.
        row_dimension: GESI dimension for rows.
        col_dimension: GESI dimension for columns.
        output_col: Column to count.

    Returns:
        Dict with keys: row_dimension, col_dimension, cross_tab (list of lists),
        row_labels (list), col_labels (list).
    """
    import pandas as pd

    # Use pandas crosstab with dropna=False to include NaN as a category
    ct = pd.crosstab(df[row_dimension], df[col_dimension], dropna=False)

    row_labels = [str(r) for r in ct.index.tolist()]
    col_labels = [str(c) for c in ct.columns.tolist()]

    # Convert to list of lists
    cross_tab = ct.values.tolist()

    return {
        "row_dimension": row_dimension,
        "col_dimension": col_dimension,
        "cross_tab": cross_tab,
        "row_labels": row_labels,
        "col_labels": col_labels,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Count beneficiaries and participants by GESI dimension groups.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python group_counts.py --input normalised.json "
            "--dimensions sex age --count-col participant_id\n"
            "  python group_counts.py --input data.csv --dimensions sex "
            "--output counts.json\n"
        ),
    )
    parser.add_argument("--input", required=True,
                        help="Path to normalised table file (CSV or JSON)")
    parser.add_argument("--dimensions", nargs="+", required=True,
                        help="GESI dimension column names to group by")
    parser.add_argument("--count-col", dest="count_col", default="count",
                        help="Column name to count (default: count)")
    parser.add_argument("--output", default=None,
                        help="Optional path to write counts JSON (default: stdout)")
    parser.add_argument("--workspace", default=None,
                        help="Optional workspace path for logging warnings")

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

    result = count_groups(df, args.dimensions, args.count_col)
    output = json.dumps(result, indent=2, default=str)
    if args.output:
        pathlib.Path(args.output).write_text(output)
        print(f"Group counts written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

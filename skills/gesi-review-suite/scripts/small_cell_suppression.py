"""scripts/small_cell_suppression.py — Apply primary small-cell suppression to GESI count tables.

Suppresses cell values below the minimum reporting threshold (default n<5),
applies highly-sensitive category override to suppress regardless of cell size,
and propagates suppression labels to derived percentage columns.

Returns (df, log) tuple per D-06 for composability with complementary_suppression.py.
"""

import argparse
import json
import pathlib
import sys
import uuid
from typing import Any

import numpy as np
import pandas as pd


DEFAULT_THRESHOLD = 5
SUPPRESSION_MARKER = "*"

# Five PRD-required suppression labels (ANAL-08, D-05)
VALID_REASONS = frozenset({
    "privacy",
    "small group size",
    "internal review only",
    "insufficient data",
    "sensitive intersection",
})


def suppress_table(
    df,
    threshold: int = DEFAULT_THRESHOLD,
    total_col: str = None,
    highly_sensitive_fields: list = None,
    percentage_cols: list = None,
) -> tuple:
    """Apply primary small-cell suppression to a count table DataFrame.

    Args:
        df: pandas DataFrame containing count columns. Numeric columns are
            treated as count columns unless listed in percentage_cols.
        threshold: Minimum count for a cell to be reportable (default: 5).
            Cells with count < threshold are suppressed.
        total_col: Optional column name for row totals. This column is
            excluded from primary suppression checks.
        highly_sensitive_fields: Optional list of column names representing
            highly-sensitive dimensions (e.g. caste, religion). When a row
            has non-null values in any of these columns, all count cells in
            that row are suppressed regardless of cell size (D-02).
        percentage_cols: Optional list of column names that represent derived
            percentages. These inherit suppression from their corresponding
            count columns (D-05).

    Returns:
        Tuple of:
            suppressed_df: DataFrame with suppressed cells replaced by
                SUPPRESSION_MARKER.
            suppression_log: List of dicts with keys:
                cell (str): human-readable cell identifier.
                reason (str): one of the five PRD labels (ANAL-08).
                source (str): always 'primary' for this function.
                run_id (str): unique identifier for this suppression pass.
                original_value (int|float|None): the original cell value
                    (included for internal logging, never exposed externally).
    """
    suppressed_df = df.copy()
    suppression_log = []
    run_id = str(uuid.uuid4())[:8]

    if not isinstance(suppressed_df, pd.DataFrame):
        return suppressed_df, suppression_log

    highly_sensitive_fields = highly_sensitive_fields or []
    percentage_cols = percentage_cols or []

    # Identify numeric count columns (exclude total, percentage, and string columns)
    all_numeric = list(suppressed_df.select_dtypes(include=["number"]).columns)
    count_cols = [
        c for c in all_numeric
        if c not in (percentage_cols or [])
        and c != total_col
    ]

    # Convert count and percentage columns to object dtype so we can store
    # the string SUPPRESSION_MARKER in them alongside numeric values
    cols_to_upcast = list(count_cols) + list(percentage_cols)
    for col in cols_to_upcast:
        if col in suppressed_df.columns:
            suppressed_df[col] = suppressed_df[col].astype(object)

    # Iterate rows and apply suppression logic
    for idx in suppressed_df.index:
        # Check if this row contains a highly-sensitive field value
        row_has_sensitive = False
        if highly_sensitive_fields:
            for field in highly_sensitive_fields:
                if field in suppressed_df.columns:
                    val = suppressed_df.at[idx, field]
                    # Non-null, non-empty string or zero-like value triggers override
                    if pd.notna(val) and val != "" and val is not None:
                        row_has_sensitive = True
                        break

        # Track which count columns were suppressed in this row (for percentage inheritance)
        suppressed_counts_in_row = []

        for col in count_cols:
            val = suppressed_df.at[idx, col]
            if not isinstance(val, (int, float, np.integer, np.floating)):
                continue

            should_suppress = False
            reason = "small group size"

            if row_has_sensitive:
                # D-02: highly-sensitive fields suppress regardless of cell size
                should_suppress = True
                reason = "sensitive intersection"
            elif val < threshold:
                # D-01: default threshold suppression
                should_suppress = True
                reason = "small group size"

            if should_suppress:
                original_value = int(val) if isinstance(val, (int, np.integer)) else float(val)
                suppressed_df.at[idx, col] = SUPPRESSION_MARKER
                suppressed_counts_in_row.append(col)
                suppression_log.append({
                    "cell": f"({idx}, {col})",
                    "reason": reason,
                    "source": "primary",
                    "run_id": run_id,
                    "original_value": original_value,
                })

        # D-05: suppress percentage columns when their base count was suppressed
        if suppressed_counts_in_row and percentage_cols:
            for pcol in percentage_cols:
                if pcol not in suppressed_df.columns:
                    continue
                pval = suppressed_df.at[idx, pcol]
                if isinstance(pval, (int, float, np.integer, np.floating, np.bool_)):
                    suppressed_df.at[idx, pcol] = SUPPRESSION_MARKER
                    suppression_log.append({
                        "cell": f"({idx}, {pcol})",
                        "reason": "small group size",
                        "source": "primary",
                        "run_id": run_id,
                        "original_value": float(pval) if isinstance(pval, (int, float, np.integer, np.floating)) else None,
                    })

    return suppressed_df, suppression_log


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Apply primary small-cell suppression to GESI count tables.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python small_cell_suppression.py --input counts.csv "
            "--threshold 5 --output suppressed.csv\n"
            "  python small_cell_suppression.py --input counts.json "
            "--output suppressed.json --log suppression_log.json\n"
        ),
    )
    parser.add_argument("--input", required=True,
                        help="Path to count table file (CSV or JSON from group_counts.py)")
    parser.add_argument("--threshold", type=int, default=DEFAULT_THRESHOLD,
                        help=f"Minimum reportable cell count (default: {DEFAULT_THRESHOLD})")
    parser.add_argument("--total-col", dest="total_col", default=None,
                        help="Column name for row totals (excluded from suppression)")
    parser.add_argument("--output", default=None,
                        help="Optional path to write suppressed table (default: stdout)")
    parser.add_argument("--log", default=None,
                        help="Optional path to write suppression log JSON")
    parser.add_argument("--workspace", default=None,
                        help="Optional workspace path for logging warnings")

    args = parser.parse_args()

    # Load input file
    input_path = pathlib.Path(args.input)
    if input_path.suffix == ".csv":
        loaded_df = pd.read_csv(str(input_path))
    else:
        loaded_df = pd.read_json(str(input_path))

    suppressed_df, suppression_log = suppress_table(
        loaded_df, threshold=args.threshold, total_col=args.total_col
    )

    # Convert DataFrame to JSON-safe format
    output_data = json.loads(suppressed_df.to_json(orient="index", default_handler=str))

    if args.output:
        output_path = pathlib.Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(output_data, indent=2, default=str))
        print(f"Suppressed table written to {args.output}")
    else:
        print(json.dumps(output_data, indent=2, default=str))

    log_output = json.dumps(suppression_log, indent=2, default=str)
    if args.log:
        pathlib.Path(args.log).write_text(log_output)
        print(f"Suppression log written to {args.log}")
    else:
        sys.stderr.write(f"Suppression log: {len(suppression_log)} entries\n")


if __name__ == "__main__":
    main()

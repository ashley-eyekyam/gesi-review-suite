"""scripts/complementary_suppression.py — Apply secondary complementary suppression to GESI tables.

After primary small-cell suppression, checks whether any remaining visible cells
allow reverse-calculation of suppressed values (e.g., by subtracting from row/column
totals). Suppresses additional cells deterministically to prevent disclosure.

Returns (df, log) tuple per D-06 for composability.
"""

import argparse
import json
import pathlib
import sys
import uuid
from typing import Any

import numpy as np
import pandas as pd

from small_cell_suppression import SUPPRESSION_MARKER


def _find_count_columns(df):
    """Find columns that should be treated as count columns for suppression analysis.

    After primary suppression, numeric columns may be upcast to object dtype
    (to hold the string SUPPRESSION_MARKER). This helper detects both still-numeric
    columns and object columns that contain numeric values or the marker.
    """
    import warnings

    found = list(df.select_dtypes(include=["number"]).columns)

    # Scan object columns (may have been upcast from numeric during primary suppression)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=DeprecationWarning)
        object_cols = list(df.select_dtypes(include="object").columns)
    for col in object_cols:
        if col in found:
            continue
        # Sample up to 10 non-null values to see if they look numeric
        sample = df[col].dropna().head(10)
        if len(sample) == 0:
            continue
        numeric_count = sum(
            1 for v in sample
            if isinstance(v, (int, float, np.integer, np.floating))
            or (isinstance(v, str) and v == SUPPRESSION_MARKER)
        )
        # If most values are numeric or suppression markers, treat as count column
        if numeric_count >= len(sample) * 0.5:
            found.append(col)

    return found


def apply_complementary_suppression(df, suppression_log: list) -> tuple:
    """Apply secondary complementary suppression to prevent reverse-calculation disclosure.

    For each row where a primary-suppressed cell can be recovered from visible
    sibling cells and a known total, this function suppresses the smallest
    non-suppressed numeric cell in that row to break the reconstruction chain.

    Args:
        df: pandas DataFrame that has already had primary suppression applied
            (cell values may be SUPPRESSION_MARKER or numeric).
        suppression_log: List of suppression log dicts from suppress_table().

    Returns:
        Tuple of:
            protected_df: DataFrame with additional cells suppressed.
            updated_suppression_log: Extended list of suppression log dicts,
                including new entries for complementary suppressions with
                source = 'complementary'.
    """
    protected_df = df.copy()
    updated_log = list(suppression_log)
    run_id = str(uuid.uuid4())[:8]

    if not isinstance(protected_df, pd.DataFrame):
        return protected_df, updated_log

    # Identify count columns (may include object-dtype cols upcast during primary suppression)
    numeric_cols = _find_count_columns(protected_df)

    # Identify primarily-suppressed cells by index+column
    primary_cells = set()
    for entry in suppression_log:
        if entry.get("source") == "primary":
            primary_cells.add(entry.get("cell", ""))

    complementary_added = set()  # Track cells we already suppressed to avoid duplicates

    # For each row, check if primary suppression created reconstruction risk.
    # Risk exists when exactly one cell is suppressed in a row and at least one
    # cell remains visible (making subtraction possible). If 2+ cells are
    # suppressed, the system is underdetermined and no single value can be
    # reconstructed.
    for idx in protected_df.index:
        # Find suppressed cells in this row
        row_primary_cells = []
        row_visible_numeric = []

        for col in numeric_cols:
            val = protected_df.at[idx, col]
            cell_id = f"({idx}, {col})"
            if cell_id in primary_cells:
                row_primary_cells.append(col)
            elif isinstance(val, (int, float, np.integer, np.floating)):
                row_visible_numeric.append((col, float(val)))

        # Only suppress when exactly one cell is suppressed (creates reconstruction risk)
        if len(row_primary_cells) == 1 and row_visible_numeric:
            # Sort visible cells by value (ascending) to suppress the smallest
            # non-suppressed cell, minimising data loss per D-03
            row_visible_numeric.sort(key=lambda x: x[1])

            # Suppress the smallest non-suppressed cell in this row
            target_col, target_val = row_visible_numeric[0]
            cell_target = f"({idx}, {target_col})"

            if cell_target not in primary_cells and cell_target not in complementary_added:
                protected_df.at[idx, target_col] = SUPPRESSION_MARKER
                complementary_added.add(cell_target)
                updated_log.append({
                    "cell": cell_target,
                    "reason": "privacy",
                    "source": "complementary",
                    "run_id": run_id,
                    "original_value": target_val,
                })

    # Also check column-wise risk for completeness
    for col in numeric_cols:
        col_primary_cells = []
        col_visible_numeric = []

        for idx in protected_df.index:
            val = protected_df.at[idx, col]
            cell_id = f"({idx}, {col})"
            if cell_id in primary_cells:
                col_primary_cells.append(idx)
            elif isinstance(val, (int, float, np.integer, np.floating)):
                col_visible_numeric.append((idx, float(val)))

        if len(col_primary_cells) == 1 and col_visible_numeric:
            col_visible_numeric.sort(key=lambda x: x[1])
            target_idx, target_val = col_visible_numeric[0]
            cell_target = f"({target_idx}, {col})"

            if cell_target not in primary_cells and cell_target not in complementary_added:
                protected_df.at[target_idx, col] = SUPPRESSION_MARKER
                complementary_added.add(cell_target)
                updated_log.append({
                    "cell": cell_target,
                    "reason": "privacy",
                    "source": "complementary",
                    "run_id": run_id,
                    "original_value": target_val,
                })

    return protected_df, updated_log


def check_disclosure_risk(df, suppression_log: list) -> dict:
    """Check whether remaining visible cells enable reverse-calculation of suppressed values.

    Args:
        df: DataFrame after primary suppression.
        suppression_log: Primary suppression log from suppress_table().

    Returns:
        Dict with keys:
            at_risk_cells (list): descriptions of cells at risk.
            risk_level (str): one of "none", "low", "high".
            complementary_suppression_required (bool): whether additional suppression is needed.
    """
    if not isinstance(df, pd.DataFrame):
        return {
            "at_risk_cells": [],
            "risk_level": "none",
            "complementary_suppression_required": False,
        }

    numeric_cols = _find_count_columns(df)

    # Build a set of ALL suppressed cells by checking the DataFrame for the
    # SUPPRESSION_MARKER (catches both primary and complementary suppression)
    all_suppressed_cells = set()
    for idx in df.index:
        for col in numeric_cols:
            val = df.at[idx, col]
            if isinstance(val, str) and val == SUPPRESSION_MARKER:
                all_suppressed_cells.add(f"({idx}, {col})")

    at_risk = []

    # Row-wise risk: reconstruction by subtraction is possible when there is
    # EXACTLY ONE suppressed count cell in a row and at least one visible cell
    # (the total is known). When there are 2+ suppressed cells in a row, the
    # system is underdetermined (multiple unknowns, single equation) and no
    # single cell can be recovered with certainty.
    for idx in df.index:
        row_suppressed = []
        row_visible = []

        for col in numeric_cols:
            val = df.at[idx, col]
            cell_id = f"({idx}, {col})"
            if cell_id in all_suppressed_cells:
                row_suppressed.append(col)
            elif isinstance(val, (int, float, np.integer, np.floating)):
                row_visible.append(col)

        # Risk only if exactly one count cell is suppressed and at least one
        # other cell is visible (making subtraction possible). With 2+ suppressed
        # cells, individual values cannot be recovered.
        if len(row_suppressed) == 1 and len(row_visible) >= 1:
            at_risk.append({
                "row": str(idx),
                "suppressed_cells": row_suppressed,
                "visible_siblings": row_visible,
                "disclosure_path": "single suppressed cell recoverable by subtraction from visible cells or total",
            })

    # Column-wise risk: analogous check
    for col in numeric_cols:
        col_suppressed = []
        col_visible = []
        for idx in df.index:
            val = df.at[idx, col]
            cell_id = f"({idx}, {col})"
            if cell_id in all_suppressed_cells:
                col_suppressed.append(str(idx))
            elif isinstance(val, (int, float, np.integer, np.floating)):
                col_visible.append(str(idx))
        if len(col_suppressed) == 1 and len(col_visible) >= 1:
            at_risk.append({
                "column": col,
                "suppressed_cells": col_suppressed,
                "visible_siblings": col_visible,
                "disclosure_path": "single suppressed cell recoverable by subtraction",
            })

    complementary_needed = len(at_risk) > 0

    if complementary_needed:
        risk_level = "high" if len(at_risk) > 2 else "low"
    else:
        risk_level = "none"

    return {
        "at_risk_cells": at_risk,
        "risk_level": risk_level,
        "complementary_suppression_required": complementary_needed,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Apply secondary complementary suppression to GESI tables.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python complementary_suppression.py --input suppressed.json "
            "--log suppression_log.json --output protected.json\n"
        ),
    )
    parser.add_argument("--input", required=True,
                        help="Path to primarily-suppressed table (JSON or CSV)")
    parser.add_argument("--log", required=True,
                        help="Path to primary suppression log JSON from small_cell_suppression.py")
    parser.add_argument("--output", default=None,
                        help="Optional path to write protected table JSON (default: stdout)")
    parser.add_argument("--updated-log", dest="updated_log", default=None,
                        help="Optional path to write updated suppression log JSON")
    parser.add_argument("--workspace", default=None,
                        help="Optional workspace path for logging warnings")

    args = parser.parse_args()

    # Load input file
    input_path = pathlib.Path(args.input)
    if input_path.suffix == ".csv":
        loaded_df = pd.read_csv(str(input_path))
    else:
        loaded_df = pd.read_json(str(input_path))

    # Load primary suppression log
    log_path = pathlib.Path(args.log)
    with open(str(log_path), "r") as f:
        suppression_log = json.load(f)

    protected_df, updated_log = apply_complementary_suppression(loaded_df, suppression_log)

    output_data = json.loads(protected_df.to_json(orient="index", default_handler=str))

    if args.output:
        output_path = pathlib.Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(output_data, indent=2, default=str))
        print(f"Protected table written to {args.output}")
    else:
        print(json.dumps(output_data, indent=2, default=str))

    log_output = json.dumps(updated_log, indent=2, default=str)
    if args.updated_log:
        pathlib.Path(args.updated_log).write_text(log_output)
        print(f"Updated suppression log written to {args.updated_log}")
    else:
        sys.stderr.write(f"Updated suppression log: {len(updated_log)} entries\n")


if __name__ == "__main__":
    main()

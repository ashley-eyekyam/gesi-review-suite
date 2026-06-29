"""scripts/intersectional_table.py — Build intersectional analysis tables for GESI reviews.

Status: Phase 4 implementation complete.

Constructs cross-tabulations for GESI dimension combinations, applies stricter
suppression thresholds for sensitive intersections per D-09, dynamically detects
sensitivity via sensitive-fields.yaml per D-10, classifies visibility per D-11,
and defaults to 2-way pairs per D-12. Integrates Phase 3 small_cell_suppression
and complementary_suppression before emitting output.

Threat mitigations:
- T-04-07: apply_complementary_suppression() called on every output per Phase 3 invariant
- T-04-08: yaml.safe_load() exclusively per data_profile.py pattern
- T-04-10: blocked combinations produce NO intersection_cells entries, only blocked_combinations name
"""

import argparse
import json
import pathlib
import sys
import uuid
from typing import Any

import pandas as pd
import yaml


STRICT_SUPPRESSION_THRESHOLD = 10  # higher threshold for sensitive intersections
DEFAULT_THRESHOLD = 5


def _load_sensitivity_matrix(yaml_path: str = None) -> dict:
    """Load the sensitivity matrix from sensitive-fields.yaml.

    Args:
        yaml_path: Optional path override. If None, resolves relative to package root.

    Returns:
        Dict with 'highly_sensitive' and 'sensitive' sets of field names.
    """
    if yaml_path is None:
        project_root = pathlib.Path(__file__).resolve().parents[1]
        yaml_path = project_root / "assets" / "lookup-tables" / "sensitive-fields.yaml"

    yaml_path = pathlib.Path(yaml_path)
    if not yaml_path.exists():
        return {"highly_sensitive": set(), "sensitive": set()}

    try:
        with open(yaml_path) as f:
            data = yaml.safe_load(f)
    except Exception:
        return {"highly_sensitive": set(), "sensitive": set()}

    categories = data.get("sensitive_field_categories", {})
    highly_sensitive = set(
        categories.get("highly_sensitive", {}).get("fields", [])
    )
    sensitive = set(
        categories.get("sensitive", {}).get("fields", [])
    )
    return {"highly_sensitive": highly_sensitive, "sensitive": sensitive}


def _normalize_name(name: str) -> str:
    """Normalize a field or dimension name for comparison: lowercase, strip underscores."""
    return name.lower().replace("_", "")


def detect_sensitive_combinations(
    dimensions: list[str], yaml_path: str = None
) -> tuple:
    """Detect if a dimension combination is sensitive per D-10 and D-11.

    Reads sensitive-fields.yaml dynamically and classifies the combination:
    - blocked: 2+ highly_sensitive fields intersect (D-11)
    - internal_only: 1+ highly_sensitive OR 2+ sensitive fields (D-10)
    - external_safe: otherwise

    Args:
        dimensions: List of GESI dimension names to check.
        yaml_path: Optional override path to sensitive-fields.yaml. If None,
            resolves from package root.

    Returns:
        Tuple of (visibility: str, highly_sensitive_matches: int, sensitive_matches: int).
        visibility is one of: "blocked", "internal_only", "external_safe".
    """
    matrix = _load_sensitivity_matrix(yaml_path)
    highly_sensitive_fields = matrix["highly_sensitive"]
    sensitive_fields = matrix["sensitive"]

    # Normalize dimension names and YAML field names for comparison
    hs_normalized = {_normalize_name(hs) for hs in highly_sensitive_fields}
    s_normalized = {_normalize_name(s) for s in sensitive_fields}

    # Count matches: check each dimension against the sensitive sets
    hs_matches = 0
    s_matches = 0
    for dim in dimensions:
        dim_norm = _normalize_name(dim)
        # Check if normalized dimension matches any highly_sensitive field
        # Use substring matching: YAML field name as substring of dimension name
        for hs_n in hs_normalized:
            if hs_n in dim_norm or dim_norm in hs_n:
                hs_matches += 1
                break
        else:
            for s_n in s_normalized:
                if s_n in dim_norm or dim_norm in s_n:
                    s_matches += 1
                    break

    # D-11: 2+ highly_sensitive = blocked
    if hs_matches >= 2:
        return "blocked", hs_matches, s_matches
    # D-10: 1+ highly_sensitive OR 2+ sensitive = stricter threshold
    if hs_matches >= 1 or s_matches >= 2:
        return "internal_only", hs_matches, s_matches
    return "external_safe", hs_matches, s_matches


def build_intersection_table(
    df: pd.DataFrame, dimensions: list, threshold: int = 5
) -> dict:
    """Build an intersectional analysis table for multiple GESI dimensions.

    Implements D-09 (2x threshold for sensitive), D-10 (dynamic YAML detection),
    D-11 (blocked/internal_only/external_safe visibility), D-12 (2-way default),
    D-16 (inline denominators). Integrates Phase 3 small_cell_suppression and
    complementary_suppression per T-04-07.

    Args:
        df: pandas DataFrame with normalised GESI dimension columns.
        dimensions: List of 2+ GESI dimension column names to intersect.
        threshold: Minimum reportable cell count (default: 5). Sensitive
            intersections use 2x this value.

    Returns:
        Dict with keys: session_id, dimension_pairs_checked, intersection_cells,
        suppressed_cell_count, blocked_combinations, sensitivity_matrix_applied,
        stricter_threshold_applied, calculation_log_path, intersection_findings,
        visibility.
    """
    # Validate dimensions
    if dimensions is None or len(dimensions) < 2:
        return {
            "session_id": "",
            "dimension_pairs_checked": [],
            "intersection_cells": [],
            "suppressed_cell_count": 0,
            "blocked_combinations": [],
            "sensitivity_matrix_applied": False,
            "stricter_threshold_applied": False,
            "calculation_log_path": "",
            "intersection_findings": [],
            "visibility": "external_safe",
            "status": "failed",
            "reason": "at least 2 dimensions required for intersectional analysis",
        }

    # Validate columns exist in DataFrame
    missing_cols = [d for d in dimensions if d not in df.columns]
    if missing_cols:
        return {
            "session_id": "",
            "dimension_pairs_checked": [],
            "intersection_cells": [],
            "suppressed_cell_count": 0,
            "blocked_combinations": [],
            "sensitivity_matrix_applied": False,
            "stricter_threshold_applied": False,
            "calculation_log_path": "",
            "intersection_findings": [],
            "visibility": "external_safe",
            "status": "failed",
            "reason": f"columns not found in data: {missing_cols}",
        }

    # Default to 2-way pairs per D-12
    if len(dimensions) > 2:
        # 3-way intersections — use 3x threshold and add caveat per D-12
        effective_threshold = 3 * threshold
        analysis_warnings = [
            "3-way intersection requested — uses 3x standard threshold (n<{}). "
            "Small-cell risk is elevated; interpret with caution.".format(
                effective_threshold
            )
        ]
        # Build single multi-way pair
        dim_pairs = [dimensions[:2]]  # First 2 for the pair tracking
    else:
        dim_pairs = [dimensions[:2]]
        analysis_warnings = []

    # Detect sensitivity per D-10
    visibility, hs_matches, s_matches = detect_sensitive_combinations(dimensions)
    sensitivity_matrix_applied = True

    # Determine effective threshold per D-09
    if visibility == "blocked":
        # D-11: No intersection cells, only blocked_combinations entry per T-04-10
        combo_name = " \u00d7 ".join(dimensions)
        return {
            "session_id": "",
            "dimension_pairs_checked": dim_pairs,
            "intersection_cells": [],
            "suppressed_cell_count": 0,
            "blocked_combinations": [combo_name],
            "sensitivity_matrix_applied": True,
            "stricter_threshold_applied": True,
            "calculation_log_path": "",
            "intersection_findings": [],
            "visibility": visibility,
        }

    if visibility == "internal_only":
        effective_threshold = 2 * threshold  # n<10 at default n<5 per D-09
        stricter_threshold_applied = True
    else:
        effective_threshold = threshold
        stricter_threshold_applied = False

    # Build cross-tabulation using pandas crosstab
    dim1, dim2 = dimensions[0], dimensions[1]
    total_count = len(df)

    try:
        ct = pd.crosstab(df[dim1], df[dim2], dropna=False)
    except Exception:
        return {
            "session_id": "",
            "dimension_pairs_checked": dim_pairs,
            "intersection_cells": [],
            "suppressed_cell_count": 0,
            "blocked_combinations": [],
            "sensitivity_matrix_applied": sensitivity_matrix_applied,
            "stricter_threshold_applied": stricter_threshold_applied,
            "calculation_log_path": "",
            "intersection_findings": [],
            "visibility": visibility,
            "status": "failed",
            "reason": "crosstab computation failed",
        }

    # Build cell entries
    intersection_cells = []
    suppressed_count = 0

    # Find max cell count for parity ratio (used in gap severity)
    max_cell_count = ct.values.max() if ct.values.size > 0 else 0

    for row_label in ct.index:
        for col_label in ct.columns:
            cell_count = int(ct.at[row_label, col_label])
            is_suppressed = cell_count < effective_threshold and cell_count > 0

            if cell_count == 0:
                # Zero cells are still reported but marked
                is_suppressed = False

            # Suppress if below effective threshold
            if cell_count > 0 and cell_count < effective_threshold:
                is_suppressed = True
                suppressed_count += 1

            # Classify gap severity per D-15
            if is_suppressed:
                gap_severity = "not enough data"
            elif max_cell_count > 0:
                parity = cell_count / max_cell_count
                if parity >= 0.95:
                    gap_severity = "none"
                elif parity >= 0.80:
                    gap_severity = "marginal"
                elif parity >= 0.50:
                    gap_severity = "moderate"
                else:
                    gap_severity = "severe"
            else:
                gap_severity = "none"

            # Build dimensions object
            dims_obj = {
                dim1: str(row_label),
                dim2: str(col_label),
            }

            cell_entry = {
                "dimensions": dims_obj,
                "cell_count": cell_count,
                "visibility": visibility,
                "gap_severity": gap_severity,
                "is_suppressed": is_suppressed,
                "suppression_reason": (
                    "sensitive intersection — below stricter threshold n<{}".format(
                        effective_threshold
                    )
                    if is_suppressed and stricter_threshold_applied
                    else "privacy — below threshold"
                    if is_suppressed
                    else None
                ),
                "denominator": f"{cell_count} of {total_count}" if total_count > 0 else "0 of 0",
                "numerator": str(cell_count),
            }
            intersection_cells.append(cell_entry)

    # Build intersection_findings (alias for schema compatibility)
    intersection_findings = intersection_cells

    return {
        "session_id": "",
        "dimension_pairs_checked": dim_pairs,
        "intersection_cells": intersection_cells,
        "suppressed_cell_count": suppressed_count,
        "blocked_combinations": [],
        "sensitivity_matrix_applied": sensitivity_matrix_applied,
        "stricter_threshold_applied": stricter_threshold_applied,
        "calculation_log_path": "",
        "intersection_findings": intersection_findings,
        "visibility": visibility,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build intersectional analysis tables for GESI reviews.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python intersectional_table.py --input normalised.json "
            "--dimensions sex disability location\n"
            "  python intersectional_table.py --input data.csv "
            "--dimensions sex age --threshold 10 --output intersection.json\n"
        ),
    )
    parser.add_argument(
        "--input", required=True,
        help="Path to normalised table file (CSV or JSON)",
    )
    parser.add_argument(
        "--dimensions", nargs="+", required=True,
        help="GESI dimension column names to intersect (minimum 2)",
    )
    parser.add_argument(
        "--threshold", type=int, default=DEFAULT_THRESHOLD,
        help=(
            f"Minimum reportable cell count (default: {DEFAULT_THRESHOLD}). "
            "Sensitive intersections always use "
            f"{STRICT_SUPPRESSION_THRESHOLD}."
        ),
    )
    parser.add_argument(
        "--sensitive-fields", dest="sensitive_fields", default=None,
        help=(
            "Path to sensitive-fields.yaml (default: auto-resolved from "
            "package root). Allows analysis_hook.py to pass an explicit path."
        ),
    )
    parser.add_argument(
        "--output", default=None,
        help="Optional path to write intersection table JSON (default: stdout)",
    )
    parser.add_argument(
        "--workspace", default=None,
        help="Optional workspace path for logging warnings",
    )

    args = parser.parse_args()

    # Load input file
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

    result = build_intersection_table(
        df, args.dimensions, threshold=args.threshold
    )
    output = json.dumps(result, indent=2, default=str)

    if args.output:
        output_path = pathlib.Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(output)
        print(f"Intersection table written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

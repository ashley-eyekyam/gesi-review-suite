"""scripts/equity_gap.py — Calculate equity gaps and parity ratios from GESI group counts.

Status: Phase 4 implementation complete.

Computes parity ratios, gap severity classification, and equity gap detection from
a structured counts dict produced by group_counts.py. Used by the equity analyser
stage to identify which groups are under-reached or disadvantaged.

Implements D-05 (largest-group baseline), D-06 (four-tier gap severity),
D-08 (zero-baseline guard), D-15 (suppression-override priority),
and D-16 (inline denominators).
"""

import argparse
import json
import pathlib
import sys
from typing import Any


def calculate_parity_ratio(
    group_count: int, baseline_count: int, total_count: int
) -> tuple:
    """Calculate the parity ratio for a group relative to a baseline.

    Args:
        group_count: Count for the group being evaluated.
        baseline_count: Count for the baseline reference group.
        total_count: Total count across all groups.

    Returns:
        Tuple of (parity_ratio: float | None, error: str | None).
        None parity_ratio signals a skipped calculation with an error string per D-08.

        Guards (D-08):
        - baseline_count == 0 → (None, "skipped — baseline group has zero count")
        - total_count == 0 → (None, "skipped — no population data")
        - baseline_rate == 0 → (None, "skipped — baseline rate is zero")
        - Normal case: group_rate / baseline_rate where both rates are relative to total_count.
    """
    if total_count == 0:
        return None, "skipped — no population data"
    if baseline_count == 0:
        return None, "skipped — baseline group has zero count"

    group_rate = group_count / total_count
    baseline_rate = baseline_count / total_count

    if baseline_rate == 0:
        return None, "skipped — baseline rate is zero"

    return group_rate / baseline_rate, None


def classify_gap_severity(
    parity_ratio: float | None, is_suppressed: bool, threshold: int = 5
) -> str:
    """Classify gap severity per D-06 (four-tier) and D-15 (suppression override priority).

    Args:
        parity_ratio: The calculated parity ratio (None if skipped).
        is_suppressed: Whether the cell/group has been suppressed.
        threshold: Suppression threshold (unused currently, reserved for future).

    Returns:
        One of: "none", "marginal", "moderate", "severe", "not enough data".

        D-15: is_suppressed=True always returns "not enough data" before evaluating ratio.
        D-06 tiers: none >=0.95, marginal 0.80-0.94, moderate 0.50-0.79, severe <0.50.
    """
    if is_suppressed:
        return "not enough data"
    if parity_ratio is None:
        return "not enough data"
    if parity_ratio >= 0.95:
        return "none"
    if parity_ratio >= 0.80:
        return "marginal"
    if parity_ratio >= 0.50:
        return "moderate"
    return "severe"


def calculate_equity_gaps(counts: dict, baseline_group: str = None) -> dict:
    """Calculate equity gaps and parity ratios from GESI group counts.

    Implements D-05 (largest-group baseline), D-07 (indicator-availability awareness),
    D-08 (zero-baseline dimension skipping), D-16 (inline denominators).

    Args:
        counts: Dict as returned by group_counts.count_groups(), containing
            "dimensions" (list), "total_count" (int), "groups" (list of dicts
            with group_label, count, percentage, is_suppressed), and
            "suppression_applied" (bool).
        baseline_group: Optional group_label string to use as the reference group
            for parity ratio calculation. If None, the largest group (by count) is
            used per D-05.

    Returns:
        Dict with keys:
            baseline_group (str), equity_gaps (list of dicts with dimension,
            indicator, group_label, count, parity_ratio, gap_severity,
            baseline_group, is_suppressed, denominator, numerator),
            groups (list — the original group list),
            calculation_log_path (str — placeholder; analysis_hook fills final path),
            suppression_applied (bool), skipped_dimensions (list of str per D-08),
            analysis_warnings (list of str).
    """
    # Extract inputs from counts dict
    dimensions = counts.get("dimensions", [])
    total_count = counts.get("total_count", 0)
    groups = counts.get("groups", [])
    suppression_applied = counts.get("suppression_applied", False)

    # Determine primary dimension name
    dimension = dimensions[0] if dimensions else "unknown"

    # D-08: zero-total population — skip entirely
    if total_count == 0 or len(groups) == 0:
        return {
            "baseline_group": "",
            "equity_gaps": [],
            "groups": groups,
            "calculation_log_path": "",
            "suppression_applied": suppression_applied,
            "skipped_dimensions": [
                "skipped — no population data" if total_count == 0
                else "skipped — no groups available"
            ],
            "analysis_warnings": [],
        }

    # Determine baseline per D-05
    if baseline_group is not None:
        baseline_label = baseline_group
    else:
        # Auto-select: largest group by count (handle ties with first max)
        max_count = -1
        baseline_label = ""
        for g in groups:
            cnt = g.get("count", 0)
            if isinstance(cnt, str):
                cnt = 0
            if cnt > max_count:
                max_count = cnt
                baseline_label = g.get("group_label", "")

    # Find the baseline group entry to get baseline_count
    baseline_entry = None
    for g in groups:
        if g.get("group_label") == baseline_label:
            baseline_entry = g
            break

    if baseline_entry is None and groups:
        # Fallback: use first group as baseline
        baseline_entry = groups[0]
        baseline_label = baseline_entry.get("group_label", "")

    baseline_count = baseline_entry.get("count", 0) if baseline_entry else 0
    if isinstance(baseline_count, str):
        baseline_count = 0

    # Build equity gap entries
    equity_gaps = []
    skipped_dims = []
    analysis_warnings = []

    all_zero = all(
        (g.get("count", 0) == 0 or isinstance(g.get("count"), str))
        for g in groups
    )

    if all_zero:
        skipped_dims.append(
            f"skipped — all groups have zero count for dimension '{dimension}'"
        )
        return {
            "baseline_group": baseline_label,
            "equity_gaps": [],
            "groups": groups,
            "calculation_log_path": "",
            "suppression_applied": suppression_applied,
            "skipped_dimensions": skipped_dims,
            "analysis_warnings": ["no population data available for any group"],
        }

    for group in groups:
        group_count = group.get("count", 0)
        if isinstance(group_count, str):
            group_count = 0
        is_suppressed = group.get("is_suppressed", False)
        group_label = group.get("group_label", "")

        # Calculate parity ratio
        parity_ratio, error = calculate_parity_ratio(
            group_count, baseline_count, total_count
        )

        # Classify gap severity
        severity = classify_gap_severity(parity_ratio, is_suppressed)

        # Build inline denominator per D-16
        denominator = f"{group_count} of {total_count}"
        numerator = str(group_count)

        gap_entry = {
            "dimension": dimension,
            "indicator": "count",
            "group_label": group_label,
            "count": group_count,
            "parity_ratio": parity_ratio,
            "gap_severity": severity,
            "baseline_group": baseline_label,
            "is_suppressed": is_suppressed,
            "denominator": denominator,
            "numerator": numerator,
        }
        equity_gaps.append(gap_entry)

    # D-04: single-dimension warning
    if len(dimensions) == 1:
        analysis_warnings.append(
            "single-dimension reporting may mask intersectional patterns"
        )

    return {
        "baseline_group": baseline_label,
        "equity_gaps": equity_gaps,
        "groups": groups,
        "calculation_log_path": "",
        "suppression_applied": suppression_applied,
        "skipped_dimensions": skipped_dims,
        "analysis_warnings": analysis_warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Calculate equity gaps and parity ratios from GESI group counts.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python equity_gap.py --input counts.json\n"
            "  python equity_gap.py --input counts.json "
            "--baseline 'sex=female' --output gaps.json\n"
        ),
    )
    parser.add_argument(
        "--input", required=True,
        help="Path to group counts JSON from group_counts.py"
    )
    parser.add_argument(
        "--baseline", default=None,
        help="Baseline group identifier for parity ratio (e.g., 'sex=female')"
    )
    parser.add_argument(
        "--output", default=None,
        help="Optional path to write equity gaps JSON (default: stdout)"
    )
    parser.add_argument(
        "--workspace", default=None,
        help="Optional workspace path for logging warnings"
    )

    args = parser.parse_args()

    # Load input counts JSON
    input_path = pathlib.Path(args.input)
    if not input_path.exists():
        sys.stderr.write(f"Error: input file not found: {args.input}\n")
        sys.exit(1)

    try:
        counts = json.loads(input_path.read_text())
    except (json.JSONDecodeError, OSError) as exc:
        sys.stderr.write(f"Error: failed to read counts JSON: {exc}\n")
        sys.exit(1)

    result = calculate_equity_gaps(counts, baseline_group=args.baseline)
    output = json.dumps(result, indent=2)

    if args.output:
        output_path = pathlib.Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(output)
        print(f"Equity gaps written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

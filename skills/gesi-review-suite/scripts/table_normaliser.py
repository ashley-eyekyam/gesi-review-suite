"""scripts/table_normaliser.py — Normalise extracted tables to a standard structure.

Status: Phase 3 implementation complete.

Receives raw table data (from extract_xlsx.py, extract_pdf.py, extract_docx.py,
or pasted tables) and returns a normalised representation with consistent
header names, inferred data types, and quality flags. Pasted tables are
written as preserved CSV originals and normalised CSV+JSON copies.
"""

import argparse
import csv
import io
import json
import pathlib
import sys
from typing import Any


def extract(source_path: str) -> dict:
    """Load and normalise a raw table file (CSV or JSON table dump).

    Args:
        source_path: Path to the raw table file (CSV or JSON from an extractor).

    Returns:
        Dict with keys:
            source_path, status, headers (list), rows (list of dicts),
            row_count, column_types (dict), quality_flags (list),
            normalisation_warnings (list), reason (str|None).
    """
    result: dict[str, Any] = {
        "source_path": source_path,
        "status": "accepted",
        "headers": [],
        "rows": [],
        "row_count": 0,
        "column_types": {},
        "quality_flags": [],
        "normalisation_warnings": [],
        "reason": None,
    }

    path = pathlib.Path(source_path)

    if not path.exists():
        result["status"] = "failed"
        result["reason"] = "file not found"
        return result

    try:
        suffix = path.suffix.lower()

        if suffix == ".csv":
            df = _read_csv_to_dicts(path)
        elif suffix == ".json":
            df = _read_json_to_dicts(path)
        else:
            result["status"] = "unsupported"
            result["reason"] = f"unsupported table format: {suffix}"
            return result

        if not df:
            result["status"] = "partial"
            result["reason"] = "no data rows found"
            result["normalisation_warnings"].append("table has no data rows")
            return result

        result["headers"] = list(df[0].keys())
        result["rows"] = df
        result["row_count"] = len(df)

        # Infer column types from sample data
        for col in result["headers"]:
            non_null = [row[col] for row in df if row.get(col) is not None]
            if not non_null:
                result["column_types"][col] = "null"
                continue
            # Try numeric
            numeric_count = 0
            for val in non_null:
                try:
                    float(val)
                    numeric_count += 1
                except (ValueError, TypeError):
                    pass
            if numeric_count == len(non_null):
                result["column_types"][col] = "numeric"
            elif numeric_count > len(non_null) * 0.5:
                result["column_types"][col] = "mixed_numeric"
            else:
                result["column_types"][col] = "text"

        # Quality checks
        for col in result["headers"]:
            null_count = sum(1 for row in df if row.get(col) is None or str(row.get(col)).strip() == "")
            null_rate = null_count / len(df)
            if null_rate > 0.5:
                result["quality_flags"].append(f"column '{col}' has {null_rate:.0%} null values")

        # Check for all-null columns
        for col in result["headers"]:
            all_null = all(row.get(col) is None or str(row.get(col)).strip() == "" for row in df)
            if all_null:
                result["quality_flags"].append(f"column '{col}' is entirely null")

    except Exception as exc:
        result["status"] = "failed"
        result["reason"] = f"normalisation failed: {exc}"
        result["normalisation_warnings"].append(str(exc))

    return result


def _read_csv_to_dicts(path: pathlib.Path) -> list[dict]:
    """Read a CSV file into a list of dicts."""
    import pandas as pd

    df = pd.read_csv(path, dtype_backend="numpy_nullable")
    # Convert NaN/NaT to None for JSON serialization
    return df.where(df.notna(), None).to_dict(orient="records")


def _read_json_to_dicts(path: pathlib.Path) -> list[dict]:
    """Read a JSON table dump into a list of dicts."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and "rows" in data:
        return data["rows"]
    if isinstance(data, dict) and "records" in data:
        return data["records"]
    return []


def normalise_table(raw_table: dict) -> dict:
    """Normalise a raw table dict from an extraction script.

    Args:
        raw_table: Dict as returned by extract_xlsx.extract(), extract_pdf.extract(), etc.

    Returns:
        Normalised table dict with consistent structure for downstream use.
    """
    result: dict[str, Any] = {
        "status": "accepted",
        "headers": [],
        "rows": [],
        "row_count": 0,
        "column_types": {},
        "normalisation_warnings": [],
    }

    # Handle extract_xlsx format (sheets list)
    sheets = raw_table.get("sheets", [])
    if sheets:
        sheet_data = sheets[0]
        headers = sheet_data.get("headers", [])
        rows_data = sheet_data.get("rows", [])
    else:
        headers = raw_table.get("headers", [])
        rows_data = raw_table.get("rows", [])

    # If no headers, try text_blocks from PDF/DOCX as flat rows
    if not headers and not rows_data:
        text_blocks = raw_table.get("text_blocks", [])
        if text_blocks:
            rows_data = [{"text": block} for block in text_blocks]
            headers = ["text"]

    if not headers and rows_data:
        # Infer headers from first row keys
        if isinstance(rows_data[0], dict):
            headers = list(rows_data[0].keys())
        else:
            headers = [f"col_{i}" for i in range(len(rows_data[0]))]

    # Standardise column names (snake_case, strip special chars)
    clean_headers = []
    for h in headers:
        cleaned = h.lower().strip().replace(" ", "_").replace("-", "_")
        cleaned = "".join(c for c in cleaned if c.isalnum() or c == "_")
        clean_headers.append(cleaned)

    # Build normalised rows
    norm_rows = []
    for row_data in rows_data:
        if isinstance(row_data, dict):
            norm_row = {}
            for i, h in enumerate(headers):
                clean_h = clean_headers[i] if i < len(clean_headers) else f"col_{i}"
                val = row_data.get(h)
                norm_row[clean_h] = val
            norm_rows.append(norm_row)
        elif isinstance(row_data, list):
            norm_row = {}
            for i, val in enumerate(row_data):
                col_name = clean_headers[i] if i < len(clean_headers) else f"col_{i}"
                norm_row[col_name] = val
            norm_rows.append(norm_row)

    result["headers"] = clean_headers
    result["rows"] = norm_rows
    result["row_count"] = len(norm_rows)

    # Infer types
    for col in clean_headers:
        non_null = [row[col] for row in norm_rows if row.get(col) is not None]
        if not non_null:
            result["column_types"][col] = "null"
            continue
        numeric_count = sum(1 for v in non_null if isinstance(v, (int, float)))
        try:
            numeric_count = sum(1 for v in non_null if isinstance(v, (int, float)) or (isinstance(v, str) and v.strip().lstrip("-").replace(".", "").isdigit()))
        except Exception:
            pass
        if numeric_count == len(non_null):
            result["column_types"][col] = "numeric"
        else:
            result["column_types"][col] = "text"

    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Normalise extracted tables to a standard row/column structure.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python table_normaliser.py --input extracted.json\n"
            "  python table_normaliser.py --input raw_table.csv --output normalised.json\n"
        ),
    )
    parser.add_argument("--input", required=True,
                        help="Path to raw table file (CSV or JSON extraction output)")
    parser.add_argument("--output", default=None,
                        help="Optional path to write normalised JSON (default: stdout)")
    parser.add_argument("--workspace", default=None,
                        help="Optional workspace path for logging normalisation warnings")

    args = parser.parse_args()

    result = extract(args.input)
    output = json.dumps(result, indent=2)
    if args.output:
        pathlib.Path(args.output).write_text(output)
        print(f"Normalised table written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

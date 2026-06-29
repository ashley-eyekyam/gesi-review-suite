"""scripts/extract_xlsx.py — Extract tabular data from XLSX, XLS, ODS, or CSV files.

Status: Phase 3 implementation complete.

Uses openpyxl (for XLSX), xlrd (for legacy .xls), or pandas/odfpy (for ODS/CSV)
to extract sheet data as structured row/column dicts. Returns a normalised
extraction dict for downstream profiling and mapping.
"""

import argparse
import json
import pathlib
import sys
from typing import Any


SUPPORTED_FORMATS = [".xlsx", ".xls", ".ods", ".csv"]


def _extract_xlsx(path: pathlib.Path) -> dict:
    """Extract data from .xlsx using openpyxl."""
    import openpyxl

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    sheets = []
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows = []
        headers = []
        for row_idx, row in enumerate(ws.iter_rows(values_only=True)):
            row_values = [cell if cell is not None else None for cell in row]
            if row_idx == 0:
                headers = [str(v) if v is not None else f"col_{j}" for j, v in enumerate(row_values)]
            else:
                row_dict = {}
                for j, val in enumerate(row_values):
                    key = headers[j] if j < len(headers) else f"col_{j}"
                    row_dict[key] = val
                if any(v is not None for v in row_values):
                    rows.append(row_dict)
        sheets.append({
            "name": sheet_name,
            "headers": headers,
            "row_count": len(rows),
            "rows": rows,
        })
    wb.close()
    return {
        "sheets": sheets,
        "extraction_method": "openpyxl",
    }


def _extract_xls(path: pathlib.Path) -> dict:
    """Extract data from legacy .xls using xlrd."""
    import xlrd

    wb = xlrd.open_workbook(str(path))
    sheets = []
    for sheet_idx in range(wb.nsheets):
        ws = wb.sheet_by_index(sheet_idx)
        headers = []
        rows = []
        for row_idx in range(ws.nrows):
            row_values = [ws.cell_value(row_idx, col_idx) for col_idx in range(ws.ncols)]
            if row_idx == 0:
                headers = [str(v) if v else f"col_{j}" for j, v in enumerate(row_values)]
            else:
                row_dict = {}
                for j, val in enumerate(row_values):
                    key = headers[j] if j < len(headers) else f"col_{j}"
                    row_dict[key] = val
                if any(v is not None for v in row_values):
                    rows.append(row_dict)
        sheets.append({
            "name": ws.name,
            "headers": headers,
            "row_count": len(rows),
            "rows": rows,
        })
    return {
        "sheets": sheets,
        "extraction_method": "xlrd",
    }


def _extract_csv(path: pathlib.Path) -> dict:
    """Extract data from CSV using pandas."""
    import pandas as pd

    df = pd.read_csv(path, dtype_backend="numpy_nullable")
    sheets = [{
        "name": path.stem,
        "headers": list(df.columns),
        "row_count": len(df),
        "rows": df.to_dict(orient="records"),
    }]
    return {
        "sheets": sheets,
        "extraction_method": "pandas_csv",
    }


def _extract_ods(path: pathlib.Path) -> dict:
    """Extract data from ODS using pandas with odfpy engine."""
    import pandas as pd

    df = pd.read_excel(path, engine="odf", dtype_backend="numpy_nullable")
    # If ODS has multiple sheets, try reading all
    try:
        xls = pd.ExcelFile(path, engine="odf")
        sheet_names = xls.sheet_names
    except Exception:
        sheet_names = [path.stem]

    sheets = []
    for name in sheet_names:
        try:
            df_sheet = pd.read_excel(path, sheet_name=name, engine="odf",
                                     dtype_backend="numpy_nullable")
        except Exception:
            continue
        sheets.append({
            "name": name,
            "headers": list(df_sheet.columns),
            "row_count": len(df_sheet),
            "rows": df_sheet.to_dict(orient="records"),
        })
    return {
        "sheets": sheets,
        "extraction_method": "pandas_odf",
    }


def extract(source_path: str) -> dict:
    """Extract tabular data from a spreadsheet or CSV file.

    Args:
        source_path: Path to the spreadsheet file to extract from.

    Returns:
        Dict with keys:
            source_path, format, status, sheets (list of dicts with name,
            headers, rows), extraction_method (str), extraction_warnings (list),
            reason (str|None).
    """
    result: dict[str, Any] = {
        "source_path": source_path,
        "format": None,
        "status": "accepted",
        "sheets": [],
        "extraction_method": None,
        "extraction_warnings": [],
        "reason": None,
    }

    path = pathlib.Path(source_path)

    if not path.exists():
        result["status"] = "failed"
        result["reason"] = "file not found"
        return result

    suffix = path.suffix.lower()
    result["format"] = suffix

    if suffix not in SUPPORTED_FORMATS:
        result["status"] = "unsupported"
        result["reason"] = f"unsupported format: {suffix}"
        return result

    try:
        if suffix == ".xlsx":
            extractor_data = _extract_xlsx(path)
        elif suffix == ".xls":
            extractor_data = _extract_xls(path)
        elif suffix == ".ods":
            extractor_data = _extract_ods(path)
        elif suffix == ".csv":
            extractor_data = _extract_csv(path)
        else:
            result["status"] = "unsupported"
            result["reason"] = f"unsupported format: {suffix}"
            return result

        result["sheets"] = extractor_data.get("sheets", [])
        result["extraction_method"] = extractor_data.get("extraction_method")

        if not result["sheets"]:
            result["extraction_warnings"].append("no sheets found in file")

    except Exception as exc:
        result["status"] = "failed"
        result["reason"] = f"extraction failed: {exc}"
        result["extraction_warnings"].append(str(exc))

    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract tabular data from a spreadsheet or CSV file.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python extract_xlsx.py --input data.xlsx\n"
            "  python extract_xlsx.py --input data.csv --output extracted.json\n"
        ),
    )
    parser.add_argument("--input", required=True,
                        help="Path to the spreadsheet or CSV file")
    parser.add_argument("--output", default=None,
                        help="Optional path to write extracted JSON (default: stdout)")
    parser.add_argument("--workspace", default=None,
                        help="Optional workspace path for logging extraction warnings")
    parser.add_argument("--sheet", default=None,
                        help="Sheet name to extract (default: all sheets)")

    args = parser.parse_args()

    result = extract(args.input)
    output = json.dumps(result, indent=2)
    if args.output:
        pathlib.Path(args.output).write_text(output)
        print(f"Extraction written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

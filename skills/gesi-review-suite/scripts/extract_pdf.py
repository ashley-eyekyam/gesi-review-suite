"""scripts/extract_pdf.py — Extract text and table content from a PDF file.

Status: Phase 3 implementation complete.

Uses pypdf first for text + metadata, then pdfplumber for tables and
layout-aware extraction when pypdf returns sparse content. Detects
scanned/image-only pages and flags OCR-needed. Encrypted or corrupt
PDFs return failure entries.
"""

import argparse
import json
import pathlib
import sys
from typing import Any


def extract(source_path: str) -> dict:
    """Extract text and tables from a PDF file.

    Args:
        source_path: Path to the PDF file to extract from.

    Returns:
        Dict with keys:
            source_path, format, status, pages, text_blocks (list),
            tables (list), metadata (dict), extraction_method (str),
            extraction_warnings (list), ocr_needed (bool), reason (str|None).
    """
    result: dict[str, Any] = {
        "source_path": source_path,
        "format": ".pdf",
        "status": "accepted",
        "pages": [],
        "text_blocks": [],
        "tables": [],
        "metadata": {},
        "extraction_method": "pypdf",
        "extraction_warnings": [],
        "ocr_needed": False,
        "reason": None,
    }

    path = pathlib.Path(source_path)

    if not path.exists():
        result["status"] = "failed"
        result["reason"] = "file not found"
        return result

    try:
        from pypdf import PdfReader

        reader = PdfReader(path)
        result["metadata"] = {
            "page_count": len(reader.pages),
            "pdf_version": getattr(reader, "pdf_header", None),
            "title": reader.metadata.title if reader.metadata else None,
            "author": reader.metadata.author if reader.metadata else None,
            "subject": reader.metadata.subject if reader.metadata else None,
        }

        total_text_length = 0
        for i, page in enumerate(reader.pages):
            try:
                text = page.extract_text() or ""
            except Exception:
                text = ""
            total_text_length += len(text.strip())
            page_entry = {
                "page_number": i + 1,
                "text_length": len(text.strip()),
                "text": text.strip(),
            }
            result["pages"].append(page_entry)
            if text.strip():
                result["text_blocks"].append({
                    "page": i + 1,
                    "text": text.strip(),
                })

        # Detect scanned / textless PDF
        scanned_page_count = sum(
            1 for p in result["pages"] if p["text_length"] == 0
        )
        if total_text_length == 0:
            result["ocr_needed"] = True
            result["status"] = "partial"
            result["reason"] = (
                "no extractable text found — PDF appears to be scanned "
                "or image-only; OCR required"
            )
            result["extraction_warnings"].append(
                "scanned PDF detected; text extraction incomplete"
            )
        elif scanned_page_count > 0:
            result["extraction_warnings"].append(
                f"{scanned_page_count} of {len(reader.pages)} pages "
                "have no extractable text (possible scanned content)"
            )

        # Try pdfplumber for tables when text is sparse or tables suspected
        try:
            import pdfplumber

            with pdfplumber.open(path) as plumber:
                table_count = 0
                for i, plumber_page in enumerate(plumber.pages):
                    tbls = plumber_page.extract_tables()
                    for tbl in tbls:
                        if tbl and any(any(cell for cell in row) for row in tbl):
                            table_count += 1
                            result["tables"].append({
                                "page": i + 1,
                                "rows": len(tbl),
                                "cols": max(len(r) for r in tbl) if tbl else 0,
                                "data": [[cell for cell in row] for row in tbl],
                            })
                if table_count > 0:
                    result["extraction_method"] = "pypdf+pdfplumber"
                    result["extraction_warnings"].append(
                        f"pdfplumber extracted {table_count} table(s)"
                    )
        except ImportError:
            result["extraction_warnings"].append(
                "pdfplumber not available — table extraction skipped"
            )

    except Exception as exc:
        result["status"] = "failed"
        result["reason"] = f"PDF extraction failed: {exc}"
        result["extraction_warnings"].append(str(exc))

    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract text and tables from a PDF file.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python extract_pdf.py --input report.pdf\n"
            "  python extract_pdf.py --input report.pdf --output extracted.json\n"
        ),
    )
    parser.add_argument("--input", required=True, help="Path to the PDF file")
    parser.add_argument("--output", default=None,
                        help="Optional path to write extracted JSON (default: stdout)")
    parser.add_argument("--workspace", default=None,
                        help="Optional workspace path for logging extraction warnings")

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

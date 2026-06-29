"""scripts/extract_docx.py — Extract text, tables, and headings from a DOCX file.

Status: Phase 3 implementation complete.

Uses python-docx to extract paragraphs (with heading levels), tables, and
document properties from a DOCX file. Corrupt or inaccessible files return
failure entries.
"""

import argparse
import json
import pathlib
import sys
from typing import Any


def extract(source_path: str) -> dict:
    """Extract text, tables, and headings from a DOCX file.

    Args:
        source_path: Path to the DOCX file to extract from.

    Returns:
        Dict with keys:
            source_path, format, status, paragraphs (list), tables (list),
            headings (list), properties (dict), extraction_warnings (list),
            reason (str|None).
    """
    result: dict[str, Any] = {
        "source_path": source_path,
        "format": ".docx",
        "status": "accepted",
        "paragraphs": [],
        "tables": [],
        "headings": [],
        "properties": {},
        "extraction_warnings": [],
        "reason": None,
    }

    path = pathlib.Path(source_path)

    if not path.exists():
        result["status"] = "failed"
        result["reason"] = "file not found"
        return result

    try:
        from docx import Document

        doc = Document(path)

        # Document properties
        props = doc.core_properties
        result["properties"] = {
            "title": props.title,
            "author": props.author,
            "subject": props.subject,
            "created": str(props.created) if props.created else None,
            "modified": str(props.modified) if props.modified else None,
            "paragraph_count": len(doc.paragraphs),
            "table_count": len(doc.tables),
        }

        # Paragraphs and headings
        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue
            p_entry = {
                "text": text,
                "style": para.style.name if para.style else None,
            }
            result["paragraphs"].append(p_entry)

            # Track headings by style name
            if para.style and para.style.name and para.style.name.startswith("Heading"):
                result["headings"].append({
                    "level": para.style.name.replace("Heading ", ""),
                    "text": text,
                })

        # Tables
        for i, table in enumerate(doc.tables):
            rows = []
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells]
                rows.append(cells)
            result["tables"].append({
                "index": i,
                "rows": len(rows),
                "cols": max(len(r) for r in rows) if rows else 0,
                "data": rows,
            })

    except Exception as exc:
        result["status"] = "failed"
        result["reason"] = f"DOCX extraction failed: {exc}"
        result["extraction_warnings"].append(str(exc))

    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract text, tables, and headings from a DOCX file.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python extract_docx.py --input report.docx\n"
            "  python extract_docx.py --input report.docx --output extracted.json\n"
        ),
    )
    parser.add_argument("--input", required=True, help="Path to the DOCX file")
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

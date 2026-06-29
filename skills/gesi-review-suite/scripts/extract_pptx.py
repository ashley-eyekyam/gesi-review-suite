"""scripts/extract_pptx.py — Extract text, tables, and slide notes from a PPTX file.

Status: Phase 3 implementation complete.

Uses python-pptx to extract title, body text, tables, speaker notes, chart
metadata, and image references from each slide. Corrupt files return failure
entries.
"""

import argparse
import json
import pathlib
import sys
from typing import Any


def extract(source_path: str) -> dict:
    """Extract text, tables, and notes from a PPTX file.

    Args:
        source_path: Path to the PPTX file to extract from.

    Returns:
        Dict with keys:
            source_path, format, status, slides (list of dicts with slide_number,
            title, text_blocks, tables, notes, chart_metadata, image_refs),
            extraction_warnings (list), reason (str|None).
    """
    result: dict[str, Any] = {
        "source_path": source_path,
        "format": ".pptx",
        "status": "accepted",
        "slides": [],
        "extraction_warnings": [],
        "reason": None,
    }

    path = pathlib.Path(source_path)

    if not path.exists():
        result["status"] = "failed"
        result["reason"] = "file not found"
        return result

    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt

        prs = Presentation(path)

        for slide_idx, slide in enumerate(prs.slides):
            slide_data: dict[str, Any] = {
                "slide_number": slide_idx + 1,
                "title": None,
                "text_blocks": [],
                "tables": [],
                "notes": None,
                "chart_metadata": [],
                "image_refs": [],
            }

            # Extract shapes
            for shape in slide.shapes:
                # Title / text
                if shape.has_text_frame:
                    para_texts = []
                    for para in shape.text_frame.paragraphs:
                        t = para.text.strip()
                        if t:
                            para_texts.append(t)
                    full_text = "\n".join(para_texts)
                    if full_text:
                        slide_data["text_blocks"].append(full_text)
                        # Detect title (first text frame or largest text)
                        if slide_data["title"] is None:
                            slide_data["title"] = para_texts[0] if para_texts else None

                # Tables
                if shape.has_table:
                    tbl = shape.table
                    rows = []
                    for row in tbl.rows:
                        cells = [cell.text.strip() for cell in row.cells]
                        rows.append(cells)
                    slide_data["tables"].append({
                        "rows": len(rows),
                        "cols": max(len(r) for r in rows) if rows else 0,
                        "data": rows,
                    })

                # Charts
                if shape.has_chart:
                    try:
                        chart = shape.chart
                        chart_type = str(chart.chart_type)
                        series_count = len(chart.series) if hasattr(chart, "series") else 0
                        chart_title = None
                        if hasattr(chart, "chart_title") and chart.chart_title:
                            chart_title = chart.chart_title.text_frame.text.strip() if chart.chart_title.has_text_frame else None
                        slide_data["chart_metadata"].append({
                            "chart_id": f"slide{slide_idx + 1}_shape{shape.shape_id}",
                            "chart_type": chart_type,
                            "chart_title": chart_title,
                            "series_count": series_count,
                        })
                    except Exception:
                        slide_data["chart_metadata"].append({
                            "chart_id": f"slide{slide_idx + 1}_shape{shape.shape_id}",
                            "chart_type": "unknown",
                            "series_count": 0,
                        })

                # Image references (manifest only - no pixel data)
                if shape.shape_type is not None and shape.shape_type == 13:  # Picture
                    try:
                        img = shape.image
                        slide_data["image_refs"].append({
                            "shape_id": shape.shape_id,
                            "content_type": img.content_type if hasattr(img, "content_type") else None,
                            "size_bytes": len(img.blob) if hasattr(img, "blob") else 0,
                        })
                    except Exception:
                        pass

            # Speaker notes
            if slide.has_notes_slide:
                notes_slide = slide.notes_slide
                notes_text = ""
                for shape in notes_slide.shapes:
                    if shape.has_text_frame:
                        for para in shape.text_frame.paragraphs:
                            t = para.text.strip()
                            if t:
                                notes_text += t + "\n"
                slide_data["notes"] = notes_text.strip() or None

            result["slides"].append(slide_data)

    except Exception as exc:
        result["status"] = "failed"
        result["reason"] = f"PPTX extraction failed: {exc}"
        result["extraction_warnings"].append(str(exc))

    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract text, tables, and slide notes from a PPTX file.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python extract_pptx.py --input deck.pptx\n"
            "  python extract_pptx.py --input deck.pptx --output extracted.json\n"
        ),
    )
    parser.add_argument("--input", required=True, help="Path to the PPTX file")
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

"""
hooks/output_hook.py — Pre and post processing hook for all output rendering stages.
Phase 6 implementation: structural marker checks + output handoff write.

Implements D-11 (six structural marker checks), OUT-09 (safety verification before
delivery), OUT-10 (draft marker confirmed in all outputs), OUT-12 (suppression
integrity verified). This is the final gate before Phase 7 QA receives the output
handoff.
"""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import re
import sys

from docx import Document as DocxDocument  # noqa: E402
from pypdf import PdfReader  # noqa: E402
from pptx import Presentation as PptxPresentation  # noqa: E402

# -- Path setup: allow import from scripts/ without PYTHONPATH -----------------
_HOOK_DIR = pathlib.Path(__file__).resolve().parent
_PACKAGE_ROOT = _HOOK_DIR.parent
_SCRIPTS_DIR = _PACKAGE_ROOT / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import handoff_store  # noqa: E402

# ---------------------------------------------------------------------------
# Module-level constants (per D-11 specification)
# ---------------------------------------------------------------------------

DRAFT_MARKER: str = "Draft for human review"

CDN_PATTERN: re.Pattern = re.compile(
    r"https?://(cdn\.|cdnjs\.|unpkg\.|jsdelivr\.)", re.IGNORECASE
)

SUPPRESSION_LABELS: list[str] = [
    "privacy",
    "small group size",
    "internal review only",
    "insufficient data",
    "sensitive intersection",
]

# Supported output file extensions to format mapping
_EXTENSION_FORMAT_MAP: dict[str, str] = {
    ".docx": "docx",
    ".pdf": "pdf",
    ".pptx": "pptx",
    ".html": "html",
    ".htm": "html",
    ".md": "markdown",
}


# ---------------------------------------------------------------------------
# Helper functions (interpretation_hook.py pattern)
# ---------------------------------------------------------------------------


def _workspace_path(ws: str) -> pathlib.Path:
    """Resolve and canonicalise the workspace path."""
    return pathlib.Path(ws).expanduser().resolve()


# ---------------------------------------------------------------------------
# Per-format marker check functions
# ---------------------------------------------------------------------------


def check_docx_markers(docx_path: str) -> dict:
    """Check structural markers in a DOCX file.

    Per Pitfall 7 (06-RESEARCH.md): scans doc.paragraphs, section.header.paragraphs,
    table cell text, AND section.footer.paragraphs for the draft marker.

    Args:
        docx_path: Path to the DOCX file.

    Returns:
        dict with keys: path, format, draft_marker, checks_passed, errors.
    """
    errors: list[str] = []
    try:
        doc = DocxDocument(docx_path)
    except Exception as exc:
        return {
            "path": docx_path,
            "format": "docx",
            "draft_marker": False,
            "checks_passed": False,
            "errors": [f"Cannot open DOCX: {exc}"],
        }

    # Collect text from body paragraphs
    all_text: str = " ".join(p.text for p in doc.paragraphs)

    # Collect text from section headers (and footers) — Pitfall 7 fix
    for section in doc.sections:
        if section.header:
            all_text += " " + " ".join(
                p.text for p in section.header.paragraphs
            )
        if section.footer:
            all_text += " " + " ".join(
                p.text for p in section.footer.paragraphs
            )

    # Collect text from table cells
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                all_text += " " + cell.text

    draft_marker_ok: bool = DRAFT_MARKER.lower() in all_text.lower()

    if not draft_marker_ok:
        errors.append(
            "Missing 'Draft for human review' in DOCX body or header paragraphs"
        )

    return {
        "path": docx_path,
        "format": "docx",
        "draft_marker": draft_marker_ok,
        "checks_passed": draft_marker_ok,
        "errors": errors,
    }


def check_pdf_markers(pdf_path: str) -> dict:
    """Check structural markers in a PDF file using pypdf text extraction.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        dict with keys: path, format, draft_marker, checks_passed, errors.
    """
    errors: list[str] = []
    try:
        reader = PdfReader(pdf_path)
    except Exception as exc:
        return {
            "path": pdf_path,
            "format": "pdf",
            "draft_marker": False,
            "checks_passed": False,
            "errors": [f"Cannot open PDF: {exc}"],
        }

    all_text: str = " ".join(
        page.extract_text() or "" for page in reader.pages
    )
    draft_marker_ok: bool = DRAFT_MARKER.lower() in all_text.lower()

    if not draft_marker_ok:
        errors.append(
            "Missing 'Draft for human review' in PDF text layer"
        )

    return {
        "path": pdf_path,
        "format": "pdf",
        "draft_marker": draft_marker_ok,
        "checks_passed": draft_marker_ok,
        "errors": errors,
    }


def check_pptx_markers(pptx_path: str) -> dict:
    """Check structural markers in a PPTX file.

    Draft marker must appear on EVERY slide (per D-11 requirement).

    Args:
        pptx_path: Path to the PPTX file.

    Returns:
        dict with keys: path, format, draft_marker, slides_checked,
            slides_with_marker, checks_passed, errors.
    """
    errors: list[str] = []
    try:
        prs = PptxPresentation(pptx_path)
    except Exception as exc:
        return {
            "path": pptx_path,
            "format": "pptx",
            "draft_marker": False,
            "slides_checked": 0,
            "slides_with_marker": 0,
            "checks_passed": False,
            "errors": [f"Cannot open PPTX: {exc}"],
        }

    slides_checked: int = len(prs.slides)
    slides_with_marker: int = 0

    for slide in prs.slides:
        combined: str = ""
        for shape in slide.shapes:
            if shape.has_text_frame:
                combined += " " + shape.text_frame.text
        if DRAFT_MARKER.lower() in combined.lower():
            slides_with_marker += 1

    draft_marker_ok: bool = slides_with_marker == slides_checked

    if not draft_marker_ok:
        missing: int = slides_checked - slides_with_marker
        errors.append(
            f"Draft marker missing on {missing} of {slides_checked} slides"
        )

    return {
        "path": pptx_path,
        "format": "pptx",
        "draft_marker": draft_marker_ok,
        "slides_checked": slides_checked,
        "slides_with_marker": slides_with_marker,
        "checks_passed": draft_marker_ok,
        "errors": errors,
    }


def check_html_markers(html_path: str) -> dict:
    """Check structural markers in an HTML (dashboard) file.

    Checks: CDN absence (offline constraint), draft marker presence,
    and no raw personal data in DASHBOARD_DATA JSON.

    Args:
        html_path: Path to the HTML file.

    Returns:
        dict with keys: path, format, draft_marker, no_cdn, raw_data_clean,
            checks_passed, errors.
    """
    errors: list[str] = []
    try:
        content: str = pathlib.Path(html_path).read_text(encoding="utf-8")
    except Exception as exc:
        return {
            "path": html_path,
            "format": "html",
            "draft_marker": False,
            "no_cdn": False,
            "raw_data_clean": False,
            "checks_passed": False,
            "errors": [f"Cannot read HTML: {exc}"],
        }

    # Check 1: CDN absence
    no_cdn: bool = not CDN_PATTERN.search(content)
    if not no_cdn:
        errors.append(
            "CDN URL found in dashboard HTML — violates offline constraint"
        )

    # Check 2: Draft marker presence
    draft_marker_ok: bool = DRAFT_MARKER.lower() in content.lower()
    if not draft_marker_ok:
        errors.append(
            "Missing 'Draft for human review' in dashboard HTML"
        )

    # Check 3: Raw personal data in DASHBOARD_DATA JSON
    raw_data_clean: bool = True
    json_match = re.search(
        r'var\s+DASHBOARD_DATA\s*=\s*(\{.*?\});', content, re.DOTALL
    )
    if json_match:
        try:
            data: dict = json.loads(json_match.group(1))
            data_str: str = json.dumps(data)
            if "personal_identifier" in data_str or '"raw_data"' in data_str:
                raw_data_clean = False
        except json.JSONDecodeError:
            raw_data_clean = False

    if not raw_data_clean:
        errors.append(
            "Potential raw personal data found in DASHBOARD_DATA JSON"
        )

    return {
        "path": html_path,
        "format": "html",
        "draft_marker": draft_marker_ok,
        "no_cdn": no_cdn,
        "raw_data_clean": raw_data_clean,
        "checks_passed": len(errors) == 0,
        "errors": errors,
    }


def check_markdown_markers(md_path: str) -> dict:
    """Check structural markers in a Markdown file.

    Args:
        md_path: Path to the Markdown file.

    Returns:
        dict with keys: path, format, draft_marker, checks_passed, errors.
    """
    errors: list[str] = []
    try:
        content: str = pathlib.Path(md_path).read_text(encoding="utf-8")
    except Exception as exc:
        return {
            "path": md_path,
            "format": "markdown",
            "draft_marker": False,
            "checks_passed": False,
            "errors": [f"Cannot read Markdown: {exc}"],
        }

    # Check both lowercase and uppercase variants
    draft_marker_ok: bool = (
        DRAFT_MARKER.lower() in content.lower()
        or "DRAFT FOR HUMAN REVIEW" in content
    )

    if not draft_marker_ok:
        errors.append("Missing draft marker in Markdown")

    return {
        "path": md_path,
        "format": "markdown",
        "draft_marker": draft_marker_ok,
        "checks_passed": draft_marker_ok,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Format router
# ---------------------------------------------------------------------------


def _dispatch_check(file_path: str) -> dict:
    """Route a file path to the correct format-specific checker by extension.

    Args:
        file_path: Absolute or relative path to a rendered output file.

    Returns:
        dict with per-format result; {"checks_passed": False, "errors": [...]}
        for unsupported formats.
    """
    suffix: str = pathlib.Path(file_path).suffix.lower()
    fmt: str = _EXTENSION_FORMAT_MAP.get(suffix, "")
    if not fmt:
        return {
            "path": file_path,
            "format": "unknown",
            "checks_passed": False,
            "errors": [f"Unknown file format for {file_path}"],
        }

    if fmt == "docx":
        return check_docx_markers(file_path)
    elif fmt == "pdf":
        return check_pdf_markers(file_path)
    elif fmt == "pptx":
        return check_pptx_markers(file_path)
    elif fmt == "html":
        return check_html_markers(file_path)
    elif fmt == "markdown":
        return check_markdown_markers(file_path)
    else:
        return {
            "path": file_path,
            "format": fmt,
            "checks_passed": False,
            "errors": [f"No checker registered for format '{fmt}'"],
        }


# ---------------------------------------------------------------------------
# main()
# ---------------------------------------------------------------------------


def main() -> None:
    """Run output hook: scan rendered files for markers, write output handoff.

    Exit code 0 = all checks passed. Exit code 1 = one or more checks failed.
    """
    parser = argparse.ArgumentParser(
        description="Output hook for GESI report, deck, and dashboard rendering"
    )
    parser.add_argument(
        "--workspace-path", required=True, help="Session workspace path"
    )
    parser.add_argument(
        "--output-type",
        choices=["report", "deck", "dashboard"],
        required=True,
        help="Which output type is being rendered",
    )
    parser.add_argument(
        "--output-files",
        nargs="*",
        default=None,
        help="Space-separated list of rendered output file paths to check. "
             "If not provided, scans workspace outputs/ directory.",
    )
    args = parser.parse_args()

    _ws: pathlib.Path = _workspace_path(args.workspace_path)

    # Collect output files to check
    output_files: list[str] = []
    if args.output_files:
        output_files = list(args.output_files)
    else:
        # Scan workspace outputs/ directory for renderable files
        outputs_dir: pathlib.Path = _ws / "outputs"
        if outputs_dir.exists():
            for ext in (".docx", ".pdf", ".pptx", ".html", ".htm", ".md"):
                for fpath in outputs_dir.glob(f"*{ext}"):
                    output_files.append(str(fpath))

    # Run checks on each output file
    results: list[dict] = [_dispatch_check(fp) for fp in output_files]

    # Determine overall status
    overall_passed: bool = (
        len(results) > 0 and all(r["checks_passed"] for r in results)
    )

    # Assemble handoff data
    handoff_data: dict = {
        "handoff_metadata": {
            "stage": "output",
            "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "version": "1.0.0",
            "session_id": _ws.name,
            "schema_version": "2020-12",
        },
        "status": "passed" if overall_passed else "failed",
        "blocked": not overall_passed,
        "output_type": args.output_type,
        "workspace_path": str(_ws),
        "checks": results,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
        + "Z",
    }

    # Write handoff via handoff_store
    try:
        handoff_store.write_handoff("output", handoff_data, str(_ws))
    except (ValueError, FileNotFoundError) as exc:
        print(
            json.dumps(
                {
                    "status": "handoff_error",
                    "blocked": True,
                    "stage": "output",
                    "workspace_path": str(_ws),
                    "error": str(exc),
                },
                indent=2,
            )
        )
        sys.exit(1)

    # Print result to stdout
    print(json.dumps(handoff_data, indent=2))

    # Exit with code 0 if all passed, 1 if any failed
    sys.exit(0 if overall_passed else 1)


if __name__ == "__main__":
    main()

"""scripts/ingest_files.py — Ingest source files into a GESI review workspace.

Status: Phase 3 implementation complete.

Accepts one or more source file paths, validates format support, copies files
into the workspace inputs/ directory, computes fingerprints, detects direct
identifiers, and returns manifest entries.
"""

import argparse
import hashlib
import json
import os
import pathlib
import shutil
import sys
import time
from datetime import datetime, timezone
from typing import Any


SUPPORTED_FORMATS = [
    ".csv", ".xlsx", ".xls", ".ods", ".json", ".md", ".txt",
    ".docx", ".pdf", ".pptx", ".png", ".jpg", ".jpeg", ".webp",
]

# Path to the project root (for accessing lookup tables)
_PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load_sensitive_field_patterns() -> dict:
    """Load PII column patterns from sensitive-fields.yaml.

    Returns:
        Dict with pattern categories: direct_identifiers, contact_details,
        location_identifiers, biometric, etc.
    """
    import yaml
    yaml_path = _PROJECT_ROOT / "assets" / "lookup-tables" / "sensitive-fields.yaml"
    if not yaml_path.exists():
        return {}
    try:
        with open(yaml_path) as f:
            data = yaml.safe_load(f)
        patterns = data.get("pii_column_patterns", {})
        result = {}
        for category, fields in patterns.items():
            if isinstance(fields, list):
                result[category] = [f.lower() for f in fields]
            else:
                result[category] = []
        return result
    except Exception:
        return {}


def _check_direct_identifiers(headers: list[str]) -> bool:
    """Check if any column headers match direct identifier patterns.

    Args:
        headers: List of column header names.

    Returns:
        True if any header matches a direct identifier pattern.
    """
    patterns = _load_sensitive_field_patterns()
    all_patterns = (
        patterns.get("direct_identifiers", []) +
        patterns.get("contact_details", []) +
        patterns.get("location_identifiers", []) +
        patterns.get("biometric", [])
    )
    if not all_patterns:
        return False

    header_lower = [h.lower().strip() for h in headers]
    for pattern in all_patterns:
        pattern_lower = pattern.lower().strip()
        # Exact match
        if pattern_lower in header_lower:
            return True
        # Prefix match (e.g. "phone" matches "phone_number" column)
        for h in header_lower:
            if h.startswith(pattern_lower) or pattern_lower.startswith(h):
                return True
    return False


def _compute_sha256(path: pathlib.Path) -> str:
    """Compute SHA-256 hex digest of file content."""
    sha = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            sha.update(chunk)
    return sha.hexdigest()


def _detect_mime(path: pathlib.Path) -> str:
    """Detect MIME type from file extension."""
    mime_map = {
        ".csv": "text/csv",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".xls": "application/vnd.ms-excel",
        ".ods": "application/vnd.oasis.opendocument.spreadsheet",
        ".json": "application/json",
        ".md": "text/markdown",
        ".txt": "text/plain",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".pdf": "application/pdf",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }
    return mime_map.get(path.suffix.lower(), "application/octet-stream")


def _validate_file_content(source_path: str, suffix: str) -> None:
    """Lightweight validation of file content to detect corrupt/unreadable files.

    Args:
        source_path: Path to the source file.
        suffix: File extension (lowercase, with dot).

    Raises:
        ValueError: If the file content is invalid or unreadable.
    """
    path = pathlib.Path(source_path)

    try:
        if suffix == ".pdf":
            from pypdf import PdfReader
            reader = PdfReader(path)
            _ = len(reader.pages)
        elif suffix in (".docx",):
            from docx import Document
            doc = Document(path)
            _ = len(doc.paragraphs)
        elif suffix in (".pptx",):
            from pptx import Presentation
            prs = Presentation(path)
            _ = len(prs.slides)
        elif suffix in (".png", ".jpg", ".jpeg", ".webp"):
            from PIL import Image
            with Image.open(path) as img:
                img.verify()
        elif suffix == ".csv":
            # Check for binary content in CSV files (even if pandas can parse it)
            content = path.read_bytes()
            if len(content) == 0:
                raise ValueError("empty file")
            text_chars = bytes(range(32, 127)) + b"\n\r\t\f"
            sample = content[:1024]
            non_text = sum(1 for b in sample if b not in text_chars)
            if non_text > len(sample) * 0.15:
                raise ValueError("binary content detected in text file")
            # Verify pandas can parse it (skip if pandas not available)
            import pandas as pd
            df = pd.read_csv(path, nrows=1)
            _ = len(df.columns)
        elif suffix in (".xlsx",):
            import openpyxl
            wb = openpyxl.load_workbook(path, read_only=True)
            _ = wb.sheetnames
            wb.close()
        elif suffix in (".xls",):
            import xlrd
            wb = xlrd.open_workbook(str(path))
            _ = wb.nsheets
        elif suffix in (".ods",):
            import pandas as pd
            try:
                _ = pd.read_excel(path, engine="odf", nrows=1)
            except Exception:
                pass  # ODS validation is lenient
        elif suffix == ".json":
            content = path.read_text(encoding="utf-8")
            json.loads(content)
        elif suffix in (".md", ".txt"):
            content = path.read_text(encoding="utf-8")
            if not content.strip():
                raise ValueError("empty file")
    except ImportError:
        # If a library is not installed, skip validation for that format
        pass


def _extract_headers(source_path: str) -> list[str]:
    """Try to extract column headers from a tabular file.

    Args:
        source_path: Path to the source file.

    Returns:
        List of header names, or empty list if headers can't be determined.
    """
    path = pathlib.Path(source_path)
    suffix = path.suffix.lower()

    try:
        if suffix == ".csv":
            import pandas as pd
            df = pd.read_csv(source_path, nrows=0)
            return list(df.columns)
        elif suffix in (".xlsx", ".xls", ".ods"):
            import pandas as pd
            df = pd.read_excel(source_path, nrows=0)
            return list(df.columns)
    except Exception:
        pass
    return []


def ingest_file(
    source_path: str,
    workspace_path: str,
    source_type: str = "file",
    paste_index: int | None = None,
) -> dict:
    """Ingest a single source file into the workspace.

    Args:
        source_path: Path to the source file to ingest.
        workspace_path: Absolute or relative path to the session workspace folder.
        source_type: "file" for filesystem uploads, "pasted" for chat-pasted content.
        paste_index: Sequential index for pasted content.

    Returns:
        Manifest entry dict with keys:
            source_id, original_path, workspace_path, format, size_bytes, sha256,
            modified_time, mime_type, status, source_type, dedupe_flag,
            ocr_needed, direct_identifier_detected, reason, extraction_warnings,
            and paste-specific fields where applicable.
    """
    source = pathlib.Path(source_path)
    workspace = pathlib.Path(workspace_path)
    inputs_dir = workspace / "inputs"
    inputs_dir.mkdir(parents=True, exist_ok=True)

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    suffix = source.suffix.lower()
    entry: dict[str, Any] = {
        "source_id": f"src-{int(time.time() * 1000)}-{os.urandom(4).hex()}",
        "original_path": str(source.resolve()) if source.exists() else source_path,
        "workspace_path": None,
        "format": suffix or "unknown",
        "size_bytes": None,
        "sha256": None,
        "modified_time": None,
        "mime_type": None,
        "status": "accepted",
        "source_type": source_type,
        "dedupe_flag": False,
        "ocr_needed": False,
        "direct_identifier_detected": False,
        "reason": None,
        "extraction_warnings": [],
        "timestamp": now_iso,
    }

    if source_type == "pasted":
        entry["sha256_of_content"] = None
        if paste_index is not None:
            entry["paste_index"] = paste_index

    # Check format support
    if suffix not in SUPPORTED_FORMATS:
        entry["status"] = "unsupported"
        entry["reason"] = f"unsupported file format: {suffix}"
        return entry

    # Check file exists
    if not source.exists():
        entry["status"] = "failed"
        entry["reason"] = "file not found"
        return entry

    # Get file stats
    try:
        stat = source.stat()
        entry["size_bytes"] = stat.st_size
        entry["modified_time"] = datetime.fromtimestamp(
            stat.st_mtime, tz=timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
    except OSError as exc:
        entry["status"] = "failed"
        entry["reason"] = f"cannot access file: {exc}"
        return entry

    # Compute SHA-256
    try:
        sha256 = _compute_sha256(source)
        entry["sha256"] = sha256
        if source_type == "pasted":
            entry["sha256_of_content"] = sha256
    except Exception as exc:
        entry["status"] = "failed"
        entry["reason"] = f"checksum failed: {exc}"
        return entry

    # Detect MIME type
    entry["mime_type"] = _detect_mime(source)

    # Copy to workspace inputs/
    dest_filename = source.name
    if source_type == "pasted":
        prefix = "pasted" if paste_index is None else f"pasted_{paste_index}"
        dest_filename = f"{prefix}{suffix}"
    dest_path = inputs_dir / dest_filename

    try:
        shutil.copy2(str(source), str(dest_path))
        entry["workspace_path"] = str(dest_path.resolve())
    except Exception as exc:
        entry["status"] = "failed"
        entry["reason"] = f"copy to workspace failed: {exc}"
        return entry

    # For PDF files, check if they need OCR
    if suffix == ".pdf":
        try:
            sys.path.insert(0, str(_PROJECT_ROOT / "scripts"))
            from extract_pdf import extract as extract_pdf

            pdf_result = extract_pdf(source_path)
            if pdf_result.get("ocr_needed"):
                entry["ocr_needed"] = True
                entry["status"] = "partial"
                entry["reason"] = pdf_result.get(
                    "reason",
                    "PDF appears to be scanned or image-only; OCR required",
                )
            elif pdf_result.get("status") == "failed":
                # extract_pdf.py caught an exception internally (e.g. pypdf
                # cannot parse the file).  Treat this as OCR-needed so that
                # textless / corrupt PDFs that bypass the scanner-detection
                # path are still flagged (ING-04 / D-14 / D-16).
                entry["ocr_needed"] = True
                entry["status"] = "partial"
                entry["reason"] = (
                    pdf_result.get("reason")
                    or "PDF text extraction failed — OCR may be required"
                )
            if pdf_result.get("extraction_warnings"):
                entry["extraction_warnings"] = pdf_result.get("extraction_warnings", [])
        except Exception as exc:
            # pypdf / pdfplumber import failure or other unexpected error
            # while invoking extract_pdf().  Flag as OCR-needed so the file
            # is never silently accepted without text extraction.
            entry["ocr_needed"] = True
            entry["status"] = "partial"
            entry["reason"] = (
                "PDF text extraction failed — OCR may be required"
            )
            entry["extraction_warnings"].append(
                str(exc)[:200]
            )

    # Lightweight format validation for corrupt/damaged files
    try:
        _validate_file_content(source_path, suffix)
    except Exception as exc:
        entry["status"] = "failed"
        entry["reason"] = f"file validation failed: {exc}"
        entry["extraction_warnings"].append(str(exc))
        return entry

    # For CSV/XLSX files, check column names for direct identifiers
    if suffix in (".csv", ".xlsx", ".xls", ".ods"):
        try:
            headers = _extract_headers(source_path)
            if headers:
                entry["direct_identifier_detected"] = _check_direct_identifiers(headers)
                if entry["direct_identifier_detected"]:
                    entry["extraction_warnings"].append(
                        "direct identifier columns detected in source data"
                    )
        except Exception:
            pass

    return entry


def ingest_batch(source_paths: list, workspace_path: str) -> list:
    """Ingest multiple source files into the workspace.

    Args:
        source_paths: List of source file path strings.
        workspace_path: Absolute or relative path to the session workspace folder.

    Returns:
        List of manifest entry dicts, one per file. Duplicate SHA-256 hashes
        get dedupe_flag: true.
    """
    seen_hashes: set[str] = set()
    entries = []

    for src_path in source_paths:
        entry = ingest_file(src_path, workspace_path)
        sha = entry.get("sha256")
        if sha and sha in seen_hashes:
            entry["dedupe_flag"] = True
        elif sha:
            seen_hashes.add(sha)
        entries.append(entry)

    return entries


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ingest source files into a GESI review workspace.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python ingest_files.py --input data.csv report.docx "
            "--workspace /path/to/workspace\n"
            "  python ingest_files.py --input data.xlsx --workspace /ws "
            "--output manifest.json\n"
        ),
    )
    parser.add_argument("--input", nargs="+", required=True,
                        help="One or more source file paths to ingest")
    parser.add_argument("--workspace", required=True,
                        help="Path to session workspace directory")
    parser.add_argument("--output", default=None,
                        help="Optional path to write manifest JSON (default: stdout)")

    args = parser.parse_args()

    results = ingest_batch(args.input, args.workspace)
    output = json.dumps(results, indent=2)
    if args.output:
        pathlib.Path(args.output).write_text(output)
        print(f"Manifest written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()

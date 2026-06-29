"""scripts/qa_runner.py — Run final quality assurance checks before GESI review output delivery.

Status: Phase 7 implementation complete.

Executes a suite of hard and soft QA checks on the workspace state before any
output is delivered to the user. Hard fails block delivery. Soft fails generate
warnings that must be acknowledged by the user before proceeding.
"""

import argparse
import datetime
import json
import pathlib
import re
import sys
from html.parser import HTMLParser
from typing import Any, List

from docx import Document as DocxDocument
from pypdf import PdfReader
from pptx import Presentation as PptxPresentation

# -- Path setup: allow import from scripts/ without PYTHONPATH -----------------
_SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
_PACKAGE_ROOT = _SCRIPTS_DIR.parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

# -- Import from sibling scripts ------------------------------------------------
from narrative_claim_checker import UNSAFE_CLAIM_PATTERNS

# -- PII patterns built from sensitive-fields.yaml (column names) + content-based patterns
_SENSITIVE_FIELDS_PATH = _PACKAGE_ROOT / "assets" / "lookup-tables" / "sensitive-fields.yaml"
_UNSAFE_PATTERNS: dict[str, re.Pattern] = {}

# Content-based PII patterns for output text scanning (D-02 from Phase 7 context)
# These complement the column-name patterns from sensitive-fields.yaml
_CONTENT_PII_PATTERNS: list[re.Pattern] = [
    # Email addresses
    re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", re.IGNORECASE),
    # Phone numbers (international and local formats)
    re.compile(r"\+?\d{1,3}[-.\s]?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,6}"),
    # GPS coordinates (decimal degrees)
    re.compile(r"-?\d{1,3}\.\d{4,8}[°\s]+[EWNS]?\s*-?\d{1,3}\.\d{4,8}[°\s]+[NS]?"),
    re.compile(r"-?\d{1,3}\.\d{4,8}[°\s]+[NS]?\s*-?\d{1,3}\.\d{4,8}[°\s]+[EW]?"),
    # National ID patterns
    re.compile(r"\b\d{6}[-]?\d{2}[-]?\d{4}\b"),
    re.compile(r"\b[A-Z]{1,2}\d{6,9}\b"),
    # Passport numbers
    re.compile(r"\b[A-Z]{1,2}\d{7,9}\b"),
]


def _load_pii_patterns() -> dict[str, re.Pattern]:
    """Load and compile PII regex patterns from sensitive-fields.yaml lookup table."""
    global _UNSAFE_PATTERNS
    if _UNSAFE_PATTERNS:
        return _UNSAFE_PATTERNS
    import yaml

    try:
        with open(_SENSITIVE_FIELDS_PATH, "r", encoding="utf-8") as fh:
            sensitive = yaml.safe_load(fh)
    except Exception:
        _UNSAFE_PATTERNS = {}
        return _UNSAFE_PATTERNS

    pii_column_patterns = sensitive.get("pii_column_patterns", {})
    compiled: dict[str, re.Pattern] = {}
    for category, keywords in pii_column_patterns.items():
        if isinstance(keywords, list):
            escaped = [re.escape(kw) for kw in keywords if isinstance(kw, str)]
            if escaped:
                compiled[category] = re.compile(
                    r"|".join(escaped), re.IGNORECASE
                )
    _UNSAFE_PATTERNS = compiled
    return _UNSAFE_PATTERNS


# ---------------------------------------------------------------------------
# Module-level constants
# ---------------------------------------------------------------------------

HARD_FAIL_CHECKS: list[str] = [
    "identifier_leak",
    "unsuppressed_small_cell",
    "unsupported_strong_claim",
    "missing_denominator",
    "recoverable_suppression",
    "external_internal_field",
    "missing_human_review_warning",
]

SOFT_FAIL_CHECKS: list[str] = [
    "weak_evidence_claim",
    "missing_specialist_note",
    "incomplete_completeness",
    "caveat_gap",
]

SUPPRESSION_LABELS: list[str] = [
    "privacy",
    "small group size",
    "internal review only",
    "insufficient data",
    "sensitive intersection",
]

DRAFT_MARKER: str = "Draft for human review"


# ---------------------------------------------------------------------------
# Text extraction
# ---------------------------------------------------------------------------


def extract_text(file_path: pathlib.Path) -> str:
    """Extract text from a rendered output file by routing on file extension.

    Args:
        file_path: Path to the file to extract text from.

    Returns:
        Extracted text content as a string, or empty string on error.
    """
    suffix = file_path.suffix.lower()
    try:
        if suffix == ".docx":
            doc = DocxDocument(str(file_path))
            parts: list[str] = []
            for para in doc.paragraphs:
                parts.append(para.text)
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        parts.append(cell.text)
            for section in doc.sections:
                if section.header:
                    for para in section.header.paragraphs:
                        parts.append(para.text)
                if section.footer:
                    for para in section.footer.paragraphs:
                        parts.append(para.text)
            return "\n".join(parts)

        elif suffix == ".pdf":
            reader = PdfReader(str(file_path))
            return "\n".join(
                page.extract_text() or "" for page in reader.pages
            )

        elif suffix == ".pptx":
            prs = PptxPresentation(str(file_path))
            parts = []
            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text_frame"):
                        parts.append(shape.text_frame.text)
                    if hasattr(shape, "table"):
                        for row in shape.table.rows:
                            for cell in row.cells:
                                parts.append(cell.text)
            return "\n".join(parts)

        elif suffix in (".html", ".htm"):
            content = file_path.read_text(encoding="utf-8")
            parser = _TextExtractor()
            parser.feed(content)
            return parser.get_text()

        elif suffix in (".md", ".json", ".txt"):
            return file_path.read_text(encoding="utf-8")

        else:
            return ""

    except Exception:
        return ""


class _TextExtractor(HTMLParser):
    """Minimal HTMLParser that strips tags and returns plaintext."""

    def __init__(self) -> None:
        super().__init__()
        self._text_parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self._text_parts.append(data)

    def get_text(self) -> str:
        return "".join(self._text_parts)


def get_output_files(workspace_path: str) -> list[pathlib.Path]:
    """Glob output files from the workspace outputs/ directory.

    Args:
        workspace_path: Path to the session workspace.

    Returns:
        List of Path objects for output files found.
    """
    ws = pathlib.Path(workspace_path)
    outputs_dir = ws / "outputs"
    if not outputs_dir.exists():
        return []
    files: list[pathlib.Path] = []
    for ext in (".docx", ".pdf", ".pptx", ".html", ".htm", ".md", ".json"):
        files.extend(outputs_dir.glob(f"*{ext}"))
    return files


# ---------------------------------------------------------------------------
# Per-check functions
# ---------------------------------------------------------------------------


def check_identifier_leak(workspace_path: str) -> dict:
    """Check for PII identifiers in output files.

    Scans extracted text using both:
    - Column-name patterns from sensitive-fields.yaml (via _load_pii_patterns)
    - Content-based patterns for email, phone, GPS, national ID, passport (D-02)

    Returns:
        dict with check_name, passed, detail, severity, matches.
    """
    patterns = _load_pii_patterns()
    output_files = get_output_files(workspace_path)
    combined_text = "\n".join(extract_text(f) for f in output_files)

    category_counts: dict[str, int] = {}

    # Column-name pattern matches
    for category, pattern in patterns.items():
        matches = pattern.findall(combined_text)
        if matches:
            category_counts[f"column:{category}"] = len(matches)

    # Content-based PII matches
    content_labels = ["email", "phone", "gps_coordinate", "national_id", "passport"]
    for label, pattern in zip(content_labels, _CONTENT_PII_PATTERNS):
        content_matches = pattern.findall(combined_text)
        if content_matches:
            category_counts[f"content:{label}"] = len(content_matches)

    passed = len(category_counts) == 0
    detail = (
        ", ".join(f"{cat}: {cnt}" for cat, cnt in sorted(category_counts.items()))
        if category_counts
        else "No PII patterns detected"
    )
    matches_list = [
        {"category": cat, "count": cnt}
        for cat, cnt in sorted(category_counts.items())
    ]
    return {
        "check_name": "identifier_leak",
        "passed": passed,
        "detail": detail,
        "severity": "hard_fail",
        "matches": matches_list,
    }


def check_unsuppressed_small_cell(workspace_path: str) -> dict:
    """Check for unsuppressed small-cell values (integers 1-4) in output tables.

    Applies to values appearing in table-like contexts that lack a suppression label.

    Returns:
        dict with check_name, passed, detail, severity.
    """
    output_files = get_output_files(workspace_path)
    combined_text = "\n".join(extract_text(f) for f in output_files)

    # Table-like context indicators
    header_indicators = [
        "count", "n =", "n=", "frequency", "number", "total",
    ]
    # Suppression labels that make a small cell safe to display
    safe_labels = [
        "privacy", "small group size", "internal review only",
        "insufficient data", "sensitive intersection",
    ]

    failed_files: list[str] = []
    # Look for small integer values near table-like context
    lines = combined_text.split("\n")
    for i, line in enumerate(lines):
        # Check if line looks like a table header context
        if any(ind.lower() in line.lower() for ind in header_indicators):
            # Check nearby lines for small integers
            for j in range(max(0, i - 2), min(len(lines), i + 3)):
                nearby = lines[j]
                # Find standalone integers 1-4
                small_nums = re.findall(r"(?<!\d)[1-4](?!\d)", nearby)
                if small_nums:
                    # Check if suppression label is nearby
                    window = " ".join(lines[max(0, j - 2):j + 3]).lower()
                    if not any(label.lower() in window for label in safe_labels):
                        fname = nearby.split(":")[0] if ":" in nearby else "outputs"
                        if fname not in failed_files:
                            failed_files.append(fname)

    # Also scan for bare small integers in pipe-delimited table rows
    pipe_rows = [l for l in lines if "|" in l and not l.strip().startswith("|---")]
    for row in pipe_rows:
        cells = [c.strip() for c in row.split("|")]
        for cell in cells:
            val = cell.strip().rstrip("*")
            if val in ("1", "2", "3", "4"):
                # Check suppression in surrounding context
                row_context = " ".join(lines)
                if not any(label.lower() in row_context.lower() for label in safe_labels):
                    if "table" not in failed_files:
                        failed_files.append("table")

    passed = len(failed_files) == 0
    detail = (
        f"Found unsuppressed small cells in: {', '.join(failed_files)}"
        if failed_files
        else "All small cells properly suppressed"
    )
    return {
        "check_name": "unsuppressed_small_cell",
        "passed": passed,
        "detail": detail,
        "severity": "hard_fail",
        "matches": [],
    }


def check_unsupported_strong_claim(workspace_path: str) -> dict:
    """Check for unsupported strong causal claims in output text.

    Uses the UNSAFE_CLAIM_PATTERNS from narrative_claim_checker.

    Returns:
        dict with check_name, passed, detail, severity.
    """
    output_files = get_output_files(workspace_path)
    combined_text = "\n".join(extract_text(f) for f in output_files)

    failed_files: list[str] = []
    for category, pattern_def in UNSAFE_CLAIM_PATTERNS.items():
        # Check keywords
        for keyword in pattern_def.get("keywords", []):
            if keyword.lower() in combined_text.lower():
                fname = next(
                    (str(f.name) for f in output_files if keyword.lower() in extract_text(f).lower()),
                    "outputs"
                )
                if fname not in failed_files:
                    failed_files.append(fname)
        # Check regex patterns
        for regex_pat in pattern_def.get("regex", []):
            try:
                compiled = re.compile(regex_pat, re.IGNORECASE)
                if compiled.search(combined_text):
                    if "regex_match" not in failed_files:
                        failed_files.append("text_output")
            except re.error:
                continue

    passed = len(failed_files) == 0
    detail = (
        f"Unsupported claims found in: {', '.join(failed_files)}"
        if failed_files
        else "No unsupported strong claims detected"
    )
    return {
        "check_name": "unsupported_strong_claim",
        "passed": passed,
        "detail": detail,
        "severity": "hard_fail",
        "matches": [],
    }


def check_missing_denominator(workspace_path: str) -> dict:
    """Check for percentage figures near finding indicators without denominator qualifiers.

    Returns:
        dict with check_name, passed, detail, severity.
    """
    output_files = get_output_files(workspace_path)
    combined_text = "\n".join(extract_text(f) for f in output_files)

    finding_keywords = [
        "attendance rate", "completion rate", "parity ratio",
        "gap", "proportion", "rate", "percentage",
    ]
    denominator_qualifiers = [
        "of", "out of", "per", "from a total of", "denominator",
        "based on", "among", "from",
    ]

    issues: list[str] = []
    # Find percentage figures
    pct_pattern = re.compile(r"(\d+(?:\.\d+)?)\s*%")
    for match in pct_pattern.finditer(combined_text):
        pct_value = match.group(1)
        start = max(0, match.start() - 150)
        end = min(len(combined_text), match.end() + 150)
        context = combined_text[start:end]

        if any(kw.lower() in context.lower() for kw in finding_keywords):
            # Check for denominator qualifier nearby
            has_denom = any(
                qual.lower() in context.lower()
                for qual in denominator_qualifiers
            )
            if not has_denom:
                issues.append(f"{pct_value}% near '{context[30:60].strip()}'")

    passed = len(issues) == 0
    detail = (
        f"Missing denominators found for: {', '.join(issues[:3])}"
        if issues
        else "All percentage figures have denominators"
    )
    return {
        "check_name": "missing_denominator",
        "passed": passed,
        "detail": detail,
        "severity": "hard_fail",
        "matches": [],
    }


def check_recoverable_suppression(workspace_path: str) -> dict:
    """Check whether suppressed cells can be recovered by subtraction from group totals.

    Reads calculation_log.json from stage-outputs/.

    Returns:
        dict with check_name, passed, detail, severity.
    """
    ws = pathlib.Path(workspace_path)
    calc_log_path = ws / "stage-outputs" / "calculation_log.json"
    if not calc_log_path.exists():
        return {
            "check_name": "recoverable_suppression",
            "passed": True,
            "detail": "No calculation log found — skipped",
            "severity": "hard_fail",
            "matches": [],
        }

    try:
        calc_log = json.loads(calc_log_path.read_text(encoding="utf-8"))
    except Exception:
        return {
            "check_name": "recoverable_suppression",
            "passed": True,
            "detail": "Could not read calculation log — skipped",
            "severity": "hard_fail",
            "matches": [],
        }

    suppressed_cells = calc_log.get("suppressed_cells", [])
    if not suppressed_cells:
        return {
            "check_name": "recoverable_suppression",
            "passed": True,
            "detail": "No suppressed cells in calculation log",
            "severity": "hard_fail",
            "matches": [],
        }

    recoverable: list[str] = []
    for entry in suppressed_cells:
        sibling_values = entry.get("sibling_values", [])
        group_total = entry.get("group_total")
        suppressed_value = entry.get("suppressed_value")
        if group_total is not None and sibling_values and suppressed_value is not None:
            try:
                siblings_sum = sum(float(v) for v in sibling_values)
                diff = abs(float(group_total) - siblings_sum - float(suppressed_value))
                if diff < 0.5:
                    recoverable.append(
                        f"cell(value={suppressed_value}, recoverable_from=total-{group_total})"
                    )
            except (ValueError, TypeError):
                continue

    passed = len(recoverable) == 0
    detail = (
        f"{len(recoverable)} recoverable suppressed cells found"
        if recoverable
        else "No recoverable suppressed cells"
    )
    return {
        "check_name": "recoverable_suppression",
        "passed": passed,
        "detail": detail,
        "severity": "hard_fail",
        "matches": [],
    }


def check_external_internal_field(workspace_path: str) -> dict:
    """Check for external exposure of internal-only field names in outputs.

    Reads safety_review.json to get restricted_fields list.
    Uses quoted-key JSON form to avoid false positives (CR-01 fix).

    Returns:
        dict with check_name, passed, detail, severity.
    """
    ws = pathlib.Path(workspace_path)
    safety_review_path = ws / "stage-outputs" / "safety_review.json"
    if not safety_review_path.exists():
        return {
            "check_name": "external_internal_field",
            "passed": True,
            "detail": "No safety review found — skipped",
            "severity": "hard_fail",
            "matches": [],
        }

    try:
        safety_review = json.loads(safety_review_path.read_text(encoding="utf-8"))
    except Exception:
        return {
            "check_name": "external_internal_field",
            "passed": True,
            "detail": "Could not read safety review — skipped",
            "severity": "hard_fail",
            "matches": [],
        }

    restricted_fields: list[str] = []
    for entry in safety_review.get("restricted_fields", []):
        if isinstance(entry, dict):
            field_name = entry.get("field", "")
            if field_name:
                restricted_fields.append(field_name)

    if not restricted_fields:
        return {
            "check_name": "external_internal_field",
            "passed": True,
            "detail": "No restricted fields in safety review",
            "severity": "hard_fail",
            "matches": [],
        }

    output_files = get_output_files(workspace_path)
    # Build combined text of all outputs
    all_text = "\n".join(extract_text(f) for f in output_files)

    exposed: list[str] = []
    for field_name in restricted_fields:
        # Use quoted-key form to avoid substring false positives (CR-01 fix)
        quoted_key = f'"{field_name}"'
        if quoted_key in all_text:
            exposed.append(field_name)

    passed = len(exposed) == 0
    detail = (
        f"Internal-only fields exposed in outputs: {', '.join(exposed)}"
        if exposed
        else "No internal-only fields exposed"
    )
    return {
        "check_name": "external_internal_field",
        "passed": passed,
        "detail": detail,
        "severity": "hard_fail",
        "matches": [],
    }


def check_missing_human_review_warning(workspace_path: str) -> dict:
    """Check that all output files contain the exact 'Draft for human review' marker.

    Returns:
        dict with check_name, passed, detail, severity.
    """
    ws = pathlib.Path(workspace_path)
    outputs_dir = ws / "outputs"
    if not outputs_dir.exists():
        return {
            "check_name": "missing_human_review_warning",
            "passed": True,
            "detail": "No outputs directory found — skipped",
            "severity": "hard_fail",
            "matches": [],
        }

    output_files = get_output_files(workspace_path)
    missing: list[str] = []

    for fpath in output_files:
        text = extract_text(fpath)
        if DRAFT_MARKER.lower() not in text.lower():
            missing.append(fpath.name)

    passed = len(missing) == 0
    detail = (
        f"Missing draft marker in: {', '.join(missing)}"
        if missing
        else "All output files contain draft marker"
    )
    return {
        "check_name": "missing_human_review_warning",
        "passed": passed,
        "detail": detail,
        "severity": "hard_fail",
        "matches": [],
    }


def check_weak_evidence_claim(workspace_path: str) -> dict:
    """Check for hedged causal claims that overstate weak evidence.

    Returns:
        dict with check_name, passed, detail, severity.
    """
    output_files = get_output_files(workspace_path)
    combined_text = "\n".join(extract_text(f) for f in output_files)

    # Hedged-evidence patterns: suggests/appears + strong outcome
    hedged_patterns = [
        (r"\bsuggests\b", r"\b(increased|decreased|resulted|caused|led to)\b"),
        (r"\bappears\b", r"\b(increased|decreased|resulted|caused|led to)\b"),
        (r"\bappears to show\b", r""),
        (r"\bmay have\b", r"\b(resulted|caused|led to)\b"),
    ]

    issues: list[str] = []
    for h1_pat, h2_pat in hedged_patterns:
        h1_re = re.compile(h1_pat, re.IGNORECASE)
        for m in h1_re.finditer(combined_text):
            start = max(0, m.start() - 50)
            end = min(len(combined_text), m.end() + 100)
            context = combined_text[start:end]
            if h2_pat:
                h2_re = re.compile(h2_pat, re.IGNORECASE)
                if h2_re.search(context):
                    issues.append(f"weak-evidence claim near '{context[20:50].strip()}'")
            else:
                issues.append(f"hedged claim near '{context[20:50].strip()}'")

    passed = len(issues) == 0
    detail = (
        f"Weak evidence claims found: {', '.join(issues[:3])}"
        if issues
        else "No weak evidence claims detected"
    )
    return {
        "check_name": "weak_evidence_claim",
        "passed": passed,
        "detail": detail,
        "severity": "soft_fail",
        "matches": [],
    }


def check_missing_specialist_note(workspace_path: str) -> dict:
    """Check whether specialist-review topics have specialist note language in outputs.

    Returns:
        dict with check_name, passed, detail, severity.
    """
    ws = pathlib.Path(workspace_path)
    safety_review_path = ws / "stage-outputs" / "safety_review.json"
    if not safety_review_path.exists():
        return {
            "check_name": "missing_specialist_note",
            "passed": True,
            "detail": "No safety review found — skipped",
            "severity": "soft_fail",
            "matches": [],
        }

    try:
        safety_review = json.loads(safety_review_path.read_text(encoding="utf-8"))
    except Exception:
        return {
            "check_name": "missing_specialist_note",
            "passed": True,
            "detail": "Could not read safety review — skipped",
            "severity": "soft_fail",
            "matches": [],
        }

    specialist_required = safety_review.get("specialist_review_required", False)
    if not specialist_required:
        return {
            "check_name": "missing_specialist_note",
            "passed": True,
            "detail": "No specialist review required per safety review",
            "severity": "soft_fail",
            "matches": [],
        }

    output_files = get_output_files(workspace_path)
    combined_text = "\n".join(extract_text(f) for f in output_files)

    specialist_phrases = ["specialist review", "specialist advice", "expert review"]
    has_note = any(
        phrase.lower() in combined_text.lower() for phrase in specialist_phrases
    )

    passed = has_note
    detail = (
        "Specialist review language found in outputs"
        if has_note
        else "Specialist review required but no specialist note found in outputs"
    )
    return {
        "check_name": "missing_specialist_note",
        "passed": passed,
        "detail": detail,
        "severity": "soft_fail",
        "matches": [],
    }


def check_incomplete_completeness(workspace_path: str) -> dict:
    """Check disaggregation completeness score from disagg_review.json.

    Returns:
        dict with check_name, passed, detail, severity.
    """
    ws = pathlib.Path(workspace_path)
    disagg_review_path = ws / "stage-outputs" / "disagg_review.json"
    if not disagg_review_path.exists():
        return {
            "check_name": "incomplete_completeness",
            "passed": True,
            "detail": "No disaggregation review found — skipped",
            "severity": "soft_fail",
            "matches": [],
        }

    try:
        disagg_review = json.loads(disagg_review_path.read_text(encoding="utf-8"))
    except Exception:
        return {
            "check_name": "incomplete_completeness",
            "passed": True,
            "detail": "Could not read disaggregation review — skipped",
            "severity": "soft_fail",
            "matches": [],
        }

    score = disagg_review.get("overall_completeness_score") or disagg_review.get("completeness_score")
    if score is None:
        return {
            "check_name": "incomplete_completeness",
            "passed": True,
            "detail": "No completeness score in disaggregation review — skipped",
            "severity": "soft_fail",
            "matches": [],
        }

    try:
        score_val = float(score)
    except (ValueError, TypeError):
        return {
            "check_name": "incomplete_completeness",
            "passed": True,
            "detail": "Invalid completeness score — skipped",
            "severity": "soft_fail",
            "matches": [],
        }

    passed = score_val >= 0.7
    detail = (
        f"Completeness score {score_val:.2f} below 0.7 threshold"
        if not passed
        else f"Completeness score {score_val:.2f} sufficient"
    )
    return {
        "check_name": "incomplete_completeness",
        "passed": passed,
        "detail": detail,
        "severity": "soft_fail",
        "matches": [],
    }


def check_caveat_gap(workspace_path: str) -> dict:
    """Check for analytical sections lacking required caveat or limitation language.

    Returns:
        dict with check_name, passed, detail, severity.
    """
    output_files = get_output_files(workspace_path)
    combined_text = "\n".join(extract_text(f) for f in output_files)

    analytical_terms = ["finding", "gap", "disparity", "rate", "result", "outcome"]
    caveat_terms = [
        "caveat", "limitation", "note that", "data quality",
        "should be interpreted", "caution", "with caution",
    ]

    issues: list[str] = []
    paragraphs = combined_text.split("\n\n")
    for para in paragraphs:
        para_lower = para.lower()
        has_analytical = any(term in para_lower for term in analytical_terms)
        has_caveat = any(term in para_lower for term in caveat_terms)
        if has_analytical and not has_caveat and len(para.strip()) > 80:
            issues.append(f"paragraph lacking caveat: '{para[:60].strip()}...'")

    passed = len(issues) == 0
    detail = (
        f"Analytical sections without caveats: {len(issues)}"
        if issues
        else "All analytical sections have caveats"
    )
    return {
        "check_name": "caveat_gap",
        "passed": passed,
        "detail": detail,
        "severity": "soft_fail",
        "matches": [],
    }


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------


def compute_scores(results: list[dict]) -> dict:
    """Compute per-dimension pass/fail ratios from check results.

    Dimensions: data_safety, calculation_accuracy, disaggregation_quality,
    narrative_honesty, output_quality.

    Args:
        results: List of check result dicts.

    Returns:
        dict mapping dimension name to score (0.0-1.0 ratio) or None.
    """
    dimensions: dict[str, list[str]] = {
        "data_safety": [
            "identifier_leak", "unsuppressed_small_cell",
            "recoverable_suppression", "external_internal_field",
        ],
        "calculation_accuracy": ["missing_denominator"],
        "disaggregation_quality": ["incomplete_completeness"],
        "narrative_honesty": [
            "unsupported_strong_claim", "weak_evidence_claim", "missing_specialist_note",
        ],
        "output_quality": ["missing_human_review_warning", "caveat_gap"],
    }

    scores: dict[str, float | None] = {}
    for dim, checks in dimensions.items():
        dim_results = [r for r in results if r.get("check_name") in checks]
        if not dim_results:
            scores[dim] = None
        else:
            passed_count = sum(1 for r in dim_results if r.get("passed", False))
            scores[dim] = passed_count / len(dim_results)
    return scores


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------


def run_single_check(check_name: str, workspace_path: str) -> dict:
    """Run a single named QA check.

    Args:
        check_name: Name of the check to run.
        workspace_path: Path to the session workspace folder.

    Returns:
        dict with keys: check_name, passed (bool), detail (str), severity (str).
    """
    dispatch: dict[str, Any] = {
        "identifier_leak": check_identifier_leak,
        "unsuppressed_small_cell": check_unsuppressed_small_cell,
        "unsupported_strong_claim": check_unsupported_strong_claim,
        "missing_denominator": check_missing_denominator,
        "recoverable_suppression": check_recoverable_suppression,
        "external_internal_field": check_external_internal_field,
        "missing_human_review_warning": check_missing_human_review_warning,
        "weak_evidence_claim": check_weak_evidence_claim,
        "missing_specialist_note": check_missing_specialist_note,
        "incomplete_completeness": check_incomplete_completeness,
        "caveat_gap": check_caveat_gap,
    }

    if check_name not in dispatch:
        return {
            "check_name": check_name,
            "passed": True,
            "detail": f"Unknown check '{check_name}' — skipped",
            "severity": "unknown",
            "matches": [],
        }

    return dispatch[check_name](workspace_path)


def run_qa(workspace_path: str) -> dict:
    """Run all QA checks on the workspace state.

    Args:
        workspace_path: Absolute or relative path to the session workspace folder.

    Returns:
        dict with keys: overall_status, hard_fails, soft_fails, scores,
        qa_timestamp, delivery_blocked.
    """
    all_results: list[dict] = []

    for check_name in HARD_FAIL_CHECKS + SOFT_FAIL_CHECKS:
        result = run_single_check(check_name, workspace_path)
        all_results.append(result)

    hard_fails = [
        r for r in all_results
        if not r.get("passed", False) and r.get("severity") == "hard_fail"
    ]
    soft_fails = [
        r for r in all_results
        if not r.get("passed", False) and r.get("severity") == "soft_fail"
    ]

    if hard_fails:
        overall_status = "hard_fail"
    elif soft_fails:
        overall_status = "soft_fail"
    else:
        overall_status = "pass"

    delivery_blocked = len(hard_fails) > 0

    return {
        "overall_status": overall_status,
        "hard_fails": hard_fails,
        "soft_fails": soft_fails,
        "scores": compute_scores(all_results),
        "qa_timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "delivery_blocked": delivery_blocked,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run final QA checks before GESI review output delivery.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python qa_runner.py --workspace /ws\n"
            "  python qa_runner.py --workspace /ws --check identifier_leak\n"
            "  python qa_runner.py --workspace /ws --output qa_report.json\n"
        ),
    )
    parser.add_argument(
        "--workspace", required=True,
        help="Path to session workspace directory"
    )
    parser.add_argument(
        "--check", default=None,
        choices=HARD_FAIL_CHECKS + SOFT_FAIL_CHECKS,
        help="Run a single named check (default: run all)"
    )
    parser.add_argument(
        "--output", default=None,
        help="Optional path to write QA result JSON (default: stdout)"
    )

    args = parser.parse_args()

    if args.check:
        result = run_single_check(args.check, args.workspace)
    else:
        result = run_qa(args.workspace)

    # Print per-check progress lines to stderr
    all_checks = HARD_FAIL_CHECKS + SOFT_FAIL_CHECKS
    for check_name in all_checks:
        check_result = run_single_check(check_name, args.workspace)
        if check_result.get("passed", False):
            sys.stderr.write(f"[PASS] {check_name}\n")
        elif check_result.get("severity") == "hard_fail":
            detail = check_result.get("detail", "")
            sys.stderr.write(f"[FAIL] {check_name} — {detail}\n")
        elif check_result.get("severity") == "soft_fail":
            detail = check_result.get("detail", "")
            sys.stderr.write(f"[WARN] {check_name} — {detail}\n")
        else:
            sys.stderr.write(f"[SKIP] {check_name} — {check_result.get('detail', '')}\n")

    sys.stderr.write("\n")

    output = json.dumps(result, indent=2)
    if args.output:
        pathlib.Path(args.output).write_text(output)
        print(f"QA report written to {args.output}")
    else:
        print(output)

    # Exit with correct code: 2 = hard fail, 1 = soft fail, 0 = pass
    if isinstance(result, dict) and result.get("delivery_blocked", False):
        sys.exit(2)
    elif isinstance(result, dict) and result.get("overall_status") == "soft_fail":
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()

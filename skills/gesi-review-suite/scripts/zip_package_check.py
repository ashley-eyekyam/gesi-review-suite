#!/usr/bin/env python3
"""
zip_package_check.py — Validate the GESI Review Suite package scaffold.

Checks a directory or ZIP archive to ensure the package contains all required
files, directories, schemas, valid binary starters, and no runtime workspace data.

Exit codes:
  0 = all checks passed
  1 = one or more check failures (non-hard)
  2 = hard fail (runtime workspace session data found in package)

Usage:
  python3 zip_package_check.py gesi-review-suite/
  python3 zip_package_check.py gesi-review-suite.zip
  python3 zip_package_check.py gesi-review-suite/ --json-output
"""

import argparse
import ast
import csv
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from typing import List, Tuple


# ---------------------------------------------------------------------------
# Result type: (check_name, passed, message)
# ---------------------------------------------------------------------------

CheckResult = Tuple[str, bool, str]
HARD_FAIL_EXIT = 2
SOFT_FAIL_EXIT = 1


# ---------------------------------------------------------------------------
# 1. Package name check
# ---------------------------------------------------------------------------

def check_package_name(root: Path) -> List[CheckResult]:
    """Root directory name must be exactly 'gesi-review-suite'."""
    name = root.name
    passed = (name == "gesi-review-suite")
    return [
        (
            "package_name",
            passed,
            f"Package root name is '{name}'" + ("" if passed else " — expected 'gesi-review-suite'"),
        )
    ]


# ---------------------------------------------------------------------------
# 2. Top-level SKILL.md check
# ---------------------------------------------------------------------------

def check_top_level_skill(root: Path) -> List[CheckResult]:
    """Exactly one SKILL.md at root; its YAML frontmatter must have name == 'gesi-review-suite'."""
    import re

    skill_path = root / "SKILL.md"
    if not skill_path.exists():
        return [("top_level_skill", False, "SKILL.md not found at package root")]

    content = skill_path.read_text(encoding="utf-8")
    # Extract YAML frontmatter between --- delimiters
    fm_match = re.match(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
    if not fm_match:
        return [("top_level_skill", False, "SKILL.md has no YAML frontmatter block")]

    frontmatter = fm_match.group(1)
    name_match = re.search(r"^name:\s*([^\n]+)", frontmatter, re.MULTILINE)
    if not name_match:
        return [("top_level_skill", False, "SKILL.md frontmatter missing 'name' field")]

    name_value = name_match.group(1).strip().strip('"').strip("'")
    passed = (name_value == "gesi-review-suite")
    return [
        (
            "top_level_skill",
            passed,
            f"SKILL.md name is '{name_value}'" + ("" if passed else " — expected 'gesi-review-suite'"),
        )
    ]


# ---------------------------------------------------------------------------
# 3. Required top-level files
# ---------------------------------------------------------------------------

REQUIRED_FILES = [
    "README.md",
    "DISCLAIMER.md",
    "LICENSE.md",
    "VERSION",
    "manifest.yaml",
    "install-check.md",
]


def check_required_files(root: Path) -> List[CheckResult]:
    """All required top-level files must exist."""
    results = []
    for filename in REQUIRED_FILES:
        path = root / filename
        exists = path.exists()
        results.append(
            (
                f"required_file:{filename}",
                exists,
                f"{'Found' if exists else 'MISSING'}: {filename}",
            )
        )
    return results


# ---------------------------------------------------------------------------
# 4. Required directories
# ---------------------------------------------------------------------------

REQUIRED_DIRECTORIES = [
    "brand",
    "internal-skills",
    "intake",
    "hooks",
    "workspace",
    "scripts",
    "schemas",
    "references",
    "prompt-snippets",
    "templates",
    "assets",
    "tests",
    "docs",
]


def check_required_directories(root: Path) -> List[CheckResult]:
    """All required directories must exist."""
    results = []
    for dirname in REQUIRED_DIRECTORIES:
        path = root / dirname
        exists = path.is_dir()
        results.append(
            (
                f"required_dir:{dirname}",
                exists,
                f"{'Found' if exists else 'MISSING'}: {dirname}/",
            )
        )
    return results


# ---------------------------------------------------------------------------
# 5. Internal skill paths
# ---------------------------------------------------------------------------

REQUIRED_SKILLS = [
    "gesi-orchestrator",
    "gesi-ingest-profiler",
    "gesi-privacy-guard",
    "gesi-field-mapper",
    "gesi-indicator-mapper",
    "gesi-disagg-checker",
    "gesi-equity-analyser",
    "gesi-intersection-reviewer",
    "gesi-context-interpreter",
    "gesi-action-planner",
    "gesi-report-builder",
    "gesi-deck-builder",
    "gesi-dashboard-builder",
    "gesi-quality-reviewer",
]


def check_internal_skill_paths(root: Path) -> List[CheckResult]:
    """All 14 named skill directories must exist under internal-skills/."""
    results = []
    for skill_name in REQUIRED_SKILLS:
        path = root / "internal-skills" / skill_name
        exists = path.is_dir()
        results.append(
            (
                f"skill_dir:{skill_name}",
                exists,
                f"{'Found' if exists else 'MISSING'}: internal-skills/{skill_name}/",
            )
        )
    return results


# ---------------------------------------------------------------------------
# 6. Required schema files
# ---------------------------------------------------------------------------

REQUIRED_SCHEMAS = [
    "dashboard_state.schema.json",
    "data_collection_note.schema.json",
    "deck_manifest.schema.json",
    "disagg_review.schema.json",
    "donor_annex.schema.json",
    "equity_analysis.schema.json",
    "field_mapping.schema.json",
    "file_manifest.schema.json",
    "full_review_report.schema.json",
    "indicator_mapping.schema.json",
    "intake.schema.json",
    "interpretation.schema.json",
    "management_brief.schema.json",
    "proposal_pack.schema.json",
    "qa_result.schema.json",
    "recommendations.schema.json",
    "safety_review.schema.json",
    "stage_handoff.schema.json",
    "workspace_state.schema.json",
]


def check_required_schemas(root: Path) -> List[CheckResult]:
    """
    All 19 .schema.json files must exist in schemas/.

    Note: check_all_schemas_valid() (Phase 7) supplements this with correctness
    validation — existence is checked here; validity (Draft 2020-12 meta-validation)
    is checked by check_all_schemas_valid() using glob over *.schema.json.
    """
    results = []
    for schema_name in REQUIRED_SCHEMAS:
        path = root / "schemas" / schema_name
        exists = path.exists()
        results.append(
            (
                f"schema:{schema_name}",
                exists,
                f"{'Found' if exists else 'MISSING'}: schemas/{schema_name}",
            )
        )
    return results


# ---------------------------------------------------------------------------
# 7. Starter binary validation
# ---------------------------------------------------------------------------

def check_starter_binaries(root: Path) -> List[CheckResult]:
    """Validate DOCX, PPTX, and XLSX starter binaries contain scaffold markers."""
    results = []

    # DOCX files in templates/docx/
    docx_dir = root / "templates" / "docx"
    if docx_dir.is_dir():
        from docx import Document

        for docx_path in sorted(docx_dir.glob("*.docx")):
            try:
                doc = Document(str(docx_path))
                text = " ".join(p.text for p in doc.paragraphs)
                has_marker = "scaffolded" in text or "Phase" in text
                rel = docx_path.relative_to(root)
                results.append(
                    (
                        f"binary:{rel}",
                        has_marker,
                        f"DOCX {'has scaffold markers' if has_marker else 'MISSING scaffold markers'}: {rel}",
                    )
                )
            except Exception as exc:
                rel = docx_path.relative_to(root)
                results.append((f"binary:{rel}", False, f"DOCX failed to open {rel}: {exc}"))
    else:
        results.append(("binary:templates/docx", False, "MISSING directory: templates/docx/"))

    # PPTX files in templates/pptx/
    pptx_dirs = [root / "templates" / "pptx"]
    # Also check sample slide deck
    sample_pptx = root / "assets" / "sample-data" / "mixed-evidence-demo" / "sample-slide-deck.pptx"
    if sample_pptx.exists():
        pptx_files_extra = [sample_pptx]
    else:
        pptx_files_extra = []

    from pptx import Presentation

    for pptx_dir in pptx_dirs:
        if pptx_dir.is_dir():
            for pptx_path in sorted(pptx_dir.glob("*.pptx")):
                try:
                    prs = Presentation(str(pptx_path))
                    has_slides = len(prs.slides) >= 1
                    rel = pptx_path.relative_to(root)
                    results.append(
                        (
                            f"binary:{rel}",
                            has_slides,
                            f"PPTX {'has slides' if has_slides else 'MISSING slides'}: {rel}",
                        )
                    )
                except Exception as exc:
                    rel = pptx_path.relative_to(root)
                    results.append((f"binary:{rel}", False, f"PPTX failed to open {rel}: {exc}"))
        else:
            results.append((f"binary:{pptx_dir.relative_to(root)}", False, f"MISSING directory: {pptx_dir.relative_to(root)}/"))

    for pptx_path in pptx_files_extra:
        try:
            prs = Presentation(str(pptx_path))
            has_slides = len(prs.slides) >= 1
            rel = pptx_path.relative_to(root)
            results.append(
                (
                    f"binary:{rel}",
                    has_slides,
                    f"PPTX {'has slides' if has_slides else 'MISSING slides'}: {rel}",
                )
            )
        except Exception as exc:
            rel = pptx_path.relative_to(root)
            results.append((f"binary:{rel}", False, f"PPTX failed to open {rel}: {exc}"))

    if not sample_pptx.exists():
        rel = sample_pptx.relative_to(root)
        results.append((f"binary:{rel}", False, f"MISSING sample PPTX: {rel}"))

    # XLSX files in templates/xlsx/ and sample dataset
    import openpyxl

    xlsx_dir = root / "templates" / "xlsx"
    sample_xlsx = root / "assets" / "sample-data" / "mixed-evidence-demo" / "sample-dataset.xlsx"

    all_xlsx = []
    if xlsx_dir.is_dir():
        all_xlsx.extend(sorted(xlsx_dir.glob("*.xlsx")))
    else:
        results.append(("binary:templates/xlsx", False, "MISSING directory: templates/xlsx/"))

    if sample_xlsx.exists():
        all_xlsx.append(sample_xlsx)
    else:
        rel = sample_xlsx.relative_to(root)
        results.append((f"binary:{rel}", False, f"MISSING sample XLSX: {rel}"))

    for xlsx_path in all_xlsx:
        try:
            wb = openpyxl.load_workbook(str(xlsx_path))
            a1 = wb.active["A1"].value
            has_value = a1 is not None
            rel = xlsx_path.relative_to(root)
            results.append(
                (
                    f"binary:{rel}",
                    has_value,
                    f"XLSX A1 {'has value' if has_value else 'is None'}: {rel}",
                )
            )
        except Exception as exc:
            rel = xlsx_path.relative_to(root)
            results.append((f"binary:{rel}", False, f"XLSX failed to open {rel}: {exc}"))

    return results


# ---------------------------------------------------------------------------
# 8. Internal skill loadability (D-14)
# ---------------------------------------------------------------------------

def check_internal_skill_loadability(root: Path) -> List[CheckResult]:
    """
    Every internal-skills/*/SKILL.md must exist and have required YAML frontmatter fields:
    name, description, phase.
    """
    results = []
    required_fields = {"name", "description", "phase"}
    skills_dir = root / "internal-skills"

    if not skills_dir.is_dir():
        return [("skill_loadable:skills_dir", False, "MISSING directory: internal-skills/")]

    for skill_dir in sorted(skills_dir.iterdir()):
        if not skill_dir.is_dir():
            continue
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            results.append((
                f"skill_loadable:{skill_dir.name}",
                False,
                f"MISSING: internal-skills/{skill_dir.name}/SKILL.md"
            ))
            continue

        content = skill_md.read_text(encoding="utf-8")
        fm_match = re.match(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
        if not fm_match:
            results.append((
                f"skill_loadable:{skill_dir.name}",
                False,
                f"No YAML frontmatter: internal-skills/{skill_dir.name}/SKILL.md"
            ))
            continue

        frontmatter = fm_match.group(1)
        # Extract key names (before the first colon) from non-empty lines
        found = set()
        for line in frontmatter.splitlines():
            line = line.strip()
            if not line or ":" not in line:
                continue
            key = line.split(":", 1)[0].strip()
            found.add(key)

        missing = required_fields - found
        passed = len(missing) == 0
        if passed:
            results.append((
                f"skill_loadable:{skill_dir.name}",
                True,
                f"OK: {skill_dir.name}"
            ))
        else:
            results.append((
                f"skill_loadable:{skill_dir.name}",
                False,
                f"Missing frontmatter fields {sorted(missing)}: {skill_dir.name}"
            ))

    return results


# ---------------------------------------------------------------------------
# 9. All schemas pass Draft 2020-12 validation (D-14)
# ---------------------------------------------------------------------------

def check_all_schemas_valid(root: Path) -> List[CheckResult]:
    """
    All *.schema.json files in schemas/ must pass jsonschema Draft 2020-12
    meta-validation. Uses glob (not hardcoded REQUIRED_SCHEMAS list) to catch
    any schema file present, including intersection_review.schema.json
    which was previously absent from REQUIRED_SCHEMAS.
    """
    import jsonschema

    results = []
    schemas_dir = root / "schemas"

    if not schemas_dir.is_dir():
        return [("schema_valid:schemas_dir", False, "MISSING directory: schemas/")]

    for schema_file in sorted(schemas_dir.glob("*.schema.json")):
        try:
            schema_text = schema_file.read_text(encoding="utf-8")
            schema = json.loads(schema_text)
            jsonschema.Draft202012Validator.check_schema(schema)
            results.append((
                f"schema_valid:{schema_file.name}",
                True,
                f"OK: {schema_file.name}"
            ))
        except json.JSONDecodeError as exc:
            results.append((
                f"schema_valid:{schema_file.name}",
                False,
                f"INVALID JSON: {schema_file.name} — {exc}"
            ))
        except Exception as exc:
            results.append((
                f"schema_valid:{schema_file.name}",
                False,
                f"INVALID: {schema_file.name} — {exc}"
            ))

    return results


# ---------------------------------------------------------------------------
# 10. Sample data files are parseable (D-14)
# ---------------------------------------------------------------------------

def check_sample_data_valid(root: Path) -> List[CheckResult]:
    """
    All CSV and JSON files in assets/sample-data/ must be parseable.
    CSV files must not raise exceptions on csv.reader iteration.
    JSON files must not raise json.JSONDecodeError.
    Skips subdirectories (e.g. mixed-evidence-demo/).
    """
    results = []
    sample_data_dir = root / "assets" / "sample-data"

    if not sample_data_dir.is_dir():
        return [("sample_data_valid:sample_data_dir", False, "MISSING directory: assets/sample-data/")]

    for item in sorted(sample_data_dir.iterdir()):
        if item.is_dir():
            # Skip subdirectories like mixed-evidence-demo/
            continue
        suffix = item.suffix.lower()

        if suffix == ".csv":
            try:
                with open(item, newline="", encoding="utf-8") as f:
                    reader = csv.reader(f)
                    # Read first 3 rows to verify parseability
                    for i, row in enumerate(reader):
                        if i >= 3:
                            break
                results.append((
                    f"sample_data_valid:{item.name}",
                    True,
                    f"OK: {item.name}"
                ))
            except Exception as exc:
                results.append((
                    f"sample_data_valid:{item.name}",
                    False,
                    f"CSV parse error: {item.name} — {exc}"
                ))
        elif suffix == ".json":
            try:
                json.loads(item.read_text(encoding="utf-8"))
                results.append((
                    f"sample_data_valid:{item.name}",
                    True,
                    f"OK: {item.name}"
                ))
            except json.JSONDecodeError as exc:
                results.append((
                    f"sample_data_valid:{item.name}",
                    False,
                    f"JSON parse error: {item.name} — {exc}"
                ))
        # Skip other file types

    return results


# ---------------------------------------------------------------------------
# 11. Hook scripts have valid Python syntax (D-14, T-07-04)
# ---------------------------------------------------------------------------

def check_hook_scripts_executable(root: Path) -> List[CheckResult]:
    """
    All *.py files in hooks/ (except __init__.py) must have valid Python syntax.
    Uses ast.parse() to verify without executing code (no exec/eval).
    """
    results = []
    hooks_dir = root / "hooks"

    if not hooks_dir.is_dir():
        return [("hook_syntax_valid:hooks_dir", False, "MISSING directory: hooks/")]

    for hook_file in sorted(hooks_dir.glob("*.py")):
        if hook_file.name == "__init__.py":
            continue
        try:
            source_text = hook_file.read_text(encoding="utf-8")
            ast.parse(source_text)
            results.append((
                f"hook_syntax_valid:{hook_file.name}",
                True,
                f"OK: {hook_file.name}"
            ))
        except SyntaxError as exc:
            results.append((
                f"hook_syntax_valid:{hook_file.name}",
                False,
                f"Syntax error: {hook_file.name} — {exc}"
            ))

    return results


# ---------------------------------------------------------------------------
# 12. Bidirectional manifest validation (D-15)
# ---------------------------------------------------------------------------

def check_bidirectional_manifest(root: Path) -> List[CheckResult]:
    """
    Forward check: every path declared in manifest.yaml exists on disk.
    Reverse check: every file on disk (excluding workspace, __pycache__, .git,
    .gitkeep, .pyc) is declared in manifest.yaml.
    Uses yaml.safe_load() (T-07-05 mitigation — never yaml.load()).
    """
    import yaml

    results = []
    manifest_path = root / "manifest.yaml"

    if not manifest_path.exists():
        return [("manifest_bidirectional", False, "MISSING: manifest.yaml")]

    try:
        manifest_text = manifest_path.read_text(encoding="utf-8")
        manifest = yaml.safe_load(manifest_text)
    except yaml.YAMLError as exc:
        return [("manifest_bidirectional", False, f"YAML parse error: manifest.yaml — {exc}")]

    # Get declared files list — the manifest may use a different key
    # Inspect the actual structure; look for a "files" key or similar
    declared_paths = None
    if isinstance(manifest, dict):
        # Look for 'files' key first
        if "files" in manifest:
            declared_paths = manifest["files"]
        else:
            # No files key found — manifest is metadata only
            return [("manifest_bidirectional", False,
                     "manifest.yaml has no 'files' key — bill of materials not declared")]

    if declared_paths is None:
        return [("manifest_bidirectional", False,
                 "manifest.yaml 'files' key is empty — bill of materials not declared")]

    if not isinstance(declared_paths, (list, tuple)):
        return [("manifest_bidirectional", False,
                 "manifest.yaml 'files' key is not a list")]

    declared_set = set(str(p) for p in declared_paths)

    # --- Forward check ---
    for rel_path in sorted(declared_paths):
        exists = (root / rel_path).exists()
        results.append((
            f"manifest_forward:{rel_path}",
            exists,
            f"{'OK' if exists else 'MISSING ON DISK'}: {rel_path}"
        ))

    # --- Reverse check ---
    EXCLUDE_DIRS = {"workspace", "__pycache__", ".git"}
    EXCLUDE_SUFFIXES = {".pyc", ".gitkeep"}

    for fpath in sorted(root.rglob("*")):
        if fpath.is_dir():
            continue
        rel = str(fpath.relative_to(root))
        # Skip excluded directories and file types
        parts = fpath.parts
        if any(excluded in parts for excluded in EXCLUDE_DIRS):
            continue
        if fpath.suffix in EXCLUDE_SUFFIXES or fpath.name in {".gitkeep"}:
            continue
        # Skip the manifest itself (it's the source of truth, not required to list itself)
        if rel == "manifest.yaml":
            continue
        in_manifest = rel in declared_set
        results.append((
            f"manifest_reverse:{rel}",
            in_manifest,
            f"{'OK' if in_manifest else 'NOT IN MANIFEST'}: {rel}"
        ))

    return results


# ---------------------------------------------------------------------------
# 13. No workspace session data — HARD FAIL
# ---------------------------------------------------------------------------

def check_no_workspace_sessions(root: Path) -> Tuple[List[CheckResult], bool]:
    """
    HARD FAIL if any workspace/<session_id>/ subdirectory is found.

    Allowed files at workspace/ level: .gitkeep, README.md, workspace_schema.json
    Any subdirectory is treated as a runtime session — hard fail.
    Returns (results, hard_fail_triggered).
    """
    ALLOWED_WORKSPACE_NAMES = {".gitkeep", "README.md", "workspace_schema.json"}

    workspace_dir = root / "workspace"
    results = []
    hard_fail = False
    offending_paths = []

    if not workspace_dir.is_dir():
        results.append(("workspace_no_sessions", False, "MISSING directory: workspace/"))
        return results, False

    for item in workspace_dir.iterdir():
        # Reject path traversal attempts
        try:
            pure = PurePosixPath(item.name)
            if ".." in pure.parts:
                offending_paths.append(str(item))
                hard_fail = True
                continue
        except Exception:
            offending_paths.append(str(item))
            hard_fail = True
            continue

        if item.name not in ALLOWED_WORKSPACE_NAMES:
            offending_paths.append(str(item.relative_to(root)))
            hard_fail = True

    if hard_fail:
        msg = (
            "HARD FAIL — runtime workspace session data found in package: "
            + ", ".join(offending_paths)
        )
        results.append(("workspace_no_sessions", False, msg))
    else:
        results.append(("workspace_no_sessions", True, "workspace/ contains only allowed skeleton files"))

    return results, hard_fail


# ---------------------------------------------------------------------------
# ZIP file handling
# ---------------------------------------------------------------------------

def validate_zip_paths(zf: zipfile.ZipFile) -> Tuple[bool, List[str]]:
    """
    Check all ZIP entry names for path traversal sequences.
    Returns (safe, offending_names).
    Uses pathlib.PurePosixPath to detect '..' components.
    """
    offending = []
    for name in zf.namelist():
        try:
            pure = PurePosixPath(name)
            if ".." in pure.parts:
                offending.append(name)
        except Exception:
            offending.append(name)
    return (len(offending) == 0), offending


def extract_zip_to_temp(zip_path: Path) -> Tuple[Path, str]:
    """Extract ZIP to a temporary directory and return (extracted_root, package_name)."""
    tmpdir = tempfile.mkdtemp(prefix="gesi_check_")
    with zipfile.ZipFile(str(zip_path)) as zf:
        safe, offending = validate_zip_paths(zf)
        if not safe:
            shutil.rmtree(tmpdir, ignore_errors=True)
            raise ValueError(
                f"ZIP path traversal detected in entries: {offending[:5]}"
            )
        zf.extractall(tmpdir)

    # Find the extracted root (should be a single top-level directory)
    extracted_items = list(Path(tmpdir).iterdir())
    if len(extracted_items) == 1 and extracted_items[0].is_dir():
        return extracted_items[0], extracted_items[0].name
    else:
        # Multiple items or no directory — use tmpdir itself
        return Path(tmpdir), zip_path.stem


# ---------------------------------------------------------------------------
# Main orchestration
# ---------------------------------------------------------------------------

def run_all_checks(root: Path) -> Tuple[List[CheckResult], bool]:
    """
    Run all check functions and return (all_results, hard_fail_triggered).
    """
    all_results: List[CheckResult] = []
    hard_fail = False

    all_results.extend(check_package_name(root))
    all_results.extend(check_top_level_skill(root))
    all_results.extend(check_required_files(root))
    all_results.extend(check_required_directories(root))
    all_results.extend(check_internal_skill_paths(root))
    all_results.extend(check_required_schemas(root))
    all_results.extend(check_starter_binaries(root))
    all_results.extend(check_internal_skill_loadability(root))
    all_results.extend(check_all_schemas_valid(root))
    all_results.extend(check_sample_data_valid(root))
    all_results.extend(check_hook_scripts_executable(root))
    all_results.extend(check_bidirectional_manifest(root))

    workspace_results, workspace_hard_fail = check_no_workspace_sessions(root)
    all_results.extend(workspace_results)
    if workspace_hard_fail:
        hard_fail = True

    return all_results, hard_fail


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Validate the GESI Review Suite package scaffold. "
            "Pass a directory or ZIP file path. "
            "Exit 0 = passed, 1 = failures, 2 = hard fail (runtime data found)."
        )
    )
    parser.add_argument(
        "path",
        help="Path to a gesi-review-suite/ directory or gesi-review-suite.zip",
    )
    parser.add_argument(
        "--json-output",
        action="store_true",
        help="Output results as JSON to stdout (human summary always goes to stderr).",
    )
    args = parser.parse_args()

    target = Path(args.path)
    tmp_dir = None

    try:
        if not target.exists():
            print(f"ERROR: path does not exist: {target}", file=sys.stderr)
            sys.exit(1)

        if target.is_file() and target.suffix.lower() == ".zip":
            # ZIP mode
            print(f"Extracting ZIP: {target}", file=sys.stderr)
            root, pkg_name = extract_zip_to_temp(target)
            tmp_dir = root.parent if root != target else None
            print(f"Extracted root: {root}", file=sys.stderr)
        elif target.is_dir():
            root = target
        else:
            print(f"ERROR: path is not a directory or .zip file: {target}", file=sys.stderr)
            sys.exit(1)

        results, hard_fail = run_all_checks(root)

        # Human summary to stderr
        passed_count = sum(1 for _, p, _ in results if p)
        failed_count = sum(1 for _, p, _ in results if not p)
        total_count = len(results)

        print("\n=== GESI Review Suite Package Check ===", file=sys.stderr)
        print(f"Target: {root}", file=sys.stderr)
        print(f"Total checks: {total_count} | Passed: {passed_count} | Failed: {failed_count}", file=sys.stderr)

        if failed_count > 0:
            print("\nFailed checks:", file=sys.stderr)
            for check_name, passed, msg in results:
                if not passed:
                    prefix = "[HARD FAIL]" if "workspace_no_sessions" in check_name and hard_fail else "[FAIL]"
                    print(f"  {prefix} {msg}", file=sys.stderr)

        if passed_count == total_count:
            print("\nResult: ALL CHECKS PASSED", file=sys.stderr)
        elif hard_fail:
            print("\nResult: HARD FAIL — package contains runtime session data", file=sys.stderr)
        else:
            print(f"\nResult: {failed_count} check(s) failed", file=sys.stderr)

        # JSON output to stdout
        if args.json_output:
            output = {
                "target": str(root),
                "total": total_count,
                "passed": passed_count,
                "failed": failed_count,
                "hard_fail": hard_fail,
                "checks": [
                    {"name": name, "passed": passed, "message": msg}
                    for name, passed, msg in results
                ],
            }
            print(json.dumps(output, indent=2))

        if hard_fail:
            sys.exit(HARD_FAIL_EXIT)
        elif failed_count > 0:
            sys.exit(SOFT_FAIL_EXIT)
        else:
            sys.exit(0)

    finally:
        # Clean up temp dir if we extracted a ZIP
        if tmp_dir is not None and tmp_dir.exists():
            shutil.rmtree(str(tmp_dir), ignore_errors=True)


if __name__ == "__main__":
    main()

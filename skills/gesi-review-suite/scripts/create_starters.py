#!/usr/bin/env python3
"""
create_starters.py — Generate valid binary starter files for GESI Review Suite.

Creates all named DOCX, PPTX, and XLSX template files and sample data binaries
as minimal valid starter files. This script is idempotent: running it again
regenerates the same starter content.

Run from the project root:
    python3 gesi-review-suite/scripts/create_starters.py

Or with options:
    python3 gesi-review-suite/scripts/create_starters.py --dry-run
    python3 gesi-review-suite/scripts/create_starters.py --output-root /path/to/root
"""

import argparse
import sys
from pathlib import Path

# PACKAGE_ROOT is the gesi-review-suite/ directory (parent of scripts/)
PACKAGE_ROOT = Path(__file__).parent.parent


def create_starter_docx(path: str, template_name: str, phase: int) -> None:
    """Create a valid minimal DOCX starter file with scaffold markers."""
    from docx import Document

    doc = Document()
    doc.add_heading(f"GESI Review Suite — {template_name}", level=0)
    doc.add_paragraph(
        f"Status: scaffolded; implementation belongs to Phase {phase}."
    )
    doc.add_paragraph(
        "This template will be populated with Eyekyam-branded content, "
        "section structure, and style settings during Phase 6 implementation."
    )
    doc.add_heading("Placeholder Sections", level=1)
    for section in [
        "Cover Page",
        "Executive Summary",
        "Content",
        "Annexes",
        "Human Review Checklist",
    ]:
        doc.add_paragraph(f"[TODO Phase {phase}] {section}", style="List Bullet")
    doc.save(path)


def create_starter_pptx(path: str, template_name: str, phase: int) -> None:
    """Create a valid minimal PPTX starter file with scaffold markers."""
    from pptx import Presentation

    prs = Presentation()
    slide_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(slide_layout)
    title = slide.shapes.title
    title.text = f"GESI Review Suite — {template_name}"
    if len(slide.placeholders) > 1:
        body = slide.placeholders[1]
        body.text = f"Status: scaffolded; implementation belongs to Phase {phase}."
    prs.save(path)


def create_starter_xlsx(path: str, template_name: str, phase: int) -> None:
    """Create a valid minimal XLSX starter file with scaffold markers."""
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Starter"
    ws["A1"] = f"GESI Review Suite — {template_name}"
    ws["A2"] = f"Status: scaffolded; implementation belongs to Phase {phase}."
    ws["A3"] = "This workbook structure will be implemented in the appropriate phase."
    ws["A4"] = "Column headers and data validation will be added during implementation."
    wb.save(path)


# List of (relative_path_from_package_root, template_name, phase, file_type)
CREATE_PLAN = [
    # DOCX templates
    (
        "templates/docx/full-gesi-review.docx",
        "Full GESI Review Report",
        6,
        "docx",
    ),
    (
        "templates/docx/donor-inclusion-annex.docx",
        "Donor Inclusion Annex",
        6,
        "docx",
    ),
    (
        "templates/docx/management-brief.docx",
        "Management Brief",
        6,
        "docx",
    ),
    (
        "templates/docx/proposal-evidence-pack.docx",
        "Proposal Evidence Pack",
        6,
        "docx",
    ),
    (
        "templates/docx/data-collection-improvement-note.docx",
        "Data Collection Improvement Note",
        6,
        "docx",
    ),
    # PPTX templates
    (
        "templates/pptx/gesi-client-presentation.pptx",
        "GESI Client Presentation",
        6,
        "pptx",
    ),
    (
        "templates/pptx/donor-summary-deck.pptx",
        "Donor Summary Deck",
        6,
        "pptx",
    ),
    (
        "templates/pptx/management-decision-deck.pptx",
        "Management Decision Deck",
        6,
        "pptx",
    ),
    # XLSX templates
    (
        "templates/xlsx/disaggregation-matrix.xlsx",
        "Disaggregation Matrix",
        4,
        "xlsx",
    ),
    (
        "templates/xlsx/indicator-map.xlsx",
        "Indicator Map",
        3,
        "xlsx",
    ),
    (
        "templates/xlsx/action-matrix.xlsx",
        "Action Matrix",
        5,
        "xlsx",
    ),
    (
        "templates/xlsx/suppression-log.xlsx",
        "Suppression Log",
        3,
        "xlsx",
    ),
    # Sample data binaries
    (
        "assets/sample-data/mixed-evidence-demo/sample-dataset.xlsx",
        "Sample Dataset Demo",
        3,
        "xlsx",
    ),
    (
        "assets/sample-data/mixed-evidence-demo/sample-slide-deck.pptx",
        "Sample Slide Deck Demo",
        3,
        "pptx",
    ),
]


CREATORS = {
    "docx": create_starter_docx,
    "pptx": create_starter_pptx,
    "xlsx": create_starter_xlsx,
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate valid binary starter files for GESI Review Suite templates and sample data."
    )
    parser.add_argument(
        "--output-root",
        default=None,
        help="Override package root directory (default: parent of scripts/)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print files that would be created without writing them.",
    )
    args = parser.parse_args()

    package_root = Path(args.output_root) if args.output_root else PACKAGE_ROOT

    print(f"Package root: {package_root}")
    print()

    successes = []
    failures = []

    for rel_path, template_name, phase, file_type in CREATE_PLAN:
        output_path = package_root / rel_path

        if args.dry_run:
            print(f"  [dry-run] would create: {rel_path}  ({file_type}, Phase {phase})")
            successes.append(rel_path)
            continue

        output_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            creator = CREATORS[file_type]
            creator(str(output_path), template_name, phase)
            size = output_path.stat().st_size
            print(f"  Created: {rel_path} ({size:,} bytes)")
            successes.append(rel_path)
        except Exception as exc:
            print(f"  FAILED: {rel_path} — {exc}", file=sys.stderr)
            failures.append((rel_path, str(exc)))

    print()
    print(f"Summary: {len(successes)} created, {len(failures)} failed")

    if failures:
        print("Failed files:", file=sys.stderr)
        for path, err in failures:
            print(f"  {path}: {err}", file=sys.stderr)
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()

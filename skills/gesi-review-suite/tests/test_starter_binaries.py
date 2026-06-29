"""
test_starter_binaries.py — Validate GESI Review Suite binary starter files.

Tests that all generated DOCX, PPTX, and XLSX binary starters:
  - Open without exception
  - Contain scaffold marker text (DOCX)
  - Have at least one slide (PPTX)
  - Have a non-None A1 cell value (XLSX)

Run from the project root:
    python3 -m pytest gesi-review-suite/tests/test_starter_binaries.py -v
"""

import pathlib

import openpyxl
import pytest
from docx import Document
from pptx import Presentation

# Paths are relative to this test file's location
_THIS_DIR = pathlib.Path(__file__).parent
_PACKAGE_ROOT = _THIS_DIR.parent  # gesi-review-suite/

_DOCX_DIR = _PACKAGE_ROOT / "templates" / "docx"
_PPTX_DIR = _PACKAGE_ROOT / "templates" / "pptx"
_XLSX_DIR = _PACKAGE_ROOT / "templates" / "xlsx"
_SAMPLE_DIR = _PACKAGE_ROOT / "assets" / "sample-data" / "mixed-evidence-demo"

# Collect DOCX files
_DOCX_FILES = sorted(_DOCX_DIR.glob("*.docx")) if _DOCX_DIR.is_dir() else []

# Collect PPTX files (templates + sample slide deck)
_PPTX_FILES = sorted(_PPTX_DIR.glob("*.pptx")) if _PPTX_DIR.is_dir() else []
_SAMPLE_PPTX = _SAMPLE_DIR / "sample-slide-deck.pptx"
if _SAMPLE_PPTX.exists():
    _PPTX_FILES = list(_PPTX_FILES) + [_SAMPLE_PPTX]

# Collect XLSX files (templates + sample dataset)
_XLSX_FILES = sorted(_XLSX_DIR.glob("*.xlsx")) if _XLSX_DIR.is_dir() else []
_SAMPLE_XLSX = _SAMPLE_DIR / "sample-dataset.xlsx"
if _SAMPLE_XLSX.exists():
    _XLSX_FILES = list(_XLSX_FILES) + [_SAMPLE_XLSX]


# ---------------------------------------------------------------------------
# DOCX tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("docx_path", _DOCX_FILES, ids=[p.name for p in _DOCX_FILES])
def test_docx_opens_and_has_scaffold_markers(docx_path: pathlib.Path) -> None:
    """DOCX file must open via python-docx and contain scaffold marker text."""
    doc = Document(str(docx_path))
    assert len(doc.paragraphs) >= 2, f"{docx_path.name}: expected at least 2 paragraphs"
    full_text = " ".join(p.text for p in doc.paragraphs)
    assert "scaffolded" in full_text or "Phase" in full_text, (
        f"{docx_path.name}: scaffold marker ('scaffolded' or 'Phase') not found in document text"
    )


# ---------------------------------------------------------------------------
# PPTX tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("pptx_path", _PPTX_FILES, ids=[p.name for p in _PPTX_FILES])
def test_pptx_opens_and_has_slides(pptx_path: pathlib.Path) -> None:
    """PPTX file must open via python-pptx and have at least one slide."""
    prs = Presentation(str(pptx_path))
    assert len(prs.slides) >= 1, (
        f"{pptx_path.name}: expected at least 1 slide, got {len(prs.slides)}"
    )


# ---------------------------------------------------------------------------
# XLSX tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("xlsx_path", _XLSX_FILES, ids=[p.name for p in _XLSX_FILES])
def test_xlsx_opens_and_has_a1_value(xlsx_path: pathlib.Path) -> None:
    """XLSX file must open via openpyxl and have a non-None A1 cell value."""
    wb = openpyxl.load_workbook(str(xlsx_path))
    ws = wb.active
    assert ws["A1"].value is not None, (
        f"{xlsx_path.name}: A1 cell value is None — expected scaffold header text"
    )

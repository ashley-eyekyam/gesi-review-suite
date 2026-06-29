# File Type Rules

**Status: loaded by relative path only — not a top-level skill.**

This file defines the detection and routing rules for all supported input file types. These rules govern how the ingest profiler identifies each file format (by extension and MIME type), which extraction script to invoke, what output format to expect, and how to handle unsupported or ambiguous file types gracefully.

## Supported Format Allowlist

The following formats are supported and routed to their corresponding extractors:

| Format | Extension | Extractor Script | Notes |
|--------|-----------|------------------|-------|
| CSV | `.csv` | `extract_xlsx.py` (pandas) | Tabular, column headers in first row |
| XLSX | `.xlsx` | `extract_xlsx.py` (openpyxl) | Modern Excel workbook format |
| XLS | `.xls` | `extract_xlsx.py` (xlrd) | Legacy Excel format |
| ODS | `.ods` | `extract_xlsx.py` (odfpy via pandas) | OpenDocument Spreadsheet |
| JSON | `.json` | `extract_xlsx.py` (pandas) | JSON tabular or structured data |
| Markdown | `.md` | `extract_docx.py` (text) | Narrative or mixed evidence |
| TXT | `.txt` | `extract_docx.py` (text) | Plain text narrative |
| DOCX | `.docx` | `extract_docx.py` (python-docx) | Word document — paragraphs, headings, tables |
| PDF | `.pdf` | `extract_pdf.py` (pypdf + pdfplumber) | Two-layer: pypdf for text, pdfplumber for tables; scanned PDFs flagged `ocr_needed: true` |
| PPTX | `.pptx` | `extract_pptx.py` (python-pptx) | Slide text, speaker notes, chart metadata, image references |
| PNG | `.png` | `extract_image_manifest.py` (Pillow) | Manifest-only — dimensions, format, file size, restricted EXIF; no content extraction |
| JPG/JPEG | `.jpg`, `.jpeg` | `extract_image_manifest.py` (Pillow) | Manifest-only — same as PNG |
| WebP | `.webp` | `extract_image_manifest.py` (Pillow) | Manifest-only — same as PNG |

## Unsupported Format Handling

- **TSV and other unlisted tabular formats**: Write a manifest entry with `status: unsupported` and `reason: "unsupported file format: .tsv"`. Do NOT halt processing — other files in the batch continue normally.
- **Any extension not in the supported allowlist**: Same unsupported response with format-specific reason. Log a warning in the handoff but continue with remaining files.
- **Binary files with a text-file extension**: Corrupt or binary-content CSV/JSON files are detected by content validation and written as `status: failed` with an appropriate reason.

## Image Handling

- Images are manifest-only entries — no content extraction, no face detection, no gender inference, no appearance-based classification
- Pillow reads: format, width, height, mode, file size, restricted EXIF metadata (camera model, date only)
- `inference_performed: false` is recorded for every image entry
- OCR is never performed at ingestion — scanned PDFs and textless images get `ocr_needed: true` and a status of `partial`

## Size Limits

No hard size limits at ingestion. Very large files (100+ pages PDF, multi-sheet XLSX with 100k+ rows) are processed as-is; extraction warnings are added to the manifest if processing is slow or partial. Downstream stages may set their own limits.

## D-07 Pre-scan

Before any file is marked as downstream-ready, the ingestion hook runs a direct-identifier pre-scan against column headers (tabular files) and available text snippets. Files matching `direct_identifiers`, `contact_details`, `location_identifiers`, or `biometric` patterns from `sensitive-fields.yaml` receive a per-file hard stop with `required_user_action: "remove or redact direct identifiers and re-upload"` and are excluded from extraction, profiling, and downstream-readiness lists. Clean files in the same batch continue uninterrupted.

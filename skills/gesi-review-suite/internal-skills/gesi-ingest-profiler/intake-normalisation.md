# Intake Normalisation

**Status: loaded by relative path only — not a top-level skill.**

This file defines the normalisation rules for converting raw user inputs (uploaded files, pasted text, narrative sections) into the standard internal formats used by downstream stage skills. These rules govern how the ingest profiler handles each input modality: how tabular data is cleaned and represented, how document sections are segmented, and how mixed-evidence inputs are inventoried.

## Tabular Normalisation

- Column names are trimmed of leading/trailing whitespace and normalised to lowercase for matching against `common-field-names.yaml` and `common-category-values.yaml` aliases
- Encoding detection: source files are read as UTF-8 with fallback to latin-1; binary content (>15% non-printable ASCII) is rejected as corrupt
- Type inference: pandas dtype detection per column (string, numeric, date, boolean); date columns are parsed via `pd.to_datetime()` where the dtype is object and values match ISO or common date patterns
- Missingness: NaN/null values are recorded as `null_rate` per column in `data_profile.json`; zero-length strings in string columns are treated as missing
- Original values are preserved unchanged in `inputs/`; normalised tabular data is written as separate copies to `normalised/`

## Pasted Table Parsing

- Detected paste formats: comma-delimited (CSV), pipe-delimited, and space-aligned (detected by consistent column spacing)
- Pasted tables are written to `inputs/pasted_<n>.csv` (preserved unchanged) and normalised to `normalised/pasted_<n>.csv` plus `normalised/pasted_<n>.json`
- Each pasted item gets a manifest entry with `source_type: pasted`, `paste_index` (chat message order), `timestamp`, and `sha256_of_content` for deduplication

## Narrative Section Segmentation

- Long documents are split at heading boundaries (`#`, `##`, `###` in Markdown; `Heading 1`, `Heading 2` in DOCX) into headed sections for model context management
- Each section in the extracted text is tagged with its source document and heading level
- Pasted narrative is written to `inputs/pasted_note_<n>.md` (preserved unchanged)

## Manifest and Profile Separation

`file_manifest.json` and `data_profile.json` are separate artifacts:

- **`file_manifest.json`**: Tracks every source file or paste entry with SHA-256 fingerprint, size, MIME type, ingestion status, D-07 direct-identifier flag, dedupe flag, OCR flag, paste metadata, and extraction warnings. Artifacts are linked to profile entries by `source_id` and `sha256`.
- **`data_profile.json`**: Contains ING-05/08 profile per tabular source file with readiness ratings, field analysis, and sensitive field warnings. Each entry cross-references its manifest source via `source_id` and `sha256`.

This separation ensures that profile data can be updated without regenerating the manifest, and that new analysis passes can add profile entries without affecting the manifest structure.

## Mixed-Evidence Inventory

- When a session has both tabular and document inputs, the file manifest represents combined evidence as a flat list of entries with `format` and `source_type` fields distinguishing file uploads from pasted content
- Downstream skills (field mapper, indicator mapper) consume both `file_manifest.json` and `data_profile.json` to understand available evidence types

## Encoding and Locale Handling

- All output is UTF-8; source encoding is detected or latin-1 fallback
- Numeric formats: both comma-as-decimal and dot-as-decimal are supported and normalised to Python float during type inference
- Currency symbols in column names or values are preserved (not stripped or interpreted)

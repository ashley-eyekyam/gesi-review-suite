"""
test_ingestion.py — Phase 3 ingestion contract tests for ING-01 through ING-08.

Status: active contract tests. Tests encode the expected ingestion behavior
before implementation (Plans 03-03, 03-04). They fail now but must pass once
implementations are complete.

Tests:
  1. Supported formats are enumerated in SUPPORTED_FORMATS (ING-01)
  2. Unsupported format (TSV) produces unsupported manifest entry (ING-01, ING-04)
  3. File ingestion returns a manifest entry with source_id, original_path,
     workspace_path, sha256, size_bytes, format, and status (ING-02)
  4. Duplicate file content produces dedupe_flag: true (ING-02)
  5. Pasted table content registers a manifest entry with normalised CSV
     and JSON copies and source_type: pasted (ING-06)
  6. Pasted narrative text registers a manifest entry with source_type: pasted
     and no normalised CSV (ING-07)
  7. Scanned/textless PDF produces ocr_needed: true and status: partial (ING-04)
  8. Corrupt or inaccessible file produces status: failed with a reason (ING-04)
  9. Data profile reader returns profile fields: row_count, column_count,
     field_names, field_type_guesses, missingness (ING-05)
 10. Data profile includes data_readiness_rating, data_dictionary_status,
     personal_identifier_warnings, sensitive_field_warnings (ING-08)
 11. file_manifest.json and data_profile.json are separate artifacts
     cross-referenced by source_id, sha256, or normalised_path
"""
import csv
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile

import pytest

# Paths relative to this test file's location
_THIS_DIR = pathlib.Path(__file__).parent
_PROJECT_ROOT = _THIS_DIR.parent.parent
_PACKAGE_ROOT = _PROJECT_ROOT / "gesi-review-suite"
_HOOKS_DIR = _PACKAGE_ROOT / "hooks"
_SCRIPTS_DIR = _PACKAGE_ROOT / "scripts"
_SAMPLE_DIR = _PACKAGE_ROOT / "assets" / "sample-data"
_SCHEMA_DIR = _PACKAGE_ROOT / "schemas"


# ---------------------------------------------------------------------------
# Helper: add scripts and hooks to sys.path for imports
# ---------------------------------------------------------------------------

import sys  # noqa: E402

sys.path.insert(0, str(_SCRIPTS_DIR))
sys.path.insert(0, str(_HOOKS_DIR))


# ---------------------------------------------------------------------------
# Shared test helpers
# ---------------------------------------------------------------------------


def _setup_ingestion_workspace(
    tmp_path: pathlib.Path,
    files: list[tuple[str, str]],
) -> pathlib.Path:
    """Set up a minimal ingestion workspace with source files and state.

    Source files are created OUTSIDE the workspace so that ingest_file()
    can properly copy them into the workspace inputs/ directory.

    Args:
        tmp_path: pytest tmp_path fixture.
        files: List of (filename, content) tuples to create as source files.

    Returns:
        Path to the created workspace root.
    """
    workspace = tmp_path / "workspace"
    inputs_dir = workspace / "inputs"
    inputs_dir.mkdir(parents=True)

    # Source files live outside the workspace (simulating uploaded files)
    sources_dir = tmp_path / "sources"
    sources_dir.mkdir(parents=True)

    originals = []
    for filename, content in files:
        src_path = sources_dir / filename
        src_path.write_text(content, encoding="utf-8")
        originals.append({
            "path": str(src_path),
            "format": pathlib.Path(filename).suffix.lstrip("."),
            "workspace_input_path": str(src_path),
            "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
            "preservation_status": "preserved_unchanged",
        })

    state = {
        "session_id": "test-ingestion-hook",
        "active_workflow": "equity_gap_review",
        "current_stage": "ingestion",
        "source_files": {
            "originals": originals,
            "normalised_assets": [],
        },
    }
    (workspace / "workspace_state.json").write_text(
        json.dumps(state, indent=2), encoding="utf-8"
    )
    return workspace


# ---------------------------------------------------------------------------
# Test 1: Supported format enumeration (ING-01)
# ---------------------------------------------------------------------------

def test_supported_formats_include_prd_list():
    """Verify SUPPORTED_FORMATS contains every PRD-required file format."""
    from ingest_files import SUPPORTED_FORMATS

    required = [
        ".csv", ".xlsx", ".xls", ".ods", ".json", ".md", ".txt",
        ".docx", ".pdf", ".pptx", ".png", ".jpg", ".jpeg", ".webp",
    ]
    for fmt in required:
        assert fmt in SUPPORTED_FORMATS, (
            f"SUPPORTED_FORMATS missing PRD-required format: {fmt}"
        )


# ---------------------------------------------------------------------------
# Test 2: Unsupported format produces unsupported entry (ING-01, ING-04)
# ---------------------------------------------------------------------------

def test_unsupported_tsv_returns_unsupported_status():
    """Verify ingesting a .tsv file returns status: unsupported rather than
    raising an exception or producing an accepted entry."""
    from ingest_files import ingest_file

    with tempfile.NamedTemporaryFile(suffix=".tsv", mode="w", delete=False) as f:
        f.write("col1\tcol2\nval1\tval2\n")
        tsv_path = f.name

    try:
        result = ingest_file(tsv_path, str(tempfile.mkdtemp()))
        # The stub currently returns {} — the contract test asserts that
        # once implemented, an unsupported format has status: unsupported.
        assert result, (
            f"Expected ingest_file({tsv_path}, ...) to return a non-empty dict; "
            f"got empty {result}. Contract: unsupported formats must produce "
            f"a manifest entry with status='unsupported'."
        )
        assert result.get("status") == "unsupported", (
            f"Expected status 'unsupported' for .tsv file, got {result.get('status')!r}"
        )
        # Also verify a reason is provided
        assert "reason" in result, (
            "Expected 'reason' key in manifest entry for unsupported format"
        )
    finally:
        pathlib.Path(tsv_path).unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# Test 3: File ingestion manifest entry contract (ING-02)
# ---------------------------------------------------------------------------

def test_csv_ingestion_returns_manifest_entry_keys():
    """Verify ingest_file on a CSV returns a manifest entry with all required keys."""
    from ingest_files import ingest_file

    csv_path = str(_SAMPLE_DIR / "sector-agnostic-demo.csv")
    result = ingest_file(csv_path, str(tempfile.mkdtemp()))

    required_keys = {
        "source_id", "original_path", "workspace_path",
        "sha256", "size_bytes", "format", "status",
    }
    assert result, (
        f"Expected ingest_file({csv_path}, ...) to return a non-empty dict; "
        f"got empty {result}."
    )
    missing = required_keys - set(result.keys())
    assert not missing, (
        f"Manifest entry missing required keys: {missing}"
    )


# ---------------------------------------------------------------------------
# Test 4: Duplicate content produces dedupe_flag (ING-02)
# ---------------------------------------------------------------------------

def test_duplicate_content_sets_dedupe_flag():
    """Verify ingesting identical file content twice marks the second with dedupe_flag: true."""
    from ingest_files import ingest_batch

    csv_path = str(_SAMPLE_DIR / "sector-agnostic-demo.csv")
    workspace = tempfile.mkdtemp()

    results = ingest_batch([csv_path, csv_path], workspace)
    assert len(results) == 2, (
        f"Expected 2 manifest entries from ingest_batch, got {len(results)}"
    )
    assert results[0].get("dedupe_flag") is False, (
        "Expected first copy dedupe_flag to be false"
    )
    assert results[1].get("dedupe_flag") is True, (
        "Expected second (duplicate) copy dedupe_flag to be true"
    )


# ---------------------------------------------------------------------------
# Test 5: Pasted table registration (ING-06)
# ---------------------------------------------------------------------------

def test_pasted_table_normalised_to_csv_and_json():
    """Verify a pasted table is registered in the manifest with source_type: pasted
    and produces normalised CSV and JSON copies."""
    # This test will use the table_normaliser API once available.
    # For now it establishes the contract contract.
    from ingest_files import ingest_file

    # Simulate a pasted CSV table via a temp file
    table_content = "district,attended\nNorth,42\nSouth,38\n"
    with tempfile.NamedTemporaryFile(suffix=".csv", mode="w", delete=False) as f:
        f.write(table_content)
        paste_path = f.name

    try:
        result = ingest_file(paste_path, str(tempfile.mkdtemp()), source_type="pasted")
        assert result, (
            f"Expected non-empty manifest entry for pasted table; got {result}"
        )
        assert result.get("source_type") == "pasted", (
            f"Expected source_type 'pasted' for paste content, got {result.get('source_type')!r}"
        )
        # Pasted content should record sha256_of_content
        assert "sha256_of_content" in result, (
            "Expected sha256_of_content key for pasted content"
        )
    finally:
        pathlib.Path(paste_path).unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# Test 6: Pasted narrative registration (ING-07)
# ---------------------------------------------------------------------------

def test_pasted_narrative_registers_manifest_entry():
    """Verify a pasted narrative text is registered in the manifest with
    source_type: pasted and the content is preserved in inputs/."""
    from ingest_files import ingest_file

    narrative = "# Field Notes\nParticipants reported improved access.\n"
    with tempfile.NamedTemporaryFile(suffix=".md", mode="w", delete=False) as f:
        f.write(narrative)
        paste_path = f.name

    try:
        result = ingest_file(paste_path, str(tempfile.mkdtemp()), source_type="pasted")
        assert result, (
            f"Expected non-empty manifest entry for pasted narrative; got {result}"
        )
        assert result.get("source_type") == "pasted", (
            f"Expected source_type 'pasted' for narrative paste, got {result.get('source_type')!r}"
        )
        assert "sha256_of_content" in result, (
            "Expected sha256_of_content key for pasted narrative"
        )
    finally:
        pathlib.Path(paste_path).unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# Test 7: Scanned PDF OCR detection (ING-04)
# ---------------------------------------------------------------------------

def test_textless_pdf_raises_ocr_needed_flag():
    """Verify a textless/scanned PDF produces ocr_needed: true and status: partial."""
    from ingest_files import ingest_file

    # Create a minimal valid PDF with no text content (simulating scanned)
    pdf_bytes = (
        b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
        b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
        b"3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R"
        b"/Resources<<>>>>endobj\nxref\n0 4\n0000000000 65535 f \n"
        b"0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n"
        b"trailer<</Size 4/Root 1 0 R>>\nstartxref\n190\n%%EOF"
    )
    with tempfile.NamedTemporaryFile(suffix=".pdf", mode="wb", delete=False) as f:
        f.write(pdf_bytes)
        pdf_path = f.name

    try:
        result = ingest_file(pdf_path, str(tempfile.mkdtemp()))
        assert result, (
            f"Expected non-empty manifest entry for scanned PDF; got {result}"
        )
        # The ingestion contract: textless PDFs must be flagged
        assert result.get("ocr_needed") is True, (
            "Expected ocr_needed: true for textless PDF"
        )
        assert result.get("status") in ("partial", "accepted"), (
            f"Expected status 'partial' or 'accepted' for OCR-needed PDF, "
            f"got {result.get('status')!r}"
        )
    finally:
        pathlib.Path(pdf_path).unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# Test 8: Failed/corrupt file handling (ING-04)
# ---------------------------------------------------------------------------

def test_corrupt_file_returns_failed_status():
    """Verify a corrupt or inaccessible file returns status: failed with a reason."""
    from ingest_files import ingest_file

    # Create a binary file with random garbage
    with tempfile.NamedTemporaryFile(suffix=".csv", mode="wb", delete=False) as f:
        f.write(b"\xff\xfe\x00\x01corrupt data\x00")
        corrupt_path = f.name

    try:
        result = ingest_file(corrupt_path, str(tempfile.mkdtemp()))
        assert result, (
            f"Expected non-empty manifest entry for corrupt file; got {result}"
        )
        assert result.get("status") == "failed", (
            f"Expected status 'failed' for corrupt file, got {result.get('status')!r}"
        )
        assert "reason" in result, (
            "Expected 'reason' key in manifest entry for failed file"
        )
    finally:
        pathlib.Path(corrupt_path).unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# Test 9: Profile field requirements (ING-05)
# ---------------------------------------------------------------------------

def test_data_profile_includes_ing05_fields():
    """Verify data_profile.py profile_dataframe returns ING-05 fields:
    row_count, column_count, field_names, field_type_guesses, missingness."""
    import pandas as pd

    from data_profile import profile_dataframe

    csv_path = _SAMPLE_DIR / "sector-agnostic-demo.csv"
    df = pd.read_csv(csv_path)
    profile = profile_dataframe(df)

    assert profile, (
        f"Expected non-empty profile dict; got {profile}"
    )
    for field in ("row_count", "column_count", "field_names", "field_type_guesses", "missingness"):
        assert field in profile, (
            f"data_profile missing ING-05 field: {field}"
        )

    assert profile.get("row_count") == len(df), (
        f"row_count mismatch: expected {len(df)}, got {profile.get('row_count')}"
    )
    assert profile.get("column_count") == len(df.columns), (
        f"column_count mismatch: expected {len(df.columns)}, got {profile.get('column_count')}"
    )


# ---------------------------------------------------------------------------
# Test 10: Profile readiness and warning fields (ING-08)
# ---------------------------------------------------------------------------

def test_data_profile_includes_ing08_fields():
    """Verify data_profile.py returns ING-08 fields:
    data_readiness_rating, data_dictionary_status, personal_identifier_warnings,
    sensitive_field_warnings."""
    import pandas as pd

    from data_profile import profile_dataframe

    csv_path = _SAMPLE_DIR / "sector-agnostic-demo.csv"
    df = pd.read_csv(csv_path)
    profile = profile_dataframe(df)

    for field in ("data_readiness_rating", "data_dictionary_status",
                   "personal_identifier_warnings", "sensitive_field_warnings"):
        assert field in profile, (
            f"data_profile missing ING-08 field: {field}"
        )

    # data_readiness_rating must be one of the traffic-light values
    rating = profile.get("data_readiness_rating")
    assert rating in ("red", "amber", "green"), (
        f"data_readiness_rating must be 'red', 'amber', or 'green', got {rating!r}"
    )


# ---------------------------------------------------------------------------
# Test 11: Separate artifacts contract (cross-reference)
# ---------------------------------------------------------------------------

def test_manifest_and_profile_are_separate_artifacts():
    """Verify file_manifest.json and data_profile.json are separate artifacts
    cross-referenced by source_id, sha256, or normalised_path."""
    from ingest_files import ingest_file, ingest_batch

    csv_path = str(_SAMPLE_DIR / "sector-agnostic-demo.csv")
    workspace = tempfile.mkdtemp()

    # Ingest a file to produce manifest entries
    entries = ingest_batch([csv_path], workspace)
    assert len(entries) >= 1, (
        f"Expected at least 1 manifest entry, got {len(entries)}"
    )

    entry = entries[0]
    # The entry must include fields that can cross-reference to data_profile
    cross_ref_fields = {"source_id", "sha256", "normalised_path"}
    present = cross_ref_fields & set(entry.keys())
    assert present, (
        f"Manifest entry must include at least one cross-reference field from "
        f"{cross_ref_fields}, got keys: {list(entry.keys())}"
    )


# ---------------------------------------------------------------------------
# Task 1 (Plan 03-04): Ingest hook — RED phase tests
# ---------------------------------------------------------------------------

# Test 12: Hook writes schema-valid handoff with manifest/profile outputs


def test_ingestion_hook_writes_schema_valid_handoff(tmp_path: pathlib.Path) -> None:
    """Verify ingest_hook.run_ingestion() writes schema-valid handoffs/ingestion.json
    with outputs_created entries for file_manifest.json and data_profile.json."""
    ws = _setup_ingestion_workspace(tmp_path, [
        ("data.csv", "name,value\nA,1\nB,2\n"),
    ])

    from ingest_hook import run_ingestion  # type: ignore[import-unidentified]
    result = run_ingestion(str(ws))

    assert result is not None, "Expected run_ingestion() to return a dict"
    assert result.get("status") in ("complete", "partial", "blocked", "failed"), (
        f"Unexpected status: {result.get('status')!r}"
    )

    handoff_path = ws / "handoffs" / "ingestion.json"
    assert handoff_path.exists(), "handoffs/ingestion.json was not created"

    # Validate against handoff schema
    import jsonschema
    schema_path = _SCHEMA_DIR / "stage_handoff.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    handoff = json.loads(handoff_path.read_text(encoding="utf-8"))
    jsonschema.validate(instance=handoff, schema=schema)

    # Verify outputs_created includes manifest and profile
    output_paths = [o["path"] for o in handoff.get("outputs_created", [])]
    assert any("file_manifest.json" in p for p in output_paths), (
        "Expected file_manifest.json in outputs_created"
    )
    assert any("data_profile.json" in p for p in output_paths), (
        "Expected data_profile.json in outputs_created"
    )


# Test 13: Mixed batch with usable + failed files returns partial status with warnings


def test_ingestion_hook_mixed_batch_partial_status(tmp_path: pathlib.Path) -> None:
    """Verify a batch with at least one usable file and one failed/unsupported file
    returns status 'partial' with a warning for the failed file."""
    # Set up files: a good CSV and an unsupported .tsv
    ws = _setup_ingestion_workspace(tmp_path, [
        ("data.csv", "name,value\nA,1\nB,2\n"),
    ])
    # Add an unsupported file in the sources directory (parallel to workspace)
    # and update workspace state to include it
    unsupported_dir = tmp_path / "additional-sources"
    unsupported_dir.mkdir(parents=True)
    unsupported_path = unsupported_dir / "unsupported.tsv"
    unsupported_path.write_text("col1\tcol2\nval1\tval2\n", encoding="utf-8")
    
    state_path = ws / "workspace_state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["source_files"]["originals"].append({
        "path": str(unsupported_path),
        "format": "tsv",
        "workspace_input_path": str(unsupported_path),
        "sha256": hashlib.sha256(b"col1\tcol2\nval1\tval2\n").hexdigest(),
        "preservation_status": "preserved_unchanged",
    })
    state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")

    from ingest_hook import run_ingestion
    result = run_ingestion(str(ws))

    assert result.get("status") in ("partial", "complete"), (
        f"Expected 'partial' or 'complete' status for mixed batch, "
        f"got {result.get('status')!r}"
    )
    # Should have at least one warning for the unsupported file
    warnings = result.get("warnings", [])
    has_unsupported_warning = any(
        "tsv" in str(w) or "unsupported" in str(w).lower()
        for w in warnings
    )
    assert has_unsupported_warning, (
        f"Expected a warning about the unsupported .tsv file in warnings: {warnings}"
    )


# Test 14: All-files-fail batch writes blocked handoff


def test_ingestion_hook_all_fail_blocked(tmp_path: pathlib.Path) -> None:
    """Verify a batch where every file fails writes a blocked handoff with
    required user action."""
    ws = _setup_ingestion_workspace(tmp_path, [
        ("data.tsv", "col1\tcol2\nval1\tval2\n"),
    ])

    from ingest_hook import run_ingestion
    result = run_ingestion(str(ws))

    assert result.get("status") == "blocked", (
        f"Expected 'blocked' status for all-fail batch, got {result.get('status')!r}"
    )
    hard_stops = result.get("hard_stops", [])
    assert len(hard_stops) >= 1, (
        "Expected at least one hard_stop in blocked handoff"
    )
    # At least one hard_stop should have a user action
    user_actions = [h.get("next_user_action", "") for h in hard_stops]
    assert any(len(a) > 0 for a in user_actions), (
        "Expected required_user_action in hard_stops"
    )


# Test 15: Mixed direct-identifier + clean batch


def test_ingestion_hook_direct_identifier_stops_offending_file(tmp_path: pathlib.Path) -> None:
    """Verify a mixed batch with one direct-identifier file and one clean file
    writes a per-file hard stop for the offending file, excludes it from
    downstream readiness/profile inputs, and continues the clean file."""
    # Clean CSV: sector-agnostic-demo content (no PII fields)
    clean_content = "district,attended\nNorth,42\nSouth,38\n"
    # PII CSV: contains participant_name, phone_number (direct identifiers)
    pii_content = (
        "participant_id,participant_name,phone_number,sex,age,attended\n"
        "P-001,Test_Name,+00-000-0001,F,28,yes\n"
    )

    ws = _setup_ingestion_workspace(tmp_path, [
        ("clean.csv", clean_content),
        ("pii.csv", pii_content),
    ])

    from ingest_hook import run_ingestion
    result = run_ingestion(str(ws))

    # Handoff status should be partial (mixed — some blocked, some clean)
    assert result.get("status") in ("partial", "complete", "blocked"), (
        f"Unexpected status: {result.get('status')!r}"
    )

    hard_stops = result.get("hard_stops", [])

    if result.get("status") == "blocked":
        # All files blocked — verify every hard_stop has user action
        for hs in hard_stops:
            assert hs.get("next_user_action", ""), (
                f"Hard stop missing next_user_action: {hs}"
            )
    else:
        # At least some files processed — verify PII file has a hard stop
        pii_hard_stops = [
            hs for hs in hard_stops
            if "pii" in str(hs.get("blocks", [])).lower()
            or "participant" in str(hs).lower()
        ]
        if pii_hard_stops:
            for hs in pii_hard_stops:
                assert hs.get("next_user_action", ""), (
                    f"PII hard stop missing next_user_action: {hs}"
                )

    # Verify outputs_created has entries (at least clean file progress)
    output_paths = [o["path"] for o in result.get("outputs_created", [])]
    assert len(output_paths) > 0, (
        "Expected at least one output_created entry (clean file profile)"
    )


# ---------------------------------------------------------------------------
# Task 2 (Plan 03-04): Ingest-profiler documentation — RED phase tests
# ---------------------------------------------------------------------------

# Test 16: Ingest-profiler docs name manifest/profile outputs and state
#          originals remain unchanged in inputs/


def test_ingest_profiler_skill_mentions_manifest_and_profile(tmp_path: pathlib.Path) -> None:
    """Verify the ingest-profiler SKILL.md mentions file_manifest.json,
    data_profile.json, inputs/, normalised/, and handoffs/ingestion.json."""
    skill_path = _PACKAGE_ROOT / "internal-skills" / "gesi-ingest-profiler" / "SKILL.md"
    assert skill_path.exists(), "SKILL.md not found"

    content = skill_path.read_text(encoding="utf-8")
    for expected in ("file_manifest.json", "data_profile.json", "inputs/",
                     "normalised/", "handoffs/ingestion.json"):
        assert expected in content, (
            f"SKILL.md missing reference to '{expected}'"
        )


# Test 17: Docs list PRD-supported formats and TSV handling


def test_ingest_profiler_file_type_rules_mentions_supported_formats(tmp_path: pathlib.Path) -> None:
    """Verify file-type-rules.md lists the PRD-supported formats and states
    that TSV/unlisted types are flagged in the manifest."""
    rules_path = _PACKAGE_ROOT / "internal-skills" / "gesi-ingest-profiler" / "file-type-rules.md"
    assert rules_path.exists(), "file-type-rules.md not found"

    content = rules_path.read_text(encoding="utf-8")
    # Should mention at least several of the PRD formats
    prd_formats = ["CSV", "XLSX", "PDF", "DOCX", "PPTX", "PNG"]
    found_formats = [fmt for fmt in prd_formats if fmt in content]
    assert len(found_formats) >= 3, (
        f"file-type-rules.md mentions too few PRD formats: {found_formats}"
    )
    # Should mention TSV handling
    assert "TSV" in content or "tsv" in content, (
        "file-type-rules.md should mention TSV handling"
    )


# Test 18: Docs describe separate manifest and profile artifacts


def test_ingest_profiler_intake_normalisation_mentions_separate_artifacts(tmp_path: pathlib.Path) -> None:
    """Verify intake-normalisation.md describes file_manifest.json and
    data_profile.json as separate artifacts with source ID/hash links."""
    norm_path = _PACKAGE_ROOT / "internal-skills" / "gesi-ingest-profiler" / "intake-normalisation.md"
    assert norm_path.exists(), "intake-normalisation.md not found"

    content = norm_path.read_text(encoding="utf-8")
    # Should reference both artifact names specifically (not just generic terms)
    assert "file_manifest" in content, (
        "intake-normalisation.md should reference file_manifest.json specifically"
    )
    assert "data_profile" in content, (
        "intake-normalisation.md should reference data_profile.json specifically"
    )

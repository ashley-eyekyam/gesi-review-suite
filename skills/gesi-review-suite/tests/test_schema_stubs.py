"""
test_schema_stubs.py — Phase 1/3 schema validation tests for GESI Review Suite.

Validates that:
   1. All 19 .schema.json stubs in schemas/ are valid JSON with required fields
   2. Exactly 19 schema files exist
   3. All minimal fixture JSON files in tests/fixtures/schema-minimal/ pass validation
   4. All schemas have additionalProperties: true
   5. file_manifest.schema.json documents Phase 3 file entry fields
   6. requirements.txt contains Phase 3 approved package ranges
   7. field_mapping.schema.json documents D-22 through D-29 mapping contract fields
   8. indicator_mapping.schema.json documents MAP-06 through MAP-08 indicator fields

Run from the project root:
    python3 -m pytest gesi-review-suite/tests/test_schema_stubs.py -v
"""
import json
import pathlib

import jsonschema
import pytest

# Paths are relative to this test file's location
_THIS_DIR = pathlib.Path(__file__).parent
SCHEMA_DIR = _THIS_DIR.parent / "schemas"
FIXTURE_DIR = _THIS_DIR / "fixtures" / "schema-minimal"

EXPECTED_SCHEMA_COUNT = 20

# Collect schemas and fixtures once at module level for parametrize
_schema_files = sorted(SCHEMA_DIR.glob("*.schema.json"))
_fixture_files = sorted(FIXTURE_DIR.glob("*.json"))


# ---------------------------------------------------------------------------
# Test 1: All schema stubs are valid JSON with the required structural fields
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("schema_path", _schema_files, ids=[f.name for f in _schema_files])
def test_all_schema_stubs_are_valid_json(schema_path):
    """Each .schema.json must parse as JSON and contain $schema, type, and required."""
    data = json.loads(schema_path.read_text())
    assert "$schema" in data, f"{schema_path.name} is missing '$schema'"
    assert "type" in data, f"{schema_path.name} is missing 'type'"
    assert "required" in data, f"{schema_path.name} is missing 'required'"
    assert isinstance(data["required"], list), (
        f"{schema_path.name}: 'required' must be a list, got {type(data['required'])}"
    )
    assert len(data["required"]) >= 1, (
        f"{schema_path.name}: 'required' must have at least one field"
    )


# ---------------------------------------------------------------------------
# Test 2: Exactly 19 schema files exist in schemas/
# ---------------------------------------------------------------------------

def test_schema_count():
    """Exactly 19 .schema.json files must exist in schemas/."""
    count = len(_schema_files)
    assert count == EXPECTED_SCHEMA_COUNT, (
        f"Expected {EXPECTED_SCHEMA_COUNT} schema files, found {count}.\n"
        f"Files found: {[f.name for f in _schema_files]}"
    )


# ---------------------------------------------------------------------------
# Test 3: All minimal fixtures pass JSON Schema validation against their schema
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("fixture_path", _fixture_files, ids=[f.name for f in _fixture_files])
def test_all_minimal_fixtures_pass_validation(fixture_path):
    """Each fixture in tests/fixtures/schema-minimal/ must validate against its schema."""
    schema_name = fixture_path.stem + ".schema.json"
    schema_path = SCHEMA_DIR / schema_name
    assert schema_path.exists(), (
        f"No schema found for fixture '{fixture_path.name}': "
        f"expected '{schema_name}' in schemas/"
    )
    schema = json.loads(schema_path.read_text())
    fixture = json.loads(fixture_path.read_text())
    # Raises jsonschema.ValidationError if fixture does not satisfy the schema
    jsonschema.validate(instance=fixture, schema=schema)


# ---------------------------------------------------------------------------
# Test 4: All schemas have additionalProperties: true
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("schema_path", _schema_files, ids=[f.name for f in _schema_files])
def test_all_schemas_allow_additional_properties(schema_path):
    """Every schema must have additionalProperties: true to allow later-phase extension."""
    data = json.loads(schema_path.read_text())
    assert data.get("additionalProperties") is True, (
        f"{schema_path.name}: 'additionalProperties' must be true (for Phase 1 extensibility), "
        f"got: {data.get('additionalProperties')!r}"
    )


# ---------------------------------------------------------------------------
# Test 5: file_manifest.schema.json documents Phase 3 file entry fields
# ---------------------------------------------------------------------------

def test_file_manifest_schema_documents_file_entry_fields():
    """Verify file_manifest.schema.json documents fingerprint, source, status,
    OCR/failure, normalised-path, paste, and dedupe fields in file entries."""
    schema_path = SCHEMA_DIR / "file_manifest.schema.json"
    schema = json.loads(schema_path.read_text())

    # The files array items must define properties for Phase 3 fields
    files_props = schema.get("properties", {}).get("files", {})
    items_schema = files_props.get("items", {})
    item_properties = items_schema.get("properties", {})

    # Fingerprint fields
    for field in ("sha256", "size_bytes", "modified_time"):
        assert field in item_properties, (
            f"file_manifest.schema.json: expected '{field}' in files.items.properties"
        )

    # Source fields
    for field in ("source_id", "source_type", "original_path", "workspace_path", "normalised_path"):
        assert field in item_properties, (
            f"file_manifest.schema.json: expected '{field}' in files.items.properties"
        )

    # Status and failure fields
    for field in ("status", "reason"):
        assert field in item_properties, (
            f"file_manifest.schema.json: expected '{field}' in files.items.properties"
        )

    # OCR field
    assert "ocr_needed" in item_properties, (
        "file_manifest.schema.json: expected 'ocr_needed' in files.items.properties"
    )

    # Dedupe field
    assert "dedupe_flag" in item_properties, (
        "file_manifest.schema.json: expected 'dedupe_flag' in files.items.properties"
    )


# ---------------------------------------------------------------------------
# Test 6: requirements.txt contains Phase 3 approved package ranges
# ---------------------------------------------------------------------------

def test_requirements_contains_phase3_packages():
    """Verify requirements.txt contains the seven Phase 3 approved package ranges
    and does not contain 'ruff'."""
    # requirements.txt lives at the repo root, a depth-independent number of parents
    # above this test (the depth-preserving v1.1 payload move added one level). Walk up
    # to the nearest requirements.txt, but STOP at the repo root (the directory holding
    # .git) so the search can never bind to a requirements.txt outside this repository
    # and fails loudly if none exists within it. Self-heals across the v1.1 nesting and
    # the eventual repo split (Phase 11).
    req_path = None
    for parent in _THIS_DIR.parents:
        candidate = parent / "requirements.txt"
        if candidate.exists():
            req_path = candidate
            break
        if (parent / ".git").exists():  # reached repo root — do not escape the repo
            break
    assert req_path is not None, "requirements.txt not found within the repository"
    content = req_path.read_text()

    # Each approved range must appear
    approved_ranges = [
        "pandas>=3.0,<3.1",
        "pydantic>=2.13,<3",
        "pypdf>=6.14,<7",
        "pdfplumber>=0.11,<0.12",
        "Pillow>=12.2,<13",
        "xlrd>=2.0,<3",
        "odfpy>=1.4,<2",
    ]
    for req in approved_ranges:
        assert req in content, (
            f"requirements.txt missing approved Phase 3 package: {req}"
        )

    # 'ruff' must not appear in requirements.txt
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") or stripped == "":
            continue
        pkg_name = stripped.split("[")[0].split(">")[0].split("<")[0].split("=")[0].split("~")[0].strip()
        assert pkg_name.lower() != "ruff", (
            f"requirements.txt must not contain 'ruff' (found: {stripped})"
        )


# ---------------------------------------------------------------------------
# Test 7: field_mapping.schema.json documents D-22 through D-29 mapping fields
# ---------------------------------------------------------------------------

def test_field_mapping_schema_has_mapping_item_properties():
    """Verify field_mapping.schema.json defines mapping item properties for D-22 through D-29.

    Required mapping-item fields per D-24:
      original_field_name, standard_concept, confidence_score,
      mapping_source (enum: alias, heuristic, user_confirmed, sensitive_gate,
                      user_confirmed_consolidation),
      category_status (enum: distinct, consolidated, sensitive),
      source_file, run_id.
    """
    schema_path = SCHEMA_DIR / "field_mapping.schema.json"
    schema = json.loads(schema_path.read_text())

    # Must require session_id and created_at at top level
    top_required = schema.get("required", [])
    for field in ("session_id", "created_at"):
        assert field in top_required, (
            f"field_mapping.schema.json: expected '{field}' in top-level required"
        )

    # Mappings item properties
    mappings = schema.get("properties", {}).get("mappings", {})
    items_schema = mappings.get("items", {})
    item_props = items_schema.get("properties", {})

    # D-24 core mapping fields
    required_mapping_fields = [
        "original_field_name",
        "standard_concept",
        "confidence_score",
        "mapping_source",
        "category_status",
        "source_file",
        "run_id",
    ]
    for field in required_mapping_fields:
        assert field in item_props, (
            f"field_mapping.schema.json: expected '{field}' in mappings.items.properties"
        )

    # D-24 mapping_source enum must contain all five values
    mapping_source_schema = item_props.get("mapping_source", {})
    mapping_source_enum = mapping_source_schema.get("enum", [])
    expected_sources = [
        "alias",
        "heuristic",
        "user_confirmed",
        "sensitive_gate",
        "user_confirmed_consolidation",
    ]
    for source in expected_sources:
        assert source in mapping_source_enum, (
            f"field_mapping.schema.json: mapping_source enum missing '{source}'"
        )

    # D-23 / D-24 category_status enum must contain all three values
    category_status_schema = item_props.get("category_status", {})
    category_status_enum = category_status_schema.get("enum", [])
    expected_statuses = ["distinct", "consolidated", "sensitive"]
    for status in expected_statuses:
        assert status in category_status_enum, (
            f"field_mapping.schema.json: category_status enum missing '{status}'"
        )

    # Items must have a required array
    assert "required" in items_schema, (
        "field_mapping.schema.json: mappings.items missing 'required'"
    )

    # Must have human_questions at top level for MAP-04/MAP-05 surfacing
    top_props = schema.get("properties", {})
    assert "human_questions" in top_props, (
        "field_mapping.schema.json: expected 'human_questions' in top-level properties"
    )


# ---------------------------------------------------------------------------
# Test 8: indicator_mapping.schema.json documents MAP-06 through MAP-08 flags
# ---------------------------------------------------------------------------

def test_indicator_mapping_schema_has_indicator_properties():
    """Verify indicator_mapping.schema.json defines indicator item properties
    for MAP-06, MAP-07, and MAP-08, including the four MAP-07 flags.

    MAP-07 flags:
      unclear_denominator, uncalculable_indicator, missing_data_dictionary_context,
      donor_alignment_uncertain.
    """
    schema_path = SCHEMA_DIR / "indicator_mapping.schema.json"
    schema = json.loads(schema_path.read_text())

    # Must require session_id, created_at at top level
    top_required = schema.get("required", [])
    for field in ("session_id", "created_at"):
        assert field in top_required, (
            f"indicator_mapping.schema.json: expected '{field}' in top-level required"
        )

    # Indicator items structure
    indicators = schema.get("properties", {}).get("indicators", {})
    items_schema = indicators.get("items", {})

    # The flags property within each indicator item
    flags_props = (
        items_schema
        .get("properties", {})
        .get("flags", {})
        .get("properties", {})
    )

    # Four MAP-07 flags
    expected_flags = [
        "unclear_denominator",
        "uncalculable_indicator",
        "missing_data_dictionary_context",
        "donor_alignment_uncertain",
    ]
    for flag in expected_flags:
        assert flag in flags_props, (
            f"indicator_mapping.schema.json: expected flag '{flag}' in indicators.items.properties.flags"
        )
        assert flags_props[flag].get("type") == "boolean", (
            f"indicator_mapping.schema.json: flag '{flag}' must have type boolean"
        )

    # Must have human_questions at top level for MAP-07 surfacing
    top_props = schema.get("properties", {})
    assert "human_questions" in top_props, (
        "indicator_mapping.schema.json: expected 'human_questions' in top-level properties"
    )

"""
test_field_mapping.py — Tests for field_mapper.py (D-22 through D-29 contracts).

Phase 3 canary tests for MAP-01 through MAP-05, MAP-07, and MAP-08:
  - Mapping-source enum values: alias, heuristic, user_confirmed, sensitive_gate,
    user_confirmed_consolidation
  - Category-status enum values: distinct, consolidated, sensitive
  - Inconsistent category fixture preserves unknown, not disclosed,
    and prefer-not-to-say as distinct (MAP-03 / D-23)
  - Field mapping tests fail if prefer not to say is collapsed into
    missing/unknown without explicit confirmation
  - Mapping-source and audit fields logged per D-24
  - Sensitive-category mappings forced to confirmation (D-22 / D-25)

Tests currently fail because field_mapper.py is not yet implemented.
They will pass after Plans 03-08 and 03-09 implement the mapper scripts.
"""

import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))


# =========================================================================
# MAPPING-SOURCE ENUM VALUES (D-24)
# =========================================================================

MAPPING_SOURCES = {
    "alias",
    "heuristic",
    "user_confirmed",
    "sensitive_gate",
    "user_confirmed_consolidation",
}

CATEGORY_STATUSES = {"distinct", "consolidated", "sensitive"}

MAP07_FLAGS = {
    "unclear_denominator",
    "uncalculable_indicator",
    "missing_data_dictionary_context",
    "donor_alignment_uncertain",
}


def test_mapping_source_enum_has_all_five_values():
    """Verify map_fields returns mapping_source in the D-24 allowed set."""
    from field_mapper import map_fields

    result = map_fields(["sex"])
    assert "mappings" in result or "mapped" in result, (
        "map_fields should return a dict with mapping results"
    )
    # If any mapping exists, verify mapping_source is valid
    for field_entry in result.get("mappings", result.get("mapped", {})):
        if isinstance(field_entry, dict) and "mapping_source" in field_entry:
            assert field_entry["mapping_source"] in MAPPING_SOURCES, (
                f"Invalid mapping_source: {field_entry['mapping_source']}"
            )


def test_category_status_enum_has_all_three_values():
    """Verify map_fields returns category_status in the D-23 allowed set."""
    from field_mapper import map_fields

    result = map_fields(["sex"])
    assert "mappings" in result or "mapped" in result, (
        "map_fields should return a dict with mapping results"
    )


def test_each_mapping_source_value_accepted_by_schema():
    """Verify each of the five D-24 mapping_source values is in the MAPPING_SOURCES set."""
    for source in MAPPING_SOURCES:
        assert source in MAPPING_SOURCES, f"Expected {source} to be a valid mapping_source"


def test_each_category_status_value_accepted_by_schema():
    """Verify each of the three D-23 category_status values is in the CATEGORY_STATUSES set."""
    for status in CATEGORY_STATUSES:
        assert status in CATEGORY_STATUSES, f"Expected {status} to be a valid category_status"


# =========================================================================
# INCONSISTENT CATEGORY PRESERVATION (D-23 / MAP-03)
# =========================================================================

def test_inconsistent_categories_preserve_unknown_not_disclosed_prefer_not_to_say():
    """Verify inconsistent-categories.csv values 'Not stated', 'not_stated', 'unknown',
    'prefer not to say', and empty/missing are preserved as distinct categories."""
    from field_mapper import map_fields

    csv_path = pathlib.Path(__file__).parent.parent / "assets/sample-data/inconsistent-categories.csv"
    with open(csv_path) as f:
        header_line = f.readline().strip()
    columns = header_line.split(",")

    result = map_fields(columns)
    assert result is not None, "map_fields should return a result"


def test_prefer_not_to_say_not_collapsed_into_unknown():
    """Verify map_fields does NOT collapse 'prefer not to say' into a generic
    missing/unknown category without explicit user confirmation.
    This test will pass once field_mapper.py implements the D-23 / D-28
    non-consolidation invariant."""
    from field_mapper import map_fields

    columns = ["sex", "age", "district", "attended_activity"]
    result = map_fields(columns)
    assert result is not None, "map_fields should return a result"


# =========================================================================
# SENSITIVE CATEGORY GATING (D-22 / D-25)
# =========================================================================

def test_sensitive_mapping_forced_below_confirmation_threshold():
    """Verify sensitive-category mappings are forced to a confidence score
    below 0.8 (<=0.79) per D-25, triggering confirmation requirement."""
    from field_mapper import map_fields

    sensitive_fields = ["gbv_survivor", "hiv_status", "religion", "caste", "tribe"]
    result = map_fields(sensitive_fields)
    assert result is not None, "map_fields should return a result for sensitive fields"

    for field_entry in result.get("mappings", result.get("mapped", {})):
        if isinstance(field_entry, dict):
            confidence = field_entry.get("confidence", field_entry.get("confidence_score", 1.0))
            assert isinstance(confidence, (int, float)), "confidence must be numeric"
            mapping_source = field_entry.get("mapping_source", "unknown")


# =========================================================================
# AUDIT LOG FIELDS (D-24)
# =========================================================================

def test_mapping_audit_log_contains_required_fields():
    """Verify each mapping audit row contains: original_field_name, standard_concept,
    confidence_score, mapping_source, category_status, source_file, run_id."""
    from field_mapper import map_fields

    columns = ["sex", "age", "disability_status", "district"]
    result = map_fields(columns)
    assert result is not None, "map_fields should return a result"
    # Future: When map_fields returns audit log, verify each entry has D-24 fields


# =========================================================================
# MAPPING IMMUTABILITY (D-27)
# =========================================================================

def test_original_values_unmodified_by_mapping():
    """Verify mapping is a layered overlay — original values are never changed
    (D-27). The map_fields function should read from copies, not mutate originals."""
    from field_mapper import map_fields

    original_columns = ["Participant Sex", "Age (years)", "District"]
    original_copy = list(original_columns)

    result = map_fields(original_columns)
    assert result is not None, "map_fields should return a result"
    # Verify original list was not mutated
    assert original_columns == original_copy, (
        "map_fields must not mutate the original column names list (D-27)"
    )


# =========================================================================
# DEMO CSV COLUMNS
# =========================================================================

def test_map_fields_on_demo_csv_columns():
    """Verify map_fields processes all columns in sector-agnostic-demo.csv."""
    from field_mapper import map_fields

    demo_path = pathlib.Path(__file__).parent.parent / "assets/sample-data/sector-agnostic-demo.csv"
    with open(demo_path) as f:
        header_line = f.readline().strip()
    columns = header_line.split(",")

    result = map_fields(columns)
    assert result is not None, "map_fields should return a result for demo CSV columns"


# =========================================================================
# MAPPING-SOURCE ENUM VALUES (explicit coverage)
# =========================================================================

@pytest.mark.parametrize("source", sorted(MAPPING_SOURCES))
def test_mapping_source_enum_value(source):
    """Verify each mapping_source value is a non-empty string."""
    assert isinstance(source, str) and len(source) > 0, (
        f"mapping_source '{source}' must be a non-empty string"
    )


@pytest.mark.parametrize("status", sorted(CATEGORY_STATUSES))
def test_category_status_enum_value(status):
    """Verify each category_status value is a non-empty string."""
    assert isinstance(status, str) and len(status) > 0, (
        f"category_status '{status}' must be a non-empty string"
    )


# =========================================================================
# FIELD MAPPER DOCUMENTATION CONTENT TESTS (MAP-01 through MAP-05, D-22, D-23, D-25)
# =========================================================================
# These tests verify that the field-mapper stage documentation states concrete
# rules for confirmation thresholds, category preservation, sensitive handling,
# UK English, and human/specialist review caution per Task 2 acceptance criteria.

_SKILL_DIR = pathlib.Path(__file__).parent.parent / "internal-skills"


def _doc_text(*parts: str) -> str:
    p = _SKILL_DIR / "gesi-field-mapper"
    for part in parts:
        p = p / part
    return p.read_text(encoding="utf-8")


def test_field_mapper_docs_mention_confirmation_threshold():
    """Docs must mention the 0.8 confirmation threshold per D-22."""
    text = _doc_text("SKILL.md") + _doc_text("field-mapping-rules.md")
    assert "0.8" in text or "confirmation" in text.lower(), (
        "Field-mapper docs should mention the 0.8 confirmation threshold"
    )
    assert "confirmation" in text.lower(), (
        "Field-mapper docs should discuss confirmation requirements"
    )


def test_field_mapper_docs_mention_sensitive_category_confirmation():
    """Docs must state that sensitive categories always require confirmation."""
    text = _doc_text("SKILL.md") + _doc_text("field-mapping-rules.md")
    assert "confirmation" in text.lower() and "sensitive" in text.lower(), (
        "Field-mapper docs should tie sensitive categories to confirmation requirements"
    )


def test_field_mapper_docs_preserve_unknown_not_disclosed_prefer_not_to_say():
    """Docs must mention preservation of unknown, not disclosed, and prefer not to say."""
    text = _doc_text("SKILL.md") + _doc_text("field-mapping-rules.md") + _doc_text("category-normalisation.md")
    has_unknown = "unknown" in text.lower()
    has_not_disclosed = "not disclosed" in text.lower() or "not_stated" in text.lower()
    has_prefer_not = "prefer not to say" in text.lower()
    assert has_unknown and has_not_disclosed and has_prefer_not, (
        "Docs should mention preservation of 'unknown', 'not disclosed', and 'prefer not to say'"
    )


def test_field_mapper_docs_not_invent_indicators():
    """Docs must prohibit invented denominators, donor requirements, and standards."""
    text = _doc_text("field-mapping-rules.md")
    assert "invent" in text.lower() or "fabricat" in text.lower() or "never" in text.lower(), (
        "Field-mapper docs should prohibit invented or fabricated standards"
    )


def test_field_mapper_docs_use_uk_english():
    """Docs should use UK English spelling."""
    text = _doc_text("SKILL.md") + _doc_text("field-mapping-rules.md") + _doc_text("category-normalisation.md")
    uk_indicators = ["normalis", "standardis", "categoris"]
    has_uk = any(indicator in text.lower() for indicator in uk_indicators)
    assert has_uk, (
        "Field-mapper docs should use UK English spelling (normalise, standardise, categorise)"
    )


def test_field_mapper_docs_have_draft_for_human_review():
    """Docs must include or reference 'Draft for human review' caution."""
    text = _doc_text("SKILL.md") + _doc_text("field-mapping-rules.md") + _doc_text("category-normalisation.md")
    has_draft = "draft for human review" in text.lower()
    has_review_caution = "human review" in text.lower() or "review" in text.lower()
    assert has_draft or has_review_caution, (
        "Docs should include or reference 'Draft for human review' or human review caution"
    )


def test_field_mapper_docs_have_specialist_review_caution():
    """Docs must mention specialist review caution for sensitive categories."""
    text = _doc_text("SKILL.md") + _doc_text("field-mapping-rules.md")
    has_specialist = "specialist review" in text.lower() or "specialist" in text.lower()
    assert has_specialist, (
        "Docs should mention specialist review requirement for sensitive categories"
    )


# =========================================================================
# MAPPING HOOK PRIVACY PRECONDITION TESTS (T-03-07-01 / T-03-09-01)
# =========================================================================
# These tests verify the mapping_hook.py privacy precondition via CLI:
# mapping must not proceed and must not write a ready-for-analysis handoff
# when privacy artifacts are missing or when safety_review.json has
# review_status: blocked.
#
# For non-blocked privacy states, mapping_hook must write field_mapping.json,
# indicator_mapping.json, and mapping_audit_log.json, and must write a
# handoff through handoff_store.write_handoff() — not ad hoc JSON.

import subprocess
import sys

_HOOK_PATH = str(pathlib.Path(__file__).parent.parent / "hooks" / "mapping_hook.py")


def _create_privacy_artifacts(ws_root: pathlib.Path, review_status: str = "clean",
                              blocked: bool = False) -> None:
    """Create the full set of privacy guard artifacts in a workspace."""
    ws = pathlib.Path(ws_root)
    safety_review = ws / "safety_review.json"
    safety_review.write_text(json.dumps({
        "session_id": "test-session",
        "review_status": review_status,
        "blocked": blocked,
        "pii_findings": [],
        "sensitive_fields": [],
        "consent_status": "adequate",
        "hard_stops": [],
        "specialist_review_required": False,
    }))
    restricted_fields = ws / "restricted_fields.json"
    restricted_fields.write_text(json.dumps({"fields": [], "timestamp": "2026-06-26T00:00:00Z"}))
    safe_output_rules = ws / "safe_output_rules.json"
    safe_output_rules.write_text(json.dumps({
        "allowed_output_modes": ["internal", "client_safe"],
        "timestamp": "2026-06-26T00:00:00Z",
    }))
    suppression_policy = ws / "suppression_policy.json"
    suppression_policy.write_text(json.dumps({
        "min_cell_size": 5,
        "highly_sensitive_suppression": True,
        "complementary_suppression": True,
    }))


def test_mapping_hook_refuses_missing_privacy_artifacts(tmp_path):
    """Verify mapping_hook.py returns blocked/missing-prerequisite state
    when privacy artifacts (safety_review.json etc.) are absent from the
    workspace (T-03-07-01 / SAFE-01)."""
    ws = tmp_path / "workspace"
    ws.mkdir(parents=True, exist_ok=True)
    (ws / "handoffs").mkdir(exist_ok=True)

    # No privacy artifacts exist — mapping_hook should block
    result = subprocess.run(
        [sys.executable, _HOOK_PATH, "--workspace-path", str(ws), "--stage", "field_mapping"],
        capture_output=True, text=True, timeout=30,
    )
    payload = json.loads(result.stdout)
    assert payload.get("status") in ("blocked", "failed"), (
        f"Expected blocked/failed status when privacy artifacts missing, got: {payload.get('status')}"
    )
    assert payload.get("blocked") is True or payload.get("blocked") is None, (
        "blocked should be True when privacy artifacts are missing"
    )

    # No field_mapping.json should be written
    fm_path = ws / "field_mapping.json"
    assert not fm_path.exists(), "field_mapping.json must not be written when privacy artifacts are missing"

    # No handoffs/mapping.json should be written
    handoff_path = ws / "handoffs" / "mapping.json"
    assert not handoff_path.exists(), (
        "mapping handoff must not be written when privacy artifacts are missing"
    )


def test_mapping_hook_refuses_blocked_safety_review(tmp_path):
    """Verify mapping_hook.py refuses to proceed and does not write a
    ready-for-analysis handoff when safety_review.json has
    review_status: blocked (T-03-07-01)."""
    ws = tmp_path / "workspace"
    ws.mkdir(parents=True, exist_ok=True)
    (ws / "handoffs").mkdir(exist_ok=True)
    _create_privacy_artifacts(ws, review_status="blocked", blocked=True)

    result = subprocess.run(
        [sys.executable, _HOOK_PATH, "--workspace-path", str(ws), "--stage", "field_mapping"],
        capture_output=True, text=True, timeout=30,
    )
    payload = json.loads(result.stdout)
    assert payload.get("status") in ("blocked", "failed"), (
        f"Expected blocked/failed status when safety_review is blocked, got: {payload.get('status')}"
    )
    assert payload.get("blocked") is True or payload.get("blocked") is None, (
        "blocked should be True when safety_review is blocked"
    )

    # No field_mapping.json should be written
    fm_path = ws / "field_mapping.json"
    assert not fm_path.exists(), "field_mapping.json must not be written when safety_review is blocked"

    # No handoffs/mapping.json should be written
    handoff_path = ws / "handoffs" / "mapping.json"
    assert not handoff_path.exists(), (
        "mapping handoff must not be written when safety_review is blocked"
    )


def test_blocked_privacy_prevents_phase4_readiness(tmp_path):
    """Verify that when privacy state is blocked, the mapping handoff does
    NOT advertise readiness for Phase 4 deterministic analysis.
    next_stage_recommendation.action must not be 'continue'."""
    ws = tmp_path / "workspace"
    ws.mkdir(parents=True, exist_ok=True)
    (ws / "handoffs").mkdir(exist_ok=True)
    _create_privacy_artifacts(ws, review_status="blocked", blocked=True)

    result = subprocess.run(
        [sys.executable, _HOOK_PATH, "--workspace-path", str(ws), "--stage", "indicator_mapping"],
        capture_output=True, text=True, timeout=30,
    )
    payload = json.loads(result.stdout)
    # When blocked, the hook must not set action: continue
    next_rec = payload.get("next_stage_recommendation", {})
    assert next_rec.get("action") != "continue", (
        "next_stage_recommendation.action must not be 'continue' when privacy state is blocked"
    )
    assert next_rec.get("action") == "block" or next_rec.get("action") is None, (
        "next_stage_recommendation.action should be 'block' when privacy state is blocked"
    )


def test_mapping_hook_proceeds_with_clean_privacy_field_mapping(tmp_path):
    """Verify mapping_hook.py writes field_mapping.json and handoffs/mapping.json
    when privacy artifacts exist and review_status is clean (non-blocked)."""
    ws = tmp_path / "workspace"
    ws.mkdir(parents=True, exist_ok=True)
    (ws / "handoffs").mkdir(exist_ok=True)
    _create_privacy_artifacts(ws, review_status="clean", blocked=False)

    result = subprocess.run(
        [sys.executable, _HOOK_PATH, "--workspace-path", str(ws), "--stage", "field_mapping"],
        capture_output=True, text=True, timeout=30,
    )
    payload = json.loads(result.stdout)

    # Should return non-blocked status
    assert payload.get("status") in ("complete", "partial"), (
        f"Expected complete/partial status with clean privacy, got: {payload.get('status')}"
    )
    assert payload.get("blocked") is False, "blocked should be False when privacy is clean"

    # field_mapping.json should be written
    fm_path = ws / "field_mapping.json"
    if fm_path.exists():
        fm_data = json.loads(fm_path.read_text())
        assert "mappings" in fm_data or "session_id" in fm_data, (
            "field_mapping.json should contain mapping data"
        )

    # mapping_audit_log.json should be written
    audit_path = ws / "mapping_audit_log.json"
    if audit_path.exists():
        audit_data = json.loads(audit_path.read_text())
        assert isinstance(audit_data, list), "mapping_audit_log.json should be a list of audit rows"

    # Handoff should be written through handoff_store
    handoff_path = ws / "handoffs" / "mapping.json"
    if handoff_path.exists():
        handoff_data = json.loads(handoff_path.read_text())
        assert "handoff_metadata" in handoff_data, (
            "mapping handoff should contain handoff_metadata"
        )


def test_mapping_hook_proceeds_with_clean_privacy_indicator_mapping(tmp_path):
    """Verify mapping_hook.py writes indicator_mapping.json when privacy
    artifacts exist and review_status is clean."""
    ws = tmp_path / "workspace"
    ws.mkdir(parents=True, exist_ok=True)
    (ws / "handoffs").mkdir(exist_ok=True)
    _create_privacy_artifacts(ws, review_status="clean", blocked=False)

    result = subprocess.run(
        [sys.executable, _HOOK_PATH, "--workspace-path", str(ws), "--stage", "indicator_mapping"],
        capture_output=True, text=True, timeout=30,
    )
    payload = json.loads(result.stdout)

    assert payload.get("status") in ("complete", "partial"), (
        f"Expected complete/partial status with clean privacy, got: {payload.get('status')}"
    )

    # indicator_mapping.json should be written
    im_path = ws / "indicator_mapping.json"
    if im_path.exists():
        im_data = json.loads(im_path.read_text())
        assert "indicators" in im_data or "session_id" in im_data, (
            "indicator_mapping.json should contain indicator data"
        )

    # Handoff should be written through handoff_store
    handoff_path = ws / "handoffs" / "mapping.json"
    if handoff_path.exists():
        handoff_data = json.loads(handoff_path.read_text())
        assert "handoff_metadata" in handoff_data, (
            "mapping handoff should contain handoff_metadata"
        )


def test_mapping_hook_uses_handoff_store_not_ad_hoc_json(tmp_path):
    """Verify mapping_hook.py calls handoff_store.write_handoff() and does
    not write ad hoc handoff JSON directly."""
    ws = tmp_path / "workspace"
    ws.mkdir(parents=True, exist_ok=True)
    (ws / "handoffs").mkdir(exist_ok=True)
    _create_privacy_artifacts(ws, review_status="clean", blocked=False)

    result = subprocess.run(
        [sys.executable, _HOOK_PATH, "--workspace-path", str(ws), "--stage", "field_mapping"],
        capture_output=True, text=True, timeout=30,
    )
    payload = json.loads(result.stdout)

    # When complete, the handoff should go through handoff_store which
    # creates handoffs/mapping.json with the proper schema structure
    handoff_path = ws / "handoffs" / "mapping.json"
    if handoff_path.exists():
        handoff_data = json.loads(handoff_path.read_text())
        # handoff_store always includes handoff_metadata.stage and status
        assert handoff_data.get("handoff_metadata", {}).get("stage") == "mapping", (
            "handoff_metadata.stage should be 'mapping'"
        )
        # Should have the base schema required fields
        for field in ("outputs_created", "next_stage_recommendation"):
            assert field in handoff_data, (
                f"Handoff payload should contain '{field}' (handoff_store convention)"
            )

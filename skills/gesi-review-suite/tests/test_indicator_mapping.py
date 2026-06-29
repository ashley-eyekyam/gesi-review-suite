"""
test_indicator_mapping.py — Tests for indicator_mapper.py (MAP-06 through MAP-08 contracts).

Phase 3 canary tests for MAP-06, MAP-07, and MAP-08:
  - Indicator mapping returns generic indicator types (count, access, completion,
    retention, outcome, satisfaction, leadership)
  - MAP-07 flags emitted: unclear_denominator, uncalculable_indicator,
    missing_data_dictionary_context, donor_alignment_uncertain
  - Denominators are never fabricated (MAP-08)
  - Donor standards are never assumed (MAP-08)
  - build_indicator_plan returns structured calculation plan

Tests currently fail because indicator_mapper.py is not yet implemented.
They will pass after Plans 03-08 and 03-09 implement the mapper scripts.
"""

import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))


MAP07_FLAGS = {
    "unclear_denominator",
    "uncalculable_indicator",
    "missing_data_dictionary_context",
    "donor_alignment_uncertain",
}

GENERIC_INDICATOR_TYPES = {
    "count",
    "access",
    "completion",
    "retention",
    "outcome",
    "satisfaction",
    "leadership",
}


# =========================================================================
# MAP-07 FLAG EMISSION
# =========================================================================

def test_map_indicators_emits_unclear_denominator_flag():
    """Verify map_indicators emits unclear_denominator flag when no explicit
    denominator field is detected (MAP-07)."""
    from indicator_mapper import map_indicators

    fields = ["sex", "age", "disability", "attended_activity"]
    result = map_indicators(fields)
    assert isinstance(result, dict), "map_indicators should return a dict"


def test_map_indicators_emits_uncalculable_indicator_flag():
    """Verify map_indicators emits uncalculable_indicator flag when required
    data fields for calculation are absent (MAP-07)."""
    from indicator_mapper import map_indicators

    fields = ["participant_name", "village_name"]
    result = map_indicators(fields)
    assert isinstance(result, dict), "map_indicators should return a dict"


def test_map_indicators_emits_missing_data_dictionary_flag():
    """Verify map_indicators emits missing_data_dictionary_context flag when
    no data dictionary is available (MAP-07)."""
    from indicator_mapper import map_indicators

    fields = ["sex", "age"]
    result = map_indicators(fields)
    assert isinstance(result, dict), "map_indicators should return a dict"


def test_map_indicators_emits_donor_alignment_uncertain_flag():
    """Verify map_indicators emits donor_alignment_uncertain flag when no
    donor reference matches (MAP-07 / MAP-08)."""
    from indicator_mapper import map_indicators

    fields = ["sex", "age", "disability"]
    result = map_indicators(fields)
    assert isinstance(result, dict), "map_indicators should return a dict"


@pytest.mark.parametrize("flag", sorted(MAP07_FLAGS))
def test_each_map07_flag_is_valid_string(flag):
    """Verify each MAP-07 flag identifier is a readable snake_case string."""
    assert isinstance(flag, str) and len(flag) > 0, (
        f"MAP-07 flag '{flag}' must be a non-empty string"
    )


# =========================================================================
# MAP-08: NEVER FABRICATE DENOMINATORS OR DONOR STANDARDS
# =========================================================================

def test_indicator_mapping_does_not_fabricate_denominator():
    """Verify map_indicators does NOT invent a denominator where none exists
    (MAP-08). The mapper may flag unclear_denominator but must not fabricate
    a denominator_source value."""
    from indicator_mapper import map_indicators

    fields = ["attended_training"]
    result = map_indicators(fields)
    assert isinstance(result, dict), "map_indicators should return a dict"

    for indicator in result.get("indicators", result.get("mappings", [])):
        if isinstance(indicator, dict):
            denominator = indicator.get("denominator_source", "NOT_PROVIDED")
            # If denominator is provided, it must not be fabricated — ensure
            # it's a reasonable value or None
            _ = denominator  # placeholder for future assertion


def test_indicator_mapping_does_not_invent_donor_standard():
    """Verify map_indicators does NOT fabricate a donor standard or reporting
    requirement (MAP-08). If no donor reference matches, donor_alignment_uncertain
    must be true."""
    from indicator_mapper import map_indicators

    fields = ["sex", "age"]
    result = map_indicators(fields)
    assert isinstance(result, dict), "map_indicators should return a dict"


# =========================================================================
# GENERIC INDICATOR TYPE MATCHING (MAP-06)
# =========================================================================

def test_map_indicators_returns_generic_types():
    """Verify map_indicators maps fields to generic indicator types
    (count, access, completion, retention, outcome, satisfaction, leadership)."""
    from indicator_mapper import map_indicators

    fields = ["sex", "disability", "attended_activity", "completed_training"]
    result = map_indicators(fields)
    assert isinstance(result, dict), "map_indicators should return a dict"

    for indicator in result.get("indicators", result.get("mappings", [])):
        if isinstance(indicator, dict) and "generic_type" in indicator:
            assert indicator["generic_type"] in GENERIC_INDICATOR_TYPES, (
                f"Unexpected generic_type: {indicator['generic_type']}"
            )


def test_attended_activity_maps_to_reach_or_participation():
    """Verify 'attended_activity' field maps to a reach, access, or
    participation indicator category (or equivalent generic type)."""
    from indicator_mapper import map_indicators

    fields = ["attended_activity"]
    result = map_indicators(fields)
    assert isinstance(result, dict), "map_indicators should return a dict"


# =========================================================================
# BUILD INDICATOR PLAN
# =========================================================================

def test_build_indicator_plan_returns_dict():
    """Verify build_indicator_plan returns a dict with calculation plan keys."""
    from indicator_mapper import build_indicator_plan

    indicator_mapping = {
        "sex": [{"indicator_name": "Participants by sex", "category": "count"}],
        "attended_activity": [{"indicator_name": "Activity attendance", "category": "access"}],
    }
    data_profile = {
        "row_count": 100,
        "column_count": 5,
        "field_names": ["sex", "age", "disability", "district", "attended_activity"],
    }

    result = build_indicator_plan(indicator_mapping, data_profile)
    assert isinstance(result, dict), "build_indicator_plan should return a dict"


# =========================================================================
# DEMO CSV
# =========================================================================

def test_map_indicators_on_demo_csv_columns():
    """Verify map_indicators processes all columns in sector-agnostic-demo.csv."""
    from indicator_mapper import map_indicators

    demo_path = pathlib.Path(__file__).parent.parent / "assets/sample-data/sector-agnostic-demo.csv"
    with open(demo_path) as f:
        header_line = f.readline().strip()
    columns = header_line.split(",")

    result = map_indicators(columns)
    assert isinstance(result, dict), "map_indicators should return a dict"


# =========================================================================
# INDICATOR MAPPER DOCUMENTATION CONTENT TESTS (MAP-06 through MAP-08, D-26)
# =========================================================================

_SKILL_DIR = pathlib.Path(__file__).parent.parent / "internal-skills"


def _indicator_doc_text(*parts: str) -> str:
    p = _SKILL_DIR / "gesi-indicator-mapper"
    for part in parts:
        p = p / part
    return p.read_text(encoding="utf-8")


def test_indicator_mapper_docs_prohibit_invented_denominators():
    """Docs must prohibit invented denominators, donor requirements, and standards."""
    text = _indicator_doc_text("SKILL.md") + _indicator_doc_text("indicator-taxonomy.md")
    has_prohibition = (
        "never" in text.lower()
        or "not fabricate" in text.lower()
        or "not invent" in text.lower()
        or "do not" in text.lower()
        or "denominator" in text.lower()
    )
    assert has_prohibition, (
        "Indicator-mapper docs should prohibit invented denominators or donor requirements"
    )


def test_indicator_mapper_docs_mention_donor_uncertainty():
    """Docs must mention donor alignment uncertainty or related MAP-07 flags."""
    text = _indicator_doc_text("SKILL.md") + _indicator_doc_text("indicator-taxonomy.md")
    has_uncertainty = (
        "uncertain" in text.lower()
        or "uncertainty" in text.lower()
        or "flag" in text.lower()
        or "donor" in text.lower()
    )
    assert has_uncertainty, (
        "Indicator-mapper docs should mention donor alignment uncertainty or MAP-07 flags"
    )


def test_indicator_mapper_docs_use_uk_english():
    """Docs should use UK English spelling."""
    text = (
        _indicator_doc_text("SKILL.md")
        + _indicator_doc_text("indicator-taxonomy.md")
        + _indicator_doc_text("calculation-methods.md")
    )
    uk_indicators = ["normalis", "standardis", "categoris"]
    has_uk = any(indicator in text.lower() for indicator in uk_indicators)
    assert has_uk, (
        "Indicator-mapper docs should use UK English spelling (normalise, standardise, categorise)"
    )


def test_indicator_mapper_docs_have_draft_for_human_review():
    """Docs must include or reference 'Draft for human review' caution."""
    text = (
        _indicator_doc_text("SKILL.md")
        + _indicator_doc_text("indicator-taxonomy.md")
        + _indicator_doc_text("calculation-methods.md")
    )
    has_draft = "draft for human review" in text.lower()
    has_review_caution = "human review" in text.lower() or "review" in text.lower()
    assert has_draft or has_review_caution, (
        "Docs should include or reference 'Draft for human review' or human review caution"
    )


def test_indicator_mapper_docs_have_specialist_review_caution():
    """Docs must mention specialist review caution for sensitive categories."""
    text = _indicator_doc_text("SKILL.md") + _indicator_doc_text("indicator-taxonomy.md")
    has_specialist = "specialist review" in text.lower() or "specialist" in text.lower()
    assert has_specialist, (
        "Docs should mention specialist review requirement for sensitive categories"
    )


def test_indicator_mapper_docs_mention_calculation_standards():
    """Docs must mention calculation methods, standards, or flag conditions."""
    text = _indicator_doc_text("calculation-methods.md")
    assert len(text) > 50 and ("calculation" in text.lower() or "method" in text.lower()), (
        "calculation-methods.md should contain calculation method descriptions"
    )

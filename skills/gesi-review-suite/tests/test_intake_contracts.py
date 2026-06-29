"""
Phase 2 intake contract tests for GESI Review Suite.

These tests cover INTK-01 through INTK-08 and intake decisions D-01 through
D-06, D-17, D-19, D-20, and D-29. They intentionally exercise the contract
surface used by the orchestrator before workspace creation.
"""
import json
import pathlib
import re

import jsonschema
import pytest
import yaml

_THIS_DIR = pathlib.Path(__file__).parent
_PACKAGE_ROOT = _THIS_DIR.parent
_SCHEMA_DIR = _PACKAGE_ROOT / "schemas"
_INTAKE_DIR = _PACKAGE_ROOT / "intake"
_PHASE02_FIXTURE_DIR = _THIS_DIR / "fixtures" / "phase02"

_CANONICAL_SCHEMA = _SCHEMA_DIR / "intake.schema.json"
_MIRROR_SCHEMA = _INTAKE_DIR / "intake_schema.json"
_QUESTIONS_YAML = _INTAKE_DIR / "intake_questions.yaml"
_UI_SPEC_YAML = _INTAKE_DIR / "intake_ui_spec.yaml"
_VALIDATION_RULES_YAML = _INTAKE_DIR / "intake_validation_rules.yaml"
_EXAMPLE_COMPLETED_INTAKE = _INTAKE_DIR / "example_completed_intake.json"

_PHASE02_FIXTURES = sorted(_PHASE02_FIXTURE_DIR.glob("intake_*.json"))

_D20_AUDIENCE_OPTIONS = {
    "donor_funder",
    "implementing_organisation_management",
    "programme_team",
    "meal_mel_merl_team",
    "gesi_inclusion_specialist",
    "safeguarding_protection_specialist",
    "field_team_partners",
    "client_commissioning_organisation",
    "proposal_business_development_team",
    "evaluation_learning_team",
    "csr_foundation_board",
    "public_community_facing",
}

_FORBIDDEN_PARTICIPANT_KEYS = {
    "participant_name",
    "beneficiary_name",
    "full_name",
    "first_name",
    "last_name",
    "phone",
    "phone_number",
    "email",
    "address",
    "national_id",
    "aadhaar",
    "passport",
}

_APPROVED_BRAND_EMAILS = {"ashley@eyekyam.com", "vidya@eyekyam.com"}


def _read_json(path: pathlib.Path) -> dict:
    return json.loads(path.read_text())


def _read_yaml(path: pathlib.Path) -> dict:
    data = yaml.safe_load(path.read_text())
    assert isinstance(data, dict), f"{path.name} must contain a YAML mapping"
    return data


def _walk_json(value):
    if isinstance(value, dict):
        for key, child in value.items():
            yield key, child
            yield from _walk_json(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_json(child)


def _schema_has_path(schema: dict, dotted_path: str) -> bool:
    node = schema
    for part in dotted_path.split("."):
        properties = node.get("properties", {})
        if part not in properties:
            return False
        node = properties[part]
        if node.get("type") == "array":
            node = node.get("items", node)
    return True


def test_intake_schema_mirror_matches_canonical_json() -> None:
    """T-02-01-01: canonical and mirrored intake schemas must stay equivalent."""
    assert _read_json(_CANONICAL_SCHEMA) == _read_json(_MIRROR_SCHEMA)


@pytest.mark.parametrize("fixture_path", _PHASE02_FIXTURES, ids=[p.name for p in _PHASE02_FIXTURES])
def test_phase02_intake_fixtures_validate_against_schema(fixture_path: pathlib.Path) -> None:
    """INTK-08: completed intake fixtures must validate against the master schema."""
    schema = _read_json(_CANONICAL_SCHEMA)
    fixture = _read_json(fixture_path)
    jsonschema.validate(instance=fixture, schema=schema)


def test_example_completed_intake_validates_against_schema() -> None:
    """INTK-08: the packaged example intake must stay schema-valid."""
    jsonschema.validate(instance=_read_json(_EXAMPLE_COMPLETED_INTAKE), schema=_read_json(_CANONICAL_SCHEMA))


def test_schema_declares_master_intake_sections() -> None:
    """INTK-07: schema must expose all required PRD master intake sections."""
    schema = _read_json(_CANONICAL_SCHEMA)
    expected_sections = {
        "intake_metadata",
        "project",
        "purpose",
        "audience",
        "inputs",
        "data_status",
        "safety",
        "dimensions",
        "indicators",
        "comparison",
        "outputs",
        "branding",
        "review",
    }
    assert expected_sections.issubset(set(schema.get("required", [])))
    assert expected_sections.issubset(set(schema.get("properties", {})))


@pytest.mark.parametrize("fixture_path", _PHASE02_FIXTURES, ids=[p.name for p in _PHASE02_FIXTURES])
def test_phase02_fixtures_do_not_contain_participant_identifiers(fixture_path: pathlib.Path) -> None:
    """T-02-01-02: fixtures must use synthetic project-level examples only."""
    fixture = _read_json(fixture_path)
    for key, value in _walk_json(fixture):
        assert key not in _FORBIDDEN_PARTICIPANT_KEYS, (
            f"{fixture_path.name} contains participant-style identifier key {key!r}"
        )
        if isinstance(value, str):
            if re.search(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
                assert value in _APPROVED_BRAND_EMAILS, (
                    f"{fixture_path.name} contains an email-like value outside approved brand metadata"
                )
            is_iso_date = bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value))
            assert is_iso_date or not re.fullmatch(r"\+?\d[\d ()-]{7,}\d", value), (
                f"{fixture_path.name} contains a phone-like value"
            )


def test_intake_ui_spec_encodes_progressive_confirmation_and_import_behaviour() -> None:
    """INTK-01 and D-01-D-06/D-17/D-29: intake UX must be progressive and confirmed."""
    ui_spec = _read_yaml(_UI_SPEC_YAML)

    assert ui_spec.get("progressive_mode") is True, "D-01 requires one-question progressive intake"
    assert ui_spec.get("max_questions_per_turn") == 1, "D-01 requires one question per turn by default"
    assert ui_spec.get("retry_limit") == 1, "D-02 and D-29 require one clarification retry"
    assert ui_spec.get("required_answers_block_progression") is True
    assert ui_spec.get("unresolved_gap_policy", {}).get("record_after_retries") == 1
    assert ui_spec.get("confirmation_requires_full_answer_set") is True, (
        "D-03, D-04, and D-17 require full answer-set confirmation before workspace creation"
    )
    assert ui_spec.get("workspace_creation_requires_confirmed_intake") is True
    assert ui_spec.get("structured_json", {}).get("advanced_only") is True, (
        "D-06 requires structured JSON only as an explicit advanced import path"
    )
    assert ui_spec.get("template_prompts", {}).get("after_core_basics") is True, (
        "D-05 requires template prompts after purpose, audience, safety, and data status"
    )


def test_intake_questions_cover_normal_types_and_advanced_json_only() -> None:
    """INTK-02 through INTK-06: normal intake uses MCQ, checkbox, free text, and file upload."""
    question_bank = _read_yaml(_QUESTIONS_YAML)
    questions = question_bank.get("questions")
    assert isinstance(questions, list) and questions, "intake_questions.yaml must define questions"

    normal_questions = [q for q in questions if not q.get("advanced_only")]
    normal_types = {q.get("type") for q in normal_questions}
    assert {"mcq", "checkbox", "free_text", "file_upload"}.issubset(normal_types)
    assert "structured_json" not in normal_types, (
        "D-06: structured_json must not appear in the normal practitioner question order"
    )

    advanced_json_questions = [q for q in questions if q.get("type") == "structured_json"]
    assert [q.get("id") for q in advanced_json_questions] == ["Q-ADVANCED-INTAKE-JSON"]
    assert advanced_json_questions[0].get("advanced_only") is True
    assert advanced_json_questions[0].get("stores_to") == "inputs.template_files"


def test_question_stores_to_paths_exist_in_schema() -> None:
    """INTK-07: question stores_to paths must align with schema properties."""
    schema = _read_json(_CANONICAL_SCHEMA)
    questions = _read_yaml(_QUESTIONS_YAML).get("questions", [])
    missing_paths = [
        question.get("stores_to")
        for question in questions
        if question.get("stores_to") and not _schema_has_path(schema, question["stores_to"])
    ]
    assert not missing_paths, f"Question stores_to paths missing from schema: {missing_paths}"


def test_intake_questions_include_full_d20_audience_options() -> None:
    """D-19 and D-20: intake captures primary/secondary audiences and all first-class options."""
    questions = _read_yaml(_QUESTIONS_YAML).get("questions", [])
    by_id = {question.get("id"): question for question in questions}

    primary = by_id.get("Q-AUDIENCE-PRIMARY")
    secondary = by_id.get("Q-AUDIENCE-SECONDARY")
    facing = by_id.get("Q-AUDIENCE-FACING")

    assert primary and primary.get("type") == "mcq"
    assert secondary and secondary.get("type") == "checkbox"
    assert facing and facing.get("type") == "mcq"
    assert _D20_AUDIENCE_OPTIONS.issubset(set(primary.get("options", [])))
    assert _D20_AUDIENCE_OPTIONS.issubset(set(secondary.get("options", [])))
    assert set(facing.get("options", [])) >= {"internal", "external_limited", "public"}


def test_validation_rules_cover_required_intake_behaviour() -> None:
    """INTK-01-08: validation rules must block unsafe or incomplete intake states."""
    rules = _read_yaml(_VALIDATION_RULES_YAML).get("validation_rules")
    assert isinstance(rules, list) and rules, "intake_validation_rules.yaml must define rules"
    rule_ids = {rule.get("rule_id") for rule in rules}

    expected_rule_ids = {
        "VR-REQUIRED-CORE",
        "VR-ONE-RETRY-TO-GAP",
        "VR-ENUM-USE-CASE",
        "VR-OUTPUT-REQUIRES-AUDIENCE",
        "VR-SENSITIVE-CONSENT-CHECK",
        "VR-ADVANCED-JSON-EXPLICIT",
        "VR-FILE-TYPE-SUPPORTED",
    }
    assert expected_rule_ids.issubset(rule_ids)

    one_retry_rule = next(rule for rule in rules if rule.get("rule_id") == "VR-ONE-RETRY-TO-GAP")
    assert one_retry_rule.get("retry_limit") == 1
    assert one_retry_rule.get("records_unresolved_gap") is True

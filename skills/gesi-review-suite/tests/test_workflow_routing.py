import json
import pathlib
import sys

import pytest
import yaml


PACKAGE_ROOT = pathlib.Path(__file__).resolve().parents[1]
PROJECT_ROOT = PACKAGE_ROOT.parent
WORKFLOW_PLANS_PATH = PACKAGE_ROOT / "internal-skills" / "gesi-orchestrator" / "workflow-plans.yaml"
ROUTING_CASES_PATH = PACKAGE_ROOT / "tests" / "fixtures" / "phase02" / "routing_cases.json"

sys.path.insert(0, str(PACKAGE_ROOT / "scripts"))
from asset_loader import get_context_pack  # noqa: E402


EXPECTED_WORKFLOWS = {
    "donor_reporting_inclusion_annex",
    "equity_gap_review",
    "proposal_evidence_pack",
    "baseline_midline_endline_review",
    "data_collection_improvement_note",
    "client_presentation_pack",
}

DOWNSTREAM_STAGES = {
    "field_mapping",
    "indicator_mapping",
    "disaggregation_review",
    "equity_analysis",
    "intersection_review",
    "interpretation",
    "recommendations",
    "report_builder",
    "deck_builder",
    "dashboard_builder",
    "quality_review",
}


def load_workflow_plans() -> dict:
    with WORKFLOW_PLANS_PATH.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    assert isinstance(data, dict)
    return data


def route_case(config: dict, case: dict) -> dict:
    rules = config["routing_rules"]
    filters = config["audience_safety_filters"]
    workflow_id = rules["primary_use_case_map"][case["primary_use_case"]]
    workflow = config["workflows"][workflow_id]
    compatible_outputs = set(workflow["required_outputs"])
    compatible_outputs.update(workflow.get("optional_output_addons", []))

    requested = set(case["requested_outputs"])
    allowed = sorted(requested & compatible_outputs)
    blocked = []

    audience_filter = filters.get(case["audience"], {})
    if case["external_facing"]:
        audience_filter = {
            **filters.get("external_facing", {}),
            **audience_filter,
        }

    for output_id in audience_filter.get("blocked_outputs", []):
        if output_id in allowed:
            allowed.remove(output_id)
            blocked.append(output_id)

    return {
        "workflow_id": workflow_id,
        "allowed_outputs": sorted(allowed),
        "blocked_outputs": sorted(blocked),
    }


def test_workflow_registry_contains_exactly_the_six_supported_workflows() -> None:
    config = load_workflow_plans()

    assert set(config["workflows"]) == EXPECTED_WORKFLOWS
    for workflow_id, workflow in config["workflows"].items():
        assert workflow["stages"], f"{workflow_id} must declare ordered stages"
        assert workflow["required_outputs"], f"{workflow_id} must declare required outputs"
        assert workflow["privacy_required_before"], (
            f"{workflow_id} must declare privacy ordering prerequisites"
        )
        assert workflow["final_delivery_prerequisites"], (
            f"{workflow_id} must declare final delivery prerequisites"
        )


def test_privacy_guard_precedes_every_mapping_analysis_interpretation_and_output_stage() -> None:
    config = load_workflow_plans()

    for workflow_id, workflow in config["workflows"].items():
        stages = workflow["stages"]
        assert "privacy_guard" in stages, f"{workflow_id} does not include privacy_guard"
        privacy_index = stages.index("privacy_guard")

        for stage in DOWNSTREAM_STAGES & set(stages):
            assert privacy_index < stages.index(stage), (
                f"{workflow_id}: privacy_guard must precede {stage}"
            )


@pytest.mark.parametrize(
    "case",
    json.loads(ROUTING_CASES_PATH.read_text(encoding="utf-8")),
    ids=lambda case: case["id"],
)
def test_routing_cases_select_primary_workflow_addons_and_output_specific_blocks(case: dict) -> None:
    config = load_workflow_plans()

    routed = route_case(config, case)

    assert routed["workflow_id"] == case["expected_workflow"]
    assert routed["allowed_outputs"] == sorted(case["expected_allowed_outputs"])
    assert routed["blocked_outputs"] == sorted(case["expected_blocked_outputs"])


def test_routing_rules_encode_mixed_purpose_and_confirmation_requirements() -> None:
    config = load_workflow_plans()
    rules = config["routing_rules"]

    assert rules["primary_driver"] == ["purpose.primary_use_case", "outputs.requested_outputs"]
    assert rules["mixed_purpose_handling"]["strategy"] == "single_primary_workflow_with_addons"
    assert rules["confirmation_required_before_workspace"] is True
    assert rules["unsafe_output_handling"]["scope"] == "output_specific"
    assert rules["unsafe_output_handling"]["safe_outputs_continue"] is True


@pytest.mark.parametrize(
    ("use_case", "stage"),
    [
        ("donor_reporting_inclusion_annex", "intake"),
        ("donor_reporting_inclusion_annex", "privacy_guard"),
        ("equity_gap_review", "equity_analysis"),
        ("proposal_evidence_pack", "report_builder"),
        ("client_presentation_pack", "deck_builder"),
        ("baseline_midline_endline_review", "quality_review"),
    ],
)
def test_context_pack_returns_package_relative_stage_assets(use_case: str, stage: str) -> None:
    pack = get_context_pack(use_case, stage)

    assert pack["status"] == "ok"
    assert pack["workflow"]["id"] == use_case
    assert pack["stage"]["id"] == stage

    path_groups = [
        "stage_instructions",
        "prompt_snippets",
        "references",
        "templates",
        "lookup_tables",
        "scripts",
    ]
    flattened_paths = [
        path
        for group in path_groups
        for path in pack.get(group, [])
    ]
    assert flattened_paths, "context pack must include configured package assets"

    for relative_path in flattened_paths:
        assert not relative_path.startswith("/")
        assert "workspace/" not in relative_path
        assert (PACKAGE_ROOT / relative_path).exists(), relative_path


def test_missing_context_pack_returns_structured_error() -> None:
    pack = get_context_pack("not_a_workflow", "privacy_guard")

    assert pack["status"] == "error"
    assert pack["error"]["code"] == "unknown_workflow"
    assert pack["workflow"]["id"] == "not_a_workflow"

#!/usr/bin/env python3
"""
asset_loader.py - Load context packs from the GESI Review Suite registry.

This module keeps bundled asset discovery separate from runtime workspace
creation. It returns package-relative instructions, snippets, references,
templates, lookup tables, and scripts for a workflow stage.

Run with:
    python3 gesi-review-suite/scripts/asset_loader.py --help
    python3 gesi-review-suite/scripts/asset_loader.py --list-registry
"""

import argparse
import json
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None  # type: ignore[assignment]

# Package root is parent of the scripts/ directory
PACKAGE_ROOT = Path(__file__).parent.parent

# Path to the registry YAML (Phase 2 will populate this file)
REGISTRY_PATH = PACKAGE_ROOT / "references" / "registry.yaml"
WORKFLOW_PLANS_PATH = PACKAGE_ROOT / "internal-skills" / "gesi-orchestrator" / "workflow-plans.yaml"

STAGE_ASSETS = {
    "intake": {
        "prompt_snippets": [
            "prompt-snippets/intake/mcq-questioner.md",
            "prompt-snippets/intake/checkbox-questioner.md",
            "prompt-snippets/intake/free-text-questioner.md",
            "prompt-snippets/intake/missing-info-handler.md",
            "prompt-snippets/intake/context-echo.md",
        ],
        "references": [
            "docs/USER_GUIDE.md",
            "docs/DATA_SAFETY_GUIDE.md",
        ],
        "templates": [],
        "lookup_tables": [
            "assets/lookup-tables/sector-keywords.yaml",
            "assets/lookup-tables/donor-keywords.yaml",
        ],
        "scripts": [
            "scripts/context_store.py",
        ],
    },
    "workspace_initialisation": {
        "prompt_snippets": [],
        "references": [
            "docs/TECHNICAL_GUIDE.md",
        ],
        "templates": [],
        "lookup_tables": [],
        "scripts": [
            "hooks/init_workspace.py",
            "scripts/context_store.py",
        ],
    },
    "ingestion": {
        "prompt_snippets": [],
        "references": [
            "docs/DATA_SAFETY_GUIDE.md",
        ],
        "templates": [],
        "lookup_tables": [
            "assets/lookup-tables/common-field-names.yaml",
            "assets/lookup-tables/sector-keywords.yaml",
        ],
        "scripts": [
            "scripts/ingest_files.py",
            "scripts/data_profile.py",
            "scripts/extract_xlsx.py",
            "scripts/extract_pdf.py",
            "scripts/extract_docx.py",
            "scripts/extract_pptx.py",
        ],
    },
    "privacy_guard": {
        "prompt_snippets": [
            "prompt-snippets/safety/anonymisation-first.md",
            "prompt-snippets/safety/consent-review.md",
            "prompt-snippets/safety/refusal-redirection.md",
            "prompt-snippets/safety/sensitive-context-review.md",
            "prompt-snippets/safety/small-cell-warning.md",
        ],
        "references": [
            "references/standards/gdpr-style-privacy-principles.md",
            "references/standards/ocha-data-responsibility.md",
            "references/standards/iasc-data-responsibility.md",
        ],
        "templates": [],
        "lookup_tables": [
            "assets/lookup-tables/sensitive-fields.yaml",
            "assets/lookup-tables/common-category-values.yaml",
        ],
        "scripts": [
            "scripts/pii_scan.py",
            "scripts/consent_checker.py",
            "scripts/small_cell_suppression.py",
            "scripts/complementary_suppression.py",
        ],
    },
    "field_mapping": {
        "prompt_snippets": [
            "prompt-snippets/analysis/field-mapping.md",
        ],
        "references": [
            "references/dimensions/sex-and-gender.md",
            "references/dimensions/disability.md",
            "references/dimensions/location.md",
        ],
        "templates": [
            "templates/xlsx/indicator-map.xlsx",
        ],
        "lookup_tables": [
            "assets/lookup-tables/common-field-names.yaml",
            "assets/lookup-tables/common-category-values.yaml",
        ],
        "scripts": [
            "scripts/field_mapper.py",
            "scripts/table_normaliser.py",
        ],
    },
    "indicator_mapping": {
        "prompt_snippets": [
            "prompt-snippets/analysis/indicator-mapping.md",
        ],
        "references": [
            "references/indicator-library/reach-indicators.md",
            "references/indicator-library/participation-indicators.md",
            "references/indicator-library/data-quality-indicators.md",
        ],
        "templates": [
            "templates/xlsx/indicator-map.xlsx",
        ],
        "lookup_tables": [
            "assets/lookup-tables/common-field-names.yaml",
        ],
        "scripts": [
            "scripts/indicator_mapper.py",
        ],
    },
    "disaggregation_review": {
        "prompt_snippets": [
            "prompt-snippets/analysis/completeness-review.md",
        ],
        "references": [
            "references/standards/sdg-disaggregation.md",
            "references/dimensions/sex-and-gender.md",
            "references/dimensions/age.md",
            "references/dimensions/disability.md",
        ],
        "templates": [
            "templates/xlsx/disaggregation-matrix.xlsx",
        ],
        "lookup_tables": [
            "assets/lookup-tables/age-group-sets.yaml",
            "assets/lookup-tables/common-category-values.yaml",
        ],
        "scripts": [
            "scripts/disagg_completeness.py",
            "scripts/missingness_profile.py",
        ],
    },
    "equity_analysis": {
        "prompt_snippets": [
            "prompt-snippets/analysis/equity-gap-review.md",
        ],
        "references": [
            "references/indicator-library/reach-indicators.md",
            "references/indicator-library/access-indicators.md",
            "references/indicator-library/outcome-indicators.md",
            "references/safe-language/caveat-bank.md",
        ],
        "templates": [
            "templates/xlsx/disaggregation-matrix.xlsx",
            "templates/xlsx/suppression-log.xlsx",
        ],
        "lookup_tables": [
            "assets/lookup-tables/common-category-values.yaml",
        ],
        "scripts": [
            "scripts/group_counts.py",
            "scripts/equity_gap.py",
        ],
    },
    "intersection_review": {
        "prompt_snippets": [
            "prompt-snippets/analysis/intersectional-review.md",
            "prompt-snippets/safety/sensitive-context-review.md",
        ],
        "references": [
            "references/dimensions/gbv-and-protection-sensitive.md",
            "references/dimensions/caste-tribe-ethnicity-race.md",
            "references/safe-language/avoid-stigma.md",
        ],
        "templates": [
            "templates/xlsx/suppression-log.xlsx",
        ],
        "lookup_tables": [
            "assets/lookup-tables/sensitive-fields.yaml",
        ],
        "scripts": [
            "scripts/intersectional_table.py",
            "scripts/small_cell_suppression.py",
        ],
    },
    "interpretation": {
        "prompt_snippets": [
            "prompt-snippets/analysis/interpretation.md",
            "prompt-snippets/qa/narrative-honesty.md",
        ],
        "references": [
            "references/safe-language/safe-claims.md",
            "references/safe-language/unsafe-claims.md",
            "references/safe-language/caveat-bank.md",
        ],
        "templates": [],
        "lookup_tables": [],
        "scripts": [
            "scripts/narrative_claim_checker.py",
        ],
    },
    "recommendations": {
        "prompt_snippets": [
            "prompt-snippets/analysis/interpretation.md",
        ],
        "references": [
            "references/safe-language/recommendations-language.md",
            "references/output-guidance/data-collection-improvement-note.md",
        ],
        "templates": [
            "templates/xlsx/action-matrix.xlsx",
        ],
        "lookup_tables": [],
        "scripts": [
            "scripts/recommendation_builder.py",
        ],
    },
    "report_builder": {
        "prompt_snippets": [
            "prompt-snippets/outputs/report-assembler.md",
            "prompt-snippets/outputs/donor-annex-writer.md",
            "prompt-snippets/outputs/management-brief-writer.md",
            "prompt-snippets/outputs/proposal-pack-writer.md",
        ],
        "references": [
            "references/output-guidance/full-review-report.md",
            "references/output-guidance/donor-annex.md",
            "references/output-guidance/management-brief.md",
            "references/output-guidance/proposal-evidence-pack.md",
        ],
        "templates": [
            "templates/docx/full-gesi-review.docx",
            "templates/docx/donor-inclusion-annex.docx",
            "templates/docx/management-brief.docx",
            "templates/docx/proposal-evidence-pack.docx",
            "templates/docx/data-collection-improvement-note.docx",
            "templates/markdown/full-gesi-review.md",
            "templates/markdown/donor-inclusion-annex.md",
            "templates/markdown/management-brief.md",
            "templates/markdown/proposal-evidence-pack.md",
            "templates/markdown/data-collection-improvement-note.md",
        ],
        "lookup_tables": [],
        "scripts": [
            "scripts/report_json_builder.py",
            "scripts/render_markdown.py",
            "scripts/render_docx.py",
            "scripts/render_pdf.py",
        ],
    },
    "deck_builder": {
        "prompt_snippets": [
            "prompt-snippets/outputs/deck-writer.md",
        ],
        "references": [
            "references/output-guidance/pptx-presentation.md",
        ],
        "templates": [
            "templates/pptx/gesi-client-presentation.pptx",
            "templates/pptx/donor-summary-deck.pptx",
            "templates/pptx/management-decision-deck.pptx",
        ],
        "lookup_tables": [],
        "scripts": [
            "scripts/render_pptx.py",
        ],
    },
    "dashboard_builder": {
        "prompt_snippets": [
            "prompt-snippets/outputs/dashboard-narrative.md",
        ],
        "references": [
            "references/output-guidance/interactive-dashboard.md",
        ],
        "templates": [
            "templates/html/dashboard-template.html",
            "templates/html/dashboard-style.css",
            "templates/html/dashboard-script.js",
        ],
        "lookup_tables": [],
        "scripts": [
            "scripts/render_dashboard_html.py",
        ],
    },
    "quality_review": {
        "prompt_snippets": [
            "prompt-snippets/qa/calculation-check.md",
            "prompt-snippets/qa/final-review.md",
            "prompt-snippets/qa/narrative-honesty.md",
            "prompt-snippets/qa/source-check.md",
            "prompt-snippets/qa/suppression-check.md",
        ],
        "references": [
            "docs/QA_GUIDE.md",
            "assets/checklists/output-review-checklist.md",
            "assets/checklists/human-signoff-checklist.md",
        ],
        "templates": [
            "templates/xlsx/suppression-log.xlsx",
        ],
        "lookup_tables": [
            "assets/lookup-tables/sensitive-fields.yaml",
        ],
        "scripts": [
            "scripts/qa_runner.py",
        ],
    },
}


def load_registry() -> dict:
    """
    Load the asset registry from references/registry.yaml.

    Returns the parsed registry dict, or {} if the file does not exist.
    """
    if not REGISTRY_PATH.exists():
        return {}

    if yaml is None:
        print(
            "WARNING: PyYAML not installed; cannot load registry. "
            "Run: pip install 'PyYAML>=6.0,<7'",
            file=sys.stderr,
        )
        return {}

    with REGISTRY_PATH.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)

    return data or {}


def load_workflow_plans() -> dict:
    """Load and validate the workflow routing registry."""
    if not WORKFLOW_PLANS_PATH.exists():
        return {}

    if yaml is None:
        print(
            "WARNING: PyYAML not installed; cannot load workflow plans. "
            "Run: pip install 'PyYAML>=6.0,<7'",
            file=sys.stderr,
        )
        return {}

    with WORKFLOW_PLANS_PATH.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)

    if not isinstance(data, dict):
        return {}
    if not isinstance(data.get("workflows"), dict):
        return {}
    if not isinstance(data.get("stage_catalog"), dict):
        return {}
    return data


def _error_pack(use_case: str, stage: str, code: str, message: str) -> dict:
    return {
        "status": "error",
        "error": {
            "code": code,
            "message": message,
        },
        "workflow": {
            "id": use_case,
        },
        "stage": {
            "id": stage,
        },
        "stage_instructions": [],
        "prompt_snippets": [],
        "references": [],
        "templates": [],
        "lookup_tables": [],
        "scripts": [],
    }


def _as_list(value) -> list:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _stage_instruction_paths(stage_id: str, stage_meta: dict) -> list[str]:
    paths = []
    for key in ("skill", "script"):
        value = stage_meta.get(key)
        if value:
            paths.append(value)
    if stage_id == "intake":
        paths.append("internal-skills/gesi-orchestrator/routing-matrix.md")
    return paths


def _existing_relative_paths(paths: list[str]) -> list[str]:
    existing = []
    for path in paths:
        if path.startswith("/") or "workspace/" in path:
            continue
        if (PACKAGE_ROOT / path).exists():
            existing.append(path)
    return existing


def get_context_pack(use_case: str, stage: str) -> dict:
    """
    Return a context pack dict for the given use_case and workflow stage.

    A context pack bundles references, prompt snippets, templates, and scripts
    needed for a specific stage of a specific use-case workflow.

    Args:
        use_case: One of the six workflow identifiers.
        stage: One of the workflow stage identifiers.

    Returns:
        Structured context pack dict. Errors are returned as data instead of
        unhandled exceptions so the orchestrator can fail closed.
    """
    plans = load_workflow_plans()
    workflows = plans.get("workflows", {})
    stage_catalog = plans.get("stage_catalog", {})

    if use_case not in workflows:
        return _error_pack(
            use_case,
            stage,
            "unknown_workflow",
            f"No workflow found for use case: {use_case}",
        )

    workflow = workflows[use_case]
    workflow_stages = _as_list(workflow.get("stages"))
    if stage not in workflow_stages:
        return _error_pack(
            use_case,
            stage,
            "stage_not_in_workflow",
            f"Stage {stage} is not configured for workflow {use_case}",
        )

    if stage not in stage_catalog:
        return _error_pack(
            use_case,
            stage,
            "unknown_stage",
            f"No stage catalog entry found for stage: {stage}",
        )

    stage_meta = stage_catalog[stage]
    configured_assets = STAGE_ASSETS.get(stage, {})
    stage_instructions = _stage_instruction_paths(stage, stage_meta)

    return {
        "status": "ok",
        "workflow": {
            "id": use_case,
            "name": workflow.get("name", ""),
            "primary_use_case": workflow.get("primary_use_case", use_case),
            "stages": workflow_stages,
            "required_outputs": _as_list(workflow.get("required_outputs")),
            "optional_output_addons": _as_list(workflow.get("optional_output_addons")),
            "privacy_required_before": _as_list(workflow.get("privacy_required_before")),
            "final_delivery_prerequisites": _as_list(
                workflow.get("final_delivery_prerequisites")
            ),
            "audience_safety_profile": workflow.get("audience_safety_profile", ""),
        },
        "stage": {
            "id": stage,
            "name": stage_meta.get("name", ""),
        },
        "stage_instructions": _existing_relative_paths(stage_instructions),
        "prompt_snippets": _existing_relative_paths(
            _as_list(configured_assets.get("prompt_snippets"))
        ),
        "references": _existing_relative_paths(
            _as_list(configured_assets.get("references"))
        ),
        "templates": _existing_relative_paths(
            _as_list(configured_assets.get("templates"))
        ),
        "lookup_tables": _existing_relative_paths(
            _as_list(configured_assets.get("lookup_tables"))
        ),
        "scripts": _existing_relative_paths(_as_list(configured_assets.get("scripts"))),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "asset_loader.py — Load context packs from the GESI Review Suite registry. "
            "Status: scaffolded; implementation belongs to Phase 2."
        )
    )
    parser.add_argument(
        "--list-registry",
        action="store_true",
        help="Print the loaded registry contents to stdout.",
    )
    parser.add_argument(
        "--list-workflows",
        action="store_true",
        help="Print the loaded workflow plans to stdout.",
    )
    parser.add_argument(
        "--use-case",
        help="Workflow/use-case ID for context-pack lookup.",
    )
    parser.add_argument(
        "--stage",
        help="Stage ID for context-pack lookup.",
    )
    args = parser.parse_args()

    if args.list_registry:
        registry = load_registry()
        if not registry:
            print("Registry is empty or not yet populated (Phase 2 deliverable).")
        else:
            if yaml is not None:
                print(yaml.dump(registry, default_flow_style=False, allow_unicode=True))
            else:
                print(json.dumps(registry, indent=2))
    elif args.list_workflows:
        plans = load_workflow_plans()
        print(json.dumps(plans, indent=2))
    elif args.use_case or args.stage:
        if not args.use_case or not args.stage:
            parser.error("--use-case and --stage must be provided together")
        print(json.dumps(get_context_pack(args.use_case, args.stage), indent=2))
    else:
        print(
            "asset_loader.py - run with --list-registry, --list-workflows, "
            "or --use-case WORKFLOW --stage STAGE."
        )


if __name__ == "__main__":
    main()

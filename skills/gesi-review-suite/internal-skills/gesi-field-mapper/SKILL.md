---
name: gesi-field-mapper
description: Maps dataset columns to canonical GESI dimensions including sex, age, disability, ethnicity, and geographic disaggregation.
phase: "3"
disable-model-invocation: true
user-invocable: false
---

# GESI Field Mapper — Internal Stage Skill

Internal stage skill — loaded by the orchestrator via relative path; not a top-level skill.

## Purpose

Maps messy or inconsistently named data fields, document sections, and category values to standard GESI concepts, preserving original values in the mapping output and requiring user confirmation for low-confidence or sensitive field mappings.

## Stage

Field mapping and normalisation — runs after privacy guard (pre-analysis pass) clears the data for analysis. Mapping will not proceed if privacy artifacts are missing or if `safety_review.json` has `review_status: blocked`.

## Inputs Expected

- `file_manifest.json` and data profiles from ingest stage
- `safety_review.json` with approved fields for analysis
- `assets/lookup-tables/common-field-names.yaml` — alias-to-standard-concept mappings
- `assets/lookup-tables/common-category-values.yaml` — value normalisation rules
- `assets/lookup-tables/age-group-sets.yaml` — age group band definitions

## Outputs Produced

- `field_mapping.json` — maps each source field to its standard GESI concept (or `unmapped` with reason)
- `mapping_audit_log.json` — append-only audit log of every mapping transformation
- `handoffs/mapping.json` — stage handoff with mapping results, human questions, and privacy verdicts

## Confirmation Threshold

- Field mappings with confidence score **below 0.8** require user confirmation before proceeding to analysis.
- **Sensitive category mappings** (GBV survivor, HIV status, religion, caste, tribe, disability, ethnicity, household income, migration status) are always forced to a confidence score below 0.8, ensuring they always require user confirmation per D-22 and D-25.
- High-confidence non-sensitive mappings (score >= 0.8) proceed silently and are logged to the audit trail.

## Category Preservation

- `unknown`, `not disclosed`, and `prefer not to say` are always preserved as distinct values. They must **never** be auto-consolidated or collapsed into a generic missing/unknown category.
- Consolidation of any category value requires an explicit user confirmation prompt per D-28.
- Category status is recorded as one of: `distinct`, `consolidated`, or `sensitive` per D-23.

## Safety Requirements

- MUST preserve original field names and values alongside mapped equivalents — never overwrite source data.
- MUST flag sensitive field mappings for confirmation before using in analysis — sensitive categories are never invisibly standardised per MAP-05.
- MUST require user confirmation for any mapping with confidence below 0.8 (the confirmation threshold).
- MUST NOT infer sensitive attributes (disability, ethnicity, religion) from indirect fields (names, addresses, appearance).
- MUST NOT invent or fabricate mapping standards where no alias match exists — flag ambiguity as a human question.
- Specialist review is required when sensitive categories are mapped; mark outputs as `Draft for human review`.
- All user-facing mapping questions must be presented using UK English and non-stigmatising language.

## Loading Notes

Loaded by the orchestrator at runtime using:

```
internal-skills/gesi-field-mapper/SKILL.md
```

The model-level mapping task uses standard concept lookups from `common-field-names.yaml`. The deterministic script `scripts/field_mapper.py` handles alias matching; the model resolves ambiguous or novel field names and presents confirmation questions.

## Handoff Contract

When field mapping completes, `stage_handoff.json` must contain:

- `handoff_metadata.stage`: `"field_mapping"`
- `mappings`: list of source field → standard concept mappings with confidence scores
- `unmapped_fields`: list of fields that could not be confidently mapped
- `confirmation_required`: list of mappings requiring user sign-off before analysis
- `warnings`: any sensitive field flags or low-confidence mapping clusters

---
name: gesi-indicator-mapper
description: Maps canonical GESI dimensions to donor indicator frameworks and calculates reporting-ready values.
phase: "3"
disable-model-invocation: true
user-invocable: false
---

# GESI Indicator Mapper — Internal Stage Skill

Internal stage skill — loaded by the orchestrator via relative path; not a top-level skill.

## Purpose

Maps available data fields to standard GESI indicators (reach, participation, access, completion, retention, leadership, decision-making, outcomes, parity ratios, equity gaps), selects appropriate calculation methods for each indicator, and produces a calculation plan for the analysis stage.

## Stage

Indicator selection and calculation planning — runs after field mapping is confirmed, before disaggregation and equity analysis. The mapping hook enforces a privacy precondition: indicator mapping will not proceed if privacy artifacts are missing or if the privacy review is blocked.

## Inputs Expected

- `field_mapping.json` from field mapper stage
- `assets/lookup-tables/common-field-names.yaml`
- Reference fragments from `references/indicator-library/` for indicator definitions
- `intake.json` (provides workflow purpose and audience, which influence indicator selection)

## Outputs Produced

- `indicator_mapping.json` — maps each available field to its indicator category, with calculation method and MAP-07 uncertainty flags
- `mapping_audit_log.json` — append-only audit log appended with indicator mapping entries
- `handoffs/mapping.json` — stage handoff with indicator mappings, flags, and human questions

## Indicator Mapping Rules

- Fields are mapped to generic indicator types: `count`, `access`, `completion`, `retention`, `outcome`, `satisfaction`, `leadership` (per MAP-06).
- The mapper uses keyword-scored detection against type-specific keyword sets with fuzzy fallback.
- Each mapped indicator includes a calculation method description (never a fabricated specific formula).

## MAP-07 Uncertainty Flags

The mapper emits four flags per D-26 / MAP-07:
- `unclear_denominator`: no explicit denominator field detected for rate-based indicators
- `uncalculable_indicator`: required data fields for a calculation are absent
- `missing_data_dictionary_context`: no data dictionary or codebook is available to confirm definitions
- `donor_alignment_uncertain`: no donor reference or reporting framework matches the indicator

All flags are surfaced as `human_questions` in the stage handoff for user review.

## No-Invention Rule (MAP-08)

The indicator mapper must **never**:
- Invent a denominator where none exists in the available fields
- Fabricate a donor requirement or reporting standard
- Assume a specific calculation standard without evidence
- Pick a preferred indicator type when the match is ambiguous

When no match or flag-free mapping is possible, uncertainty is surfaced as a human question — the user must confirm or provide the correct indicator definition manually.

## Language Standards

All user-facing content in this skill uses **UK English** spelling. This includes normalising terms, categorising indicator types, standardising calculation references, and colouring uncertainty flags.

## Safety Requirements

- MUST NOT infer indicator values from indirect fields (do not calculate a disability outcome indicator from a field that was not explicitly mapped to disability).
- MUST flag any indicator that requires a denominator field that is absent from the data — these indicators cannot be calculated safely.
- MUST note data quality caveats for indicators based on self-reported data, voluntary collection, or highly missing columns.
- MUST use UK English and non-stigmatising language for all user-facing questions and cautions.
- Mark all mapping questions and uncertainty flags as `Draft for human review`.
- Human review is required for any indicator with one or more MAP-07 flags raised.
- Specialist review is required when sensitive categories (GBV, health status, caste, tribe, ethnicity, religion, disability) are involved in indicator mapping.

## Loading Notes

Loaded by the orchestrator at runtime using:

```
internal-skills/gesi-indicator-mapper/SKILL.md
```

The model selects indicators from the reference library and produces the calculation plan. Deterministic scripts in `scripts/` execute the plan.

## Handoff Contract

When indicator mapping completes, `stage_handoff.json` must contain:

- `handoff_metadata.stage`: `"indicator_mapping"`
- `indicators`: list of mapped indicators with field references and calculation method
- `mapping_audit_log_path`: path to `mapping_audit_log.json` in workspace
- `warnings`: missing denominator flags, data quality caveats, self-reported data notes
- `human_questions`: all MAP-07 flags that require user review

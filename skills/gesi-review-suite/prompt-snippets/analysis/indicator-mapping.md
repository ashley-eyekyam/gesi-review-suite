# Indicator Mapping

**Phase:** 3
**Status:** scaffolded; implementation belongs to Phase 3.
**Belongs to:** `internal-skills/gesi-indicator-mapper/`

## Purpose

Select appropriate GESI indicators from the confirmed field mapping and produce a calculation plan that maps each indicator to its deterministic script and input columns.

## When to Activate

After field mapping is confirmed, when the orchestrator moves to the indicator selection step before analysis.

## Inputs Expected

- Confirmed `field_mapping.json`
- `intake.json` (review purpose influences which indicators are prioritised)
- Reference fragments from `references/indicator-library/` for indicator definitions

## Outputs Produced

- `indicator_mapping.json` with selected indicators, field references, and calculation methods
- `calculation_plan.json` with ordered calculation steps for the analysis stage
- User-facing summary of selected indicators and any that could not be selected due to missing denominators

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/analysis/indicator-mapping.md`

Loaded after field mapping confirmation. The model selects indicators that can be supported by the available mapped fields and the review purpose.

## Safety Notes

- Only select indicators that have all required input fields available in the confirmed mapping
- Flag missing denominators clearly — do not calculate percentages without a denominator

## Handoff Expectations

`indicator_mapping.json` and `calculation_plan.json` are complete in the workspace. The orchestrator proceeds to the disaggregation check and analysis stages.

## TODO (Phase 3)

- [ ] Implement indicator selection logic using indicator-library reference fragments
- [ ] Implement denominator availability check for percentage and parity ratio indicators
- [ ] Implement calculation plan builder: ordered list of script calls with input column references
- [ ] Wire to indicator_mapper.py and mapping_hook.py

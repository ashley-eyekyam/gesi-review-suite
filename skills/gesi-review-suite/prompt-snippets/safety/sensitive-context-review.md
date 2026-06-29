# Sensitive Context Review

**Phase:** 3
**Status:** scaffolded; implementation belongs to Phase 3.
**Belongs to:** `internal-skills/gesi-privacy-guard/`

## Purpose

Review the programme context and data for sensitive conditions (GBV, health-sensitive data, fragile or conflict-affected setting, highly marginalised groups) that require heightened caution and may restrict what can be safely reported externally.

## When to Activate

During the pre-analysis privacy guard pass, when `intake.json` indicates a sensitive programme context or when the field mapper identifies sensitive field categories in the data.

## Inputs Expected

- `intake.json` for programme context (sector, geography, beneficiary group, sensitive dimension flags from intake)
- `safety_review.json` (partial — pii_findings and sensitive_fields completed so far)
- `assets/lookup-tables/sensitive-fields.yaml` for sensitive field category reference

## Outputs Produced

- Sensitive context flags added to `safety_review.json`: list of identified sensitive conditions with their output restrictions
- Internal-only designations for findings involving sensitive dimensions
- User-facing advisory on what will be handled internally vs. what is eligible for external reporting

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/safety/sensitive-context-review.md`

Loaded during the pre-analysis pass after PII scan and before field mapping begins. Sensitive context flags inform all downstream stages.

## Safety Notes

- GBV, health status, religion, and caste data are highly sensitive and MUST default to internal-only for external outputs
- Fragile or conflict-affected settings require heightened care even for non-sensitive dimensions — location data, for example, may be identifying in conflict contexts
- Specialist review must be flagged for any analysis involving GBV or protection-sensitive data

## Handoff Expectations

Sensitive context flags are stored in `safety_review.json`. The intersection reviewer reads these flags when assessing which intersectional findings are eligible for external output.

## TODO (Phase 3)

- [ ] Implement sensitive context detection from intake.json context fields and sensitive_fields.yaml
- [ ] Implement output restriction assignment: map each sensitive condition to its default output restriction
- [ ] Implement specialist review flag: add to safety_review.json when GBV, health, or protection-sensitive data is present
- [ ] Implement fragile-setting escalation: if intake indicates conflict-affected or fragile setting, escalate all location-combined findings to caution level

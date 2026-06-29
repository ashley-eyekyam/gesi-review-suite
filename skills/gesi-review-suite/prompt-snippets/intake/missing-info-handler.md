# Missing Info Handler

**Phase:** 2
**Status:** scaffolded; implementation belongs to Phase 2.
**Belongs to:** `internal-skills/gesi-orchestrator/`

## Purpose

Handle incomplete or missing information discovered during intake or early ingestion, prompting the user to provide missing context before proceeding rather than proceeding with unknown values.

## When to Activate

When a required intake field is empty after the question sequence, or when the ingest profiler identifies a file that cannot be processed without additional context (e.g., a data file with no identifiable dimension columns).

## Inputs Expected

- Intake state object with identified missing or ambiguous fields
- Missing field name and reason (required vs. optional, impact on analysis)
- Current stage context (is this during intake or during ingestion?)

## Outputs Produced

- Targeted request for the specific missing information
- Guidance on why the information is needed and what format is expected
- Updated intake state with the provided information

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/intake/missing-info-handler.md`

This snippet handles both intake-phase missing fields and post-ingestion discovery of missing context. It is selective — only used when the gap materially affects the review, not for every optional field that is blank.

## Safety Notes

- Never proceed with analysis when a required field is missing — it is better to ask than to infer
- Do not suggest answers for missing context fields — ask the user to provide the actual information

## Handoff Expectations

When the missing information is provided, the intake state is updated and the orchestrator resumes the interrupted workflow step. If the user cannot provide the missing information, the review proceeds with an explicit note that the field is unknown and analysis findings are conditioned on that limitation.

## TODO (Phase 2)

- [ ] Implement missing field detection: check intake state for required fields that are empty or null
- [ ] Implement targeted prompt generation: explain why the field is needed and what to provide
- [ ] Implement optional vs. required handling: required fields block progression; optional fields log a caveat and allow progression
- [ ] Implement post-ingestion context gap handling: when ingest profiler cannot identify dimension columns, trigger missing-info-handler with a specific prompt

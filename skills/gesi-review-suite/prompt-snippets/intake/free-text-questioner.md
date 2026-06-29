# Free Text Questioner

**Phase:** 2
**Status:** scaffolded; implementation belongs to Phase 2.
**Belongs to:** `internal-skills/gesi-orchestrator/`

## Purpose

Collect open-ended text responses during intake for context fields such as programme description, primary beneficiary group, geographic context, and any additional notes the user wants to provide.

## When to Activate

When the intake sequence reaches a question with `type: free_text` in `intake_questions.yaml`, such as "Please describe your programme briefly" or "What is the primary geographic context?"

## Inputs Expected

- Current intake progress state
- Free text question definition from `intake/intake_questions.yaml` (question text, max length hint, optional field indicator)
- Previously entered response (if editing a prior answer)

## Outputs Produced

- Open question presented to the user with guidance on expected length and content
- User-provided text response stored in intake state

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/intake/free-text-questioner.md`

Free text responses are used for context that cannot be captured by MCQ or checkbox (programme description, local terminology, specific donor requirements). The model does not validate free text beyond length — content is used as-is in the session context.

## Safety Notes

- Free text responses may inadvertently contain individual names or identifiers if the user pastes narrative text — the ingest profiler will scan these later, but the questioner should remind users to avoid including personal data in descriptive fields
- Do not extract or analyse free text content during intake — store it as provided

## Handoff Expectations

When the free text question is complete, the response is stored in the intake state object. The orchestrator uses free text responses to build the session context that is loaded at analysis stages.

## TODO (Phase 2)

- [ ] Implement free text question rendering with length guidance
- [ ] Implement response storage: add free text to intake state under the question's field name
- [ ] Implement PII reminder note for text fields where users may paste narrative
- [ ] Wire to intake_questions.yaml for question definitions and optional field handling

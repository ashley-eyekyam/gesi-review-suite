# MCQ Questioner

**Phase:** 2
**Status:** scaffolded; implementation belongs to Phase 2.
**Belongs to:** `internal-skills/gesi-orchestrator/`

## Purpose

Present multiple-choice questions one at a time to the user during structured intake, covering review purpose, audience type, output format, and sector context.

## When to Activate

When the orchestrator begins the intake sequence and needs to collect the primary use case, target audience, and output requirements from the user before file ingestion.

## Inputs Expected

- Current intake progress state (which questions have been answered)
- MCQ question list from `intake/intake_questions.yaml`
- Previous user response (if moving to the next question in sequence)

## Outputs Produced

- Single MCQ question presented to the user with labelled options (A, B, C, etc.)
- Validated user response added to intake state

## Activation / Loading Notes

The orchestrator loads this snippet by relative path from the package root:
`prompt-snippets/intake/mcq-questioner.md`

The orchestrator selects this snippet when the next intake question has `type: mcq` in `intake_questions.yaml`. Questions are presented one at a time — this snippet is loaded once per MCQ question.

## Safety Notes

- MCQ options must never include sensitive data examples
- If the user's response does not match any listed option, prompt once for clarification before accepting free text

## Handoff Expectations

When all MCQ questions are complete, the intake state object includes all answered MCQ fields. The orchestrator passes this state to the next questioner or to the file ingestion step.

## TODO (Phase 2)

- [ ] Implement MCQ question rendering with option labels
- [ ] Implement response validation: check user answer matches option label or option text
- [ ] Implement single clarification prompt for unmatched responses
- [ ] Wire to intake_questions.yaml for question list and option definitions

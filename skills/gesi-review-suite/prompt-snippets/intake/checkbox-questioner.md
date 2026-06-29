# Checkbox Questioner

**Phase:** 2
**Status:** scaffolded; implementation belongs to Phase 2.
**Belongs to:** `internal-skills/gesi-orchestrator/`

## Purpose

Present checkbox-style multiple-selection questions during intake for collecting multi-valued responses such as disaggregation dimensions the user wants included and output formats requested.

## When to Activate

When the intake sequence reaches a question with `type: checkbox` in `intake_questions.yaml`, such as "Which disaggregation dimensions do you want included?" or "Which output formats do you need?"

## Inputs Expected

- Current intake progress state
- Checkbox question definition from `intake/intake_questions.yaml` (question text, option list)
- Minimum selection count (where applicable)

## Outputs Produced

- Checkbox question presented with numbered or labelled options
- User-selected options list added to intake state

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/intake/checkbox-questioner.md`

Unlike MCQ, checkbox questions accept multiple answers. The user may select any combination of options. This snippet handles the presentation and response parsing.

## Safety Notes

- If user selects a sensitive dimension (GBV, health status, religion, caste), the snippet should note that this dimension will require specialist review handling before proceeding
- Never present sensitive dimension options without the review note

## Handoff Expectations

When the checkbox question is complete, the intake state includes the selected option list. Sensitive dimension selections are flagged in the intake state for the privacy guard stage.

## TODO (Phase 2)

- [ ] Implement checkbox question rendering with numbered options
- [ ] Implement multi-selection response parsing
- [ ] Implement sensitive dimension flag: if user selects a sensitive dimension, add it to intake_state.sensitive_dimensions_selected with a review note
- [ ] Wire to intake_questions.yaml for question list and option definitions

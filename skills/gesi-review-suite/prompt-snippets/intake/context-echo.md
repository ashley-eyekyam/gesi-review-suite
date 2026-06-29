# Context Echo

**Phase:** 2
**Status:** scaffolded; implementation belongs to Phase 2.
**Belongs to:** `internal-skills/gesi-orchestrator/`

## Purpose

Summarise and echo back the collected intake information to the user before proceeding to file ingestion, allowing the user to confirm, correct, or add to the session context.

## When to Activate

After all intake questions are answered (MCQ, checkbox, and free text), immediately before the orchestrator calls `init_workspace.py` and begins file ingestion.

## Inputs Expected

- Completed intake state object with all answered fields
- Session ID (if already assigned)

## Outputs Produced

- Structured summary of collected intake: review purpose, audience, dimensions, outputs requested, programme context, any sensitive dimensions flagged
- Confirmation prompt: "Does this look correct? Type 'yes' to proceed or describe any changes."

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/intake/context-echo.md`

The context echo is a mandatory step before workspace creation. If the user requests changes, the orchestrator returns to the relevant questioner before re-echoing.

## Safety Notes

- Echo only the collected intake information — do not include any file contents or extracted data in the echo
- Sensitive dimension flags should be echoed with a note: "These dimensions will be handled with strict privacy controls"

## Handoff Expectations

After user confirms, the orchestrator writes `intake.json` to the session workspace and proceeds to file ingestion. The context echo result (confirmed or modified) is logged in the intake state.

## TODO (Phase 2)

- [ ] Implement structured intake summary rendering from intake state
- [ ] Implement confirmation prompt and response handling
- [ ] Implement correction loop: allow user to identify which field to change without restarting all questions
- [ ] Wire context echo to `intake.json` write step before proceeding to workspace init

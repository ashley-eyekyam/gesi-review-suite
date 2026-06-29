# Handoff Contract

This contract defines the `stage_handoff.json` compatibility pointer and the canonical per-stage handoff files used by the GESI orchestrator. It maps to `schemas/stage_handoff.schema.json`.

## Storage Rules

- Write the current handoff for each stage to `handoffs/<stage>.json` (D-21).
- Keep `stage_handoff.json` at the workspace root as the latest/current compatibility pointer for older callers (D-21).
- Before replacing an existing `handoffs/<stage>.json`, archive the previous file under `handoffs/history/<stage>-<timestamp>.json` (D-24).
- Validate the handoff against `schemas/stage_handoff.schema.json` before updating either the canonical stage file or the latest pointer.
- Do not store raw personal data, direct identifiers, row-level values, or sensitive snippets in handoffs. Store paths, warnings, gaps, safety constraints, and validation outcomes instead.

## Required Fields

| Field | Required | Meaning |
| --- | --- | --- |
| `handoff_metadata.stage` | yes | Safe stage identifier used for `handoffs/<stage>.json`; only letters, numbers, `_`, and `-` are allowed. |
| `handoff_metadata.created_at` | yes | UTC creation timestamp. |
| `handoff_metadata.version` | yes | Handoff contract version. |
| `status` | yes | One of `complete`, `partial`, `blocked`, or `failed`. |
| `blocked` | yes | Boolean pause indicator. `blocked` and `failed` statuses require `blocked: true`; `complete` requires `blocked: false`. |
| `inputs_used` | yes | Structured artifact references consumed by the stage. |
| `outputs_created` | yes | Structured artifact references produced by the stage. |
| `key_findings` | yes | Evidence-grounded, non-PII findings for the next stage. |
| `warnings` | yes | Structured warnings with `code`, `severity`, and `message`. |
| `hard_stops` | yes | Structured blocking conditions with `code`, `severity`, `message`, and `next_user_action`. |
| `missing_prerequisites` | yes | Structured missing inputs, validations, or human actions with `next_user_action`. |
| `next_stage_recommendation` | yes | Exact next stage, action, and rationale. |
| `human_questions` | yes | Structured questions needing human clarification. |
| `next_stage_context` | yes | Compact context pack for the next stage (D-25). |
| `validation` | yes | Required-file, schema, and expected-artifact validation summary. |

## Status Semantics

`complete` means the producing stage has validated required files, schemas, and expected artifacts before the orchestrator advances it (D-26). For `complete`, `validation.required_files_present`, `validation.schemas_validated`, and `validation.expected_artifacts_validated` must all be `true`.

`partial` means the stage produced usable context but unresolved gaps remain. The handoff must list those gaps in `next_stage_context.unresolved_gaps` and explain whether the next stage can continue with caution.

`blocked` means safe continuation requires human action, missing prerequisites, or safety review. A blocked handoff must still be schema-valid and include hard stops, missing prerequisites, next user action, severity, allowed output modes, and human questions where needed (D-23).

`failed` means the stage could not complete because of an execution or validation failure. It follows the same blocked-shape requirements: `blocked: true`, at least one `hard_stops` entry, and at least one `missing_prerequisites` or repair action.

## `next_stage_context`

`next_stage_context` is the compact context pack the next stage may rely on. It must include:

- `paths`: safe workspace-relative paths to source, state, logs, or stage artifacts.
- `key_findings`: short, evidence-grounded findings.
- `warnings`: short warning summaries.
- `unresolved_gaps`: gaps that must not be inferred away.
- `safety_constraints`: privacy, small-cell, consent, evidence, or output restrictions.
- `allowed_output_modes`: one or more of `internal`, `client_safe`, `external`, `public`, or `none`.
- `recommendation`: exact next-stage recommendation in prose, matching `next_stage_recommendation`.

## Examples

### Complete

A complete intake handoff has `status: "complete"`, `blocked: false`, validated `intake/intake.json` and `workspace_state.json` outputs, no hard stops, and `next_stage_recommendation.action: "continue"`.

### Partial

A partial mapping handoff can set `status: "partial"` when optional fields are missing but safe internal analysis can continue. It must record unresolved gaps and use `next_stage_recommendation.action: "continue_with_caution"`.

### Blocked

A blocked privacy handoff sets `status: "blocked"`, `blocked: true`, includes one or more `hard_stops`, lists `missing_prerequisites`, states the exact `next_user_action`, and restricts `next_stage_context.allowed_output_modes` to safe modes such as `internal` or `none`.

### Failed

A failed stage handoff sets `status: "failed"`, `blocked: true`, includes the validation or execution failure as a hard stop, lists repair prerequisites, and recommends `retry`, `manual_review`, or `stop`.

## Advancement Rule

The orchestrator must not mark a producing stage complete or advance to the next stage until the candidate handoff validates against `schemas/stage_handoff.schema.json`, required files exist, referenced schemas validate, and expected artifacts validate (D-26). Invalid candidate data must not replace `handoffs/<stage>.json` and must not update `stage_handoff.json`.

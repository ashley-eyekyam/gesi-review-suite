# Routing Matrix

**Status:** Implemented in Phase 2 Plan 03.

This matrix tells the orchestrator how to choose one primary workflow from
confirmed intake answers. Routing is driven by `purpose.primary_use_case` plus
`outputs.requested_outputs` (D-14). Audience changes output modes, review
requirements, and safety filters; it does not replace the use-case/output
router (D-15).

## Primary Routing

| Intake `purpose.primary_use_case` | Workflow ID | Required outputs | Compatible output add-ons |
|---|---|---|---|
| `donor_reporting_inclusion_annex` | `donor_reporting_inclusion_annex` | `donor_inclusion_annex`, `safe_tables_annex` | `technical_annex`, `management_brief`, `dashboard_client_safe` |
| `equity_gap_review` | `equity_gap_review` | `management_brief` | `dashboard_internal_review`, `dashboard_client_safe`, `safe_tables_annex`, `technical_annex`, `client_presentation_deck` |
| `proposal_evidence_pack` | `proposal_evidence_pack` | `proposal_evidence_pack` | `client_presentation_deck`, `safe_tables_annex`, `technical_annex`, `management_brief` |
| `baseline_midline_endline_review` | `baseline_midline_endline_review` | `full_gesi_review` | `dashboard_client_safe`, `dashboard_internal_review`, `client_presentation_deck`, `management_brief`, `technical_annex`, `safe_tables_annex` |
| `data_collection_improvement_note` | `data_collection_improvement_note` | `data_collection_improvement_note` | `technical_annex`, `safe_tables_annex`, `management_brief` |
| `client_presentation_pack` | `client_presentation_pack` | `client_presentation_deck`, `dashboard_client_safe` | `management_brief`, `dashboard_internal_review`, `safe_tables_annex` |

## Stage Ordering

Every workflow starts with intake, workspace initialisation, ingestion, and
`privacy_guard`. Privacy must occur before any mapping, analysis,
interpretation, recommendation, output-builder, dashboard-builder, deck-builder,
or quality-review stage (ORCH-03). If a stage sequence is missing
`privacy_guard`, the orchestrator must treat the workflow config as invalid.

## Mixed-Purpose Reviews

Mixed-purpose sessions use one primary workflow with compatible output add-ons
(D-16). The orchestrator must not run two full workflows in one session. Use
this precedence:

1. The confirmed `purpose.primary_use_case`.
2. The output family most closely tied to the requested required output.
3. Audience and decision use only as tie-breakers.

Example: a baseline/endline review that also needs a deck remains
`baseline_midline_endline_review`; `client_presentation_deck` is an add-on that
enables the deck stage/output, not a second `client_presentation_pack` workflow.

## Confirmation Gate

Before workspace creation, the orchestrator must show the full captured intake
answer set, selected workflow ID, required outputs, add-ons, blocked outputs,
and unresolved gaps for confirmation (D-17). Workspace creation must not proceed
from an unconfirmed route.

## Audience Safety Filters

Audience filters apply after primary workflow selection (D-15). The filter
changes allowed output modes and may block individual requested outputs. It does
not block the entire workflow unless a whole-workflow hard stop is present, such
as missing source files, failed schema validation, unsafe consent state, invalid
workspace state, or missing privacy guard before analysis/output.

| Audience | Safety behaviour |
|---|---|
| Donor/funder | External-safe and donor-safe outputs only; caveats and human-review warning required. |
| Implementing organisation management | Internal-review and management-safe outputs allowed; external release still needs output QA. |
| Programme team | Internal-review outputs allowed; do not expose internal dashboard externally. |
| MEAL/MEL/MERL team | Internal-review outputs allowed; technical annexes may be used internally. |
| GESI/inclusion specialist | Specialist-review context allowed internally; external outputs still filtered. |
| Safeguarding/protection specialist | Internal specialist-review mode only for sensitive safety material; client/public decks and dashboards may be blocked. |
| Field team/partners | Partner-safe summaries allowed; internal dashboard is blocked for external-facing use. |
| Client/commissioning organisation | Client-safe dashboards and decks allowed; internal dashboard blocked. |
| Proposal/business development team | Proposal-safe and external-safe outputs allowed; unsupported impact claims remain blocked. |
| Evaluation/learning team | Evaluation-safe outputs allowed; internal dashboard only when not external-facing. |
| CSR/foundation board | Executive-safe summaries allowed; internal dashboards and technical annexes are blocked by default. |
| Public/community-facing | Public-safe generalised outputs only; internal dashboards, technical annexes, and safe tables annexes are blocked by default. |

## Output-Specific Blocks

Unsafe requested outputs are blocked individually while safe outputs continue
(D-18, D-28). A public/community-facing request for both
`dashboard_client_safe` and `dashboard_internal_review` should continue with the
client-safe dashboard and block only `dashboard_internal_review`, recording the
reason and review requirement. A hard safety prerequisite blocks the whole
workflow only when no safe internal continuation exists.

## Ambiguous Routing Fallback

If the selected use case is `other`, missing, or contradicted by outputs, ask one
clarifying question. After one failed clarification retry, record an unresolved
gap and continue only where safe. Do not infer sensitive context or invent donor
requirements to resolve ambiguity.

## Final Output Gate

The terminal instruction set may be synthesised only after:

- `quality_review` has run and passed.
- Required draft artifacts for the selected outputs exist.
- Stage handoffs are schema-valid.
- Outputs retain "Draft for human review", limitations, methods, safety notes,
  and required human/specialist review markers.

This encodes ORCH-07 without implementing Phase 7 QA internals.

# Dashboard Narrative

**Phase:** 6
**Status:** scaffolded; implementation belongs to Phase 6.
**Belongs to:** `internal-skills/gesi-dashboard-builder/`

## Purpose

Generate the narrative panel content for the standalone HTML dashboard, providing plain-language summaries of key findings and recommendations that accompany the interactive charts and tables.

## When to Activate

During dashboard state JSON construction, after equity findings and recommendations are available, when the dashboard builder assembles the narrative content blocks.

## Inputs Expected

- `interpretation.json` — key findings with safe claim text
- `recommendations.json` — priority recommendations
- `intake.json` for dashboard mode (client-safe vs. internal-review)

## Outputs Produced

- Narrative content blocks added to `dashboard_state.json` for each findings panel
- Plain-language summaries suitable for embedding in HTML

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/outputs/dashboard-narrative.md`

Narrative text is embedded in the HTML by render_dashboard_html.py after this snippet generates the content blocks.

## Safety Notes

- Client-safe mode narrative must not include internal-only findings
- Narrative text must not include any suppressed values or individual-level references

## Handoff Expectations

Narrative content blocks are part of the completed `dashboard_state.json` used by render_dashboard_html.py.

## TODO (Phase 6)

- [ ] Implement findings panel narrative generation from interpretation.json
- [ ] Implement recommendation summary narrative
- [ ] Implement mode-conditional narrative: client-safe vs. internal-review content
- [ ] Wire narrative content to dashboard_state.json structure

---
name: gesi-dashboard-builder
description: Renders the JSON source model as a standalone offline HTML dashboard.
phase: "6"
disable-model-invocation: true
user-invocable: false
---

# GESI Dashboard Builder — Internal Stage Skill

## Purpose

Generates a standalone offline HTML dashboard from the review findings, embedding all CSS and JavaScript, defaulting to client-safe mode, and never including raw personal data.

## Stage

Dashboard rendering — runs after report building, using the unified report JSON as source material.

## Inputs Expected

- `workspace/<session_id>/stage-outputs/full_review_report.json` — unified report JSON
- `intake.json` — dashboard mode: `client_safe` (default) or `internal_review` (explicit opt-in only)
- Templates from `templates/html/`

## Outputs Produced

- `workspace/<session_id>/stage-outputs/dashboard_state.json` — structured dashboard definition (charts, tables, modes, suppression labels)
- `workspace/<session_id>/outputs/<session_id>-dashboard.html` — standalone offline HTML dashboard (single file, no external CDN, client-safe mode)
- `workspace/<session_id>/outputs/<session_id>-dashboard-internal.html` — internal-review mode dashboard (separate file, generated only when explicitly requested)

## Safety Requirements

- MUST default to client-safe mode unless intake explicitly specifies `internal_review` mode
- MUST embed all CSS and JavaScript inline — no external CDN or network dependencies
- MUST NOT include any raw personal data, individual-level records, or suppressed cell values in the HTML file
- MUST apply suppression to all chart data before embedding in the HTML
- CDN URL detection is a hard stop: any match against `cdn.`, `cdnjs.`, `unpkg.`, or `jsdelivr.` patterns in the generated HTML must fail the build — do not deliver

## Implementation Workflow

When the orchestrator delegates dashboard building, execute the following deterministic workflow:

### 1. Load Report JSON

Read `workspace/<session_id>/stage-outputs/full_review_report.json`. This file must exist — the report builder stage runs first. Block if absent.

### 2. Determine Dashboard Mode

Read `intake.json` from the workspace. Default to `client_safe` mode. Only switch to `internal_review` mode when the intake explicitly specifies it (e.g., `dashboard_mode: "internal_review"`). The two modes are:

- **client_safe** (default): Only aggregated, suppression-safe, external-safe data. No internal-only findings, no raw row data, no personal identifiers. Safe for sharing with clients, donors, and external stakeholders.
- **internal_review**: Includes internal-only findings and more detailed equity gap data. Generated as a **separate file** — never overwrite the client-safe version. Marked prominently as "Internal Review Only — Not for External Distribution".

### 3. Build Dashboard State

Call `render_dashboard_html.build_dashboard_state(report_json, client_safe)` to extract aggregated, suppression-safe data from the unified report JSON. This function:

- Extracts summary statistics (total participants, dimensions reportable, findings count)
- Builds equity gap chart data (parity ratios, gap severity tiers)
- Builds completeness gauges per dimension
- Extracts safe intersection summaries
- Applies `client_safe=True` filtering: excludes any `internal-only` equity gap charts and intersection summaries
- Populates suppression labels (all five labels: privacy, small group size, internal review only, insufficient data, sensitive intersection)
- **Never** includes raw row data, individual-level records, or personal identifiers in the dashboard state

### 4. Write Dashboard State

Write the extracted dashboard state to `workspace/<session_id>/stage-outputs/dashboard_state.json`. This file provides traceability between the report JSON and the rendered dashboard.

### 5. Render Client-Safe Dashboard

Call `render_dashboard_html.render(dashboard_state, output_path)` to produce `workspace/<session_id>/outputs/<session_id>-dashboard.html`. The HTML renderer:

- Uses Jinja2 templating with `select_autoescape(["html"])` for XSS protection
- Embeds all CSS inline (custom properties from `theme-html.yaml`: `--color-primary: #0F766E`, etc.)
- Embeds the bundled chart library JavaScript inline (no CDN)
- Embeds the dashboard state as a safe JSON literal in a `<script>` block
- Renders "Draft for human review" banner prominently
- Includes methods summary, caveats, safety panel, and data limitations
- Defaults to client-safe mode with visible mode indicator

### 6. Verify CDN Compliance

Scan the generated HTML file for any CDN URL patterns (`cdn.`, `cdnjs.`, `unpkg.`, `jsdelivr.`). If any match is found, this is a **hard stop** — the dashboard must be self-contained with all assets embedded inline. Do not deliver HTML with external dependencies.

### 7. Render Internal-Review Dashboard (Conditional)

If `internal_review` mode was explicitly requested in intake:

- Generate a **separate** output file at `workspace/<session_id>/outputs/<session_id>-dashboard-internal.html`
- Build dashboard state with `client_safe=False` to include internal-only findings
- Mark prominently as "Internal Review Only — Not for External Distribution"
- Never overwrite the client-safe version

### 8. Run Output Safety Checks

Call `output_hook.py --workspace-path <workspace_path> --output-type dashboard` to run structural marker checks. The output hook verifies:

- Draft marker present in all dashboard HTML files
- No CDN URLs in generated HTML
- Embedded JSON contains no raw personal data fields
- Suppression labels are present and intact

### 9. Write Dashboard Handoff

Call `handoff_store.write_handoff("dashboard_build", result, workspace_path)` to persist the stage handoff. The handoff includes: `handoff_metadata.stage` set to `"dashboard_build"`, output file paths, dashboard mode, and any warnings.

## Loading Notes

Loaded by the orchestrator at runtime using:

```
internal-skills/gesi-dashboard-builder/SKILL.md
```

Uses `scripts/render_dashboard_html.py` to generate the HTML file from the dashboard state JSON. Brand configuration flows through `theme-html.yaml` (CSS custom properties derived from `brand.yaml`). Chart library is bundled at `templates/html/chart_lib.min.js`.

## Handoff Contract

When dashboard building completes, `handoffs/dashboard_build.json` must contain:

- `handoff_metadata.stage`: `"dashboard_build"`
- `outputs_created`: HTML file paths in workspace
- `dashboard_type`: `"standalone_html"`
- `mode`: `"client_safe"` or `"internal_review"`
- `warnings`: any suppression notes, internal-only content exclusions

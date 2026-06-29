---
id: "KB-OUT-DASHBOARD"
title: "Interactive HTML Dashboard Output Guidance"
source_name: "PRD GESI Review Suite"
source_year: ""
last_reviewed: "2026-06-25"
volatile: true
applies_to:
  dimensions: ["sex-and-gender", "age", "disability", "location"]
  outputs: ["interactive-dashboard"]
  use_cases: ["equity-gap-review", "donor-reporting", "baseline-midline-endline"]
scope: "global"
summary: "The Interactive HTML Dashboard is a standalone offline single-file HTML output for exploring disaggregated GESI findings. It uses embedded CSS and JavaScript, avoids external CDN dependencies, defaults to client-safe mode, and never includes raw personal data. Requires schema-valid dashboard state JSON before rendering. starter; source validation pending"
when_to_use: "When programme data is sufficiently complete to support interactive exploration; when stakeholders need to filter and explore findings by GESI dimension; when a standalone offline-capable visualisation is required; when the dashboard is for internal review before an external version is prepared"
how_to_use: "Generate from the dashboard state JSON (dashboard_state.schema.json); confirm client-safe mode is active before generating any external-facing version; verify that no raw personal data is embedded in the HTML file; ensure all external CDN dependencies are removed and assets are embedded; do not generate without a schema-valid JSON source model"
cautions:
  - "starter; source validation pending"
  - "Never generate without a schema-valid dashboard state (dashboard_state.schema.json)"
  - "Never generate before QA passes"
  - "Default to client_safe mode — internal_review mode must never be shared externally"
  - "Never embed raw personal data in the HTML file — all data must be aggregated and anonymised"
  - "The dashboard is a draft for human review — label must appear on the dashboard interface"
do_not_use_for:
  - "Generating without a schema-valid dashboard state"
  - "Generating before QA passes"
  - "Sharing internal_review mode dashboards externally"
  - "Embedding individual-level or identifiable data in the dashboard HTML"
related_fragments: ["KB-OUT-FULL-REVIEW", "KB-OUT-PPTX", "KB-LANG-SAFE-CLAIMS"]
status: "starter"
---

# Interactive HTML Dashboard Output Guidance

The Interactive HTML Dashboard is a standalone, offline-capable output that allows users to explore GESI findings interactively — filtering by dimension, comparing groups, and viewing disaggregated tables. It is implemented as a single self-contained HTML file with embedded CSS and JavaScript, requiring no internet connection or external dependencies to function.

The dashboard has two modes: client_safe (the default, intended for sharing with programme teams and donors) and internal_review (containing more detailed findings that may include suppressed-cell indicators and data quality flags). The client_safe mode never displays cells below the suppression threshold, never includes internal review comments, and defaults to aggregate-level visualisations. The internal_review mode is for analytical use only and must never be shared externally.

The dashboard is generated from a schema-valid dashboard state JSON, which specifies the data, dimensions, visualisation types, and mode. Generating directly from raw data is prohibited — all data must be aggregated, suppressed, and validated through the QA process before being included in the dashboard state. The finished dashboard carries the "Draft for human review" label and must be reviewed by a GESI specialist before distribution.

> **CAUTION:** This fragment is a starter. Source validation against the original standard/document is required before treating this summary as authoritative.

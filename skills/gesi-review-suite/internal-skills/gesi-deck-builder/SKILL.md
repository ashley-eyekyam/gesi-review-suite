---
name: gesi-deck-builder
description: Renders the JSON source model into a PPTX presentation deck.
phase: "6"
disable-model-invocation: true
user-invocable: false
---

# GESI Deck Builder — Internal Stage Skill

## Purpose

Builds a structured PPTX presentation from the review findings and recommendations, applying Eyekyam branding and ensuring that only external-safe findings are included in the deck output.

## Stage

Deck rendering — runs after report building, using the unified report JSON as source material.

## Inputs Expected

- `workspace/<session_id>/stage-outputs/full_review_report.json` — unified report JSON (must exist; gesi-report-builder runs first)
- `intake.json` — audience type determining deck_type: client → `client_presentation`, donor → `donor_summary_deck`, management → `management_decision_deck`
- `safety_review.json` — to confirm external-safe status of included findings
- `brand/custom-brand.yaml` — optional workspace brand override

## Outputs Produced

- `workspace/<session_id>/outputs/<deck_title>.pptx` — branded PPTX output
- `workspace/<session_id>/stage-outputs/deck_manifest.json` — structured deck definition (slide list with content source references)

## Safety Requirements

- MUST apply privacy guard pre-output pass before generating deck content
- MUST NOT include any internal-only findings or suppressed data in deck slides
- MUST include "Draft for human review" on the title slide and as a running footer on every slide
- MUST limit data tables in slides to suppressed, aggregated data only
- MUST NOT embed python-pptx chart XML objects in slides — unsafe hidden data risk; represent charts as branded tables with suppression labels applied

## Implementation Workflow

When the orchestrator delegates deck building, execute the following deterministic workflow:

### 1. Load Report JSON

Read `workspace/<session_id>/stage-outputs/full_review_report.json`. This file must exist — the report builder stage runs first and produces the unified model. Block if absent.

### 2. Determine Deck Type

Read `intake.json` from the workspace and determine `deck_type` based on audience:
- `client` → `client_presentation` (overview slides, key findings, recommendations)
- `donor` → `donor_summary_deck` (donor-focused summary, annex-style evidence)
- `management` → `management_decision_deck` (action-oriented, decision-ready slides)

The deck type controls which sections from the report JSON are included and how findings are prioritised.

### 3. Render PPTX

Call `render_pptx.render(report_json, template_path=None, output_path)` to produce `workspace/<session_id>/outputs/<deck_title>.pptx`. The PPTX renderer builds the deck programmatically from the unified report JSON using python-pptx with the following properties:

- **Slide dimensions**: 9144000 EMU width × 5143500 EMU height (widescreen 16:9)
- **Branding**: Title fill colour `#0F766E`, title text white, accent colour `#F59E0B`, fonts "Noto Sans"
- **Chart colours**: `#0F766E`, `#164E63`, `#47C4BE`, `#F59E0B`, `#4B5563`
- **Speaker notes**: Populated on every data slide with finding context, caveats, and source references
- **Draft marker**: "DRAFT FOR HUMAN REVIEW" footer on every slide in 8pt bold, colour `#0F766E`
- **Chart data**: Structured as branded tables only — python-pptx chart XML objects are never embedded (unsafe hidden data risk per PRD QA-02)

### 4. Verify Draft Marker on Every Slide

Using python-pptx, scan every slide in the generated PPTX file to confirm the draft-marker text "DRAFT FOR HUMAN REVIEW" appears in the footer area. Halt if any slide is missing the marker — do not deliver incomplete decks.

### 5. Run Output Safety Checks

Call `output_hook.py --workspace-path <workspace_path> --output-type deck` to run structural marker checks. The output hook verifies draft marker presence, suppression label integrity, and that no internal-only content leaked into the deck.

### 6. Write Deck Handoff

Call `handoff_store.write_handoff("deck_build", result, workspace_path)` to persist the stage handoff. The handoff includes: `handoff_metadata.stage` set to `"deck_build"`, output file paths, deck type, and any warnings.

## Loading Notes

Loaded by the orchestrator at runtime using:

```
internal-skills/gesi-deck-builder/SKILL.md
```

Uses `scripts/render_pptx.py` for rendering. Deck content selection is driven by `deck_type` from intake audience mapping. Brand configuration flows through `brand_loader.load_brand()`.

## Handoff Contract

When deck building completes, `handoffs/deck_build.json` must contain:

- `handoff_metadata.stage`: `"deck_build"`
- `outputs_created`: PPTX file path in workspace
- `deck_type`: `"client_presentation"`, `"donor_summary_deck"`, or `"management_decision_deck"`
- `warnings`: any suppression notes, internal-only content exclusion notes

---
name: gesi-review-suite
description: "Conduct gender equality and social inclusion reviews for development-sector projects. Use when analysing project data, reports, spreadsheets, PDFs, documents, images, or presentations for sex, gender, age, disability, location, vulnerability, equity gaps, inclusion evidence, safe reporting, donor annexes, management briefs, proposal packs, dashboards, DOCX, PDF, or PPTX outputs."
license: "Proprietary. See LICENSE.md."
compatibility: "Designed for Claude Desktop, Claude Cowork, and Claude Code with code execution and file creation enabled. Uses local filesystem, Python scripts, and bundled templates."
metadata:
  version: "1.0.0"
  owner: "Eyekyam Risk Resolutions"
  contact_primary: "ashley@eyekyam.com"
  contact_secondary: "vidya@eyekyam.com"
  language: "English"
  geography: "Global"
  safety_level: "high"
---

# GESI Review Suite

**Status: Phase 2 — Orchestration implemented. Start or resume a GESI review through the orchestrator below.**

## Overview

This is the top-level entrypoint for the GESI Review Suite. It coordinates a structured, safety-gated gender equality and social inclusion review workflow for development-sector practitioners.

**This skill is the only auto-discoverable top-level skill in this package.** Internal stage skills under `internal-skills/*/` are loaded by explicit relative file path only — they are NOT independent top-level skills and must not be invoked directly.

## Start / Resume Flow

When this skill is activated:

1. **Start or resume**: If a valid `workspace/<session_id>/workspace_state.json` exists for the requested session, resume from the recorded `current_stage`. Otherwise begin a new session.
2. **Progressive intake**: Ask one question at a time, branching adaptively. Do not show the full questionnaire. After one failed clarification retry, record unresolved gaps and continue only where safe.
3. **Full intake confirmation**: Show the complete captured answer set — project, purpose, audience, data status, safety, dimensions, indicators, outputs, branding, and review requirements — before creating the workspace.
4. **Workspace creation**: Create `workspace/<session_id>/` in the invocation directory (not inside the package). Persist `intake.json`, `workspace_state.json`, and the full skeleton: `intake/`, `inputs/`, `normalised/`, `stage-outputs/`, `outputs/`, `logs/`, `handoffs/`.
5. **Workflow route confirmation**: Confirm the selected workflow ID, required outputs, compatible add-ons, blocked outputs, and unresolved gaps before advancing.
6. **Stage delegation**: Load internal stage instructions by relative path from `internal-skills/gesi-orchestrator/SKILL.md` and delegate each stage in sequence (ORCH-04).
7. **Handoff validation**: Read and validate each stage handoff against `schemas/stage_handoff.schema.json` before advancing. Do not advance without schema-valid handoff and expected artifacts (ORCH-05).
8. **Privacy before analysis/output**: The privacy guard MUST run before mapping, analysis, interpretation, and output generation (ORCH-03). Block these stages when privacy guard artifacts are absent.
9. **Blocked-state messaging**: When blocked, state what is blocked, why, what action is needed, resume hint, and what can continue. Unsafe external/public outputs are blocked while safe internal work continues.
10. **QA before final delivery**: Synthesise final output instructions only after QA passes and required draft artifacts exist (ORCH-07).

## Loading Instructions

Use `scripts/asset_loader.py` to load the relevant stage instructions, prompt snippets, references, templates, and lookup tables for the current workflow stage.

```python
# Load asset registry and build context pack for a given stage
python scripts/asset_loader.py --stage <stage_name> --use-cases <use_case>
```

## Internal Stage Skills

Internal stage skills are located under `internal-skills/<skill-name>/` and loaded by the orchestrator at runtime using relative paths. They are instruction content, not entry points.

| Stage | Skill Path | Phase |
|-------|-----------|-------|
| Orchestration | `internal-skills/gesi-orchestrator/SKILL.md` | Phase 2 |
| Ingest and Profile | `internal-skills/gesi-ingest-profiler/SKILL.md` | Phase 3 |
| Privacy Guard | `internal-skills/gesi-privacy-guard/SKILL.md` | Phase 3 |
| Field Mapping | `internal-skills/gesi-field-mapper/SKILL.md` | Phase 3 |
| Indicator Mapping | `internal-skills/gesi-indicator-mapper/SKILL.md` | Phase 3 |
| Disaggregation Check | `internal-skills/gesi-disagg-checker/SKILL.md` | Phase 4 |
| Equity Analysis | `internal-skills/gesi-equity-analyser/SKILL.md` | Phase 4 |
| Intersection Review | `internal-skills/gesi-intersection-reviewer/SKILL.md` | Phase 4 |
| Context Interpretation | `internal-skills/gesi-context-interpreter/SKILL.md` | Phase 5 |
| Action Planning | `internal-skills/gesi-action-planner/SKILL.md` | Phase 5 |
| Report Building | `internal-skills/gesi-report-builder/SKILL.md` | Phase 6 |
| Deck Building | `internal-skills/gesi-deck-builder/SKILL.md` | Phase 6 |
| Dashboard Building | `internal-skills/gesi-dashboard-builder/SKILL.md` | Phase 6 |
| Quality Review | `internal-skills/gesi-quality-reviewer/SKILL.md` | Phase 7 |

## Safety Requirements

- The privacy guard (`internal-skills/gesi-privacy-guard/`) MUST run before analysis and again before any external output.
- All outputs must be marked "Draft for human review."
- Hard stops must block unsafe requests, PII leaks, and unsuppressed small cells.
- Human specialist review is required when sensitive or weak-evidence contexts arise.

## Package Structure

See `README.md` for install and usage instructions.
See `DISCLAIMER.md` for scope and liability notes.
See `docs/USER_GUIDE.md` for full practitioner guidance (scaffolded; available Phase 7).

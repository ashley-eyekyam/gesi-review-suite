---
name: gesi-review-suite
description: "Conduct gender equality and social inclusion reviews for development-sector projects. Use when analysing project data and documents for sex, gender, age, disability, location, vulnerability, equity gaps, inclusion evidence, and safe reporting, or producing draft GESI reports, briefs, and dashboards."
license: "Proprietary. See LICENSE.md."
compatibility: "Designed for Claude Desktop, Claude Cowork, and Claude Code with code execution and file creation enabled. Uses local filesystem, Python scripts, and bundled templates."
metadata:
  owner: "Eyekyam Risk Resolutions"
  contact_primary: "ashley@eyekyam.com"
  contact_secondary: "vidya@eyekyam.com"
  language: "English"
  geography: "Global"
  safety_level: "high"
---

# GESI Review Suite

## Before You Begin — Non-Skippable Setup

A detailed, fully pre-filled invocation prompt is the **input** to intake — never a substitute for confirming it or for creating the workspace. Even when a practitioner's first message already states the project, purpose, audience, dimensions, and outputs in full, this skill still confirms that captured intake and still creates a workspace before doing anything else. Do not read "the prompt already has everything I need" as permission to skip Step 0, the full intake confirmation, or workspace creation described in the flow below — a rich prompt speeds up intake, it does not replace it.

**Step 0, before anything else:** use your Bash or Read tool to check whether an existing `workspace/*/workspace_state.json` file is present, before assuming this is a new session. State your finding as a receipt — either the found workspace path, or an explicit "no existing session found" statement — never a bare "checked" or "done".

Claude Cowork uses the same agentic Bash/Skills execution model as Claude Code — run the scripts in this skill exactly as written; no fallback is normally needed. Only if a Bash tool call is ever unavailable, use your Write tool to write the same schema-valid JSON artifacts directly to the workspace, and flag this fallback visibly to the user.

## Overview

This is the top-level entrypoint for the GESI Review Suite. It coordinates a structured, safety-gated gender equality and social inclusion review workflow for development-sector practitioners.

**This skill is the only auto-discoverable top-level skill in this package.** Internal stage skills under `internal-skills/*/` are loaded by explicit relative file path only — they are NOT independent top-level skills and must not be invoked directly.

## Start / Resume Flow

When this skill is activated:

**Compliance-receipt convention (canonical home — the orchestrator and privacy-guard skills cite this convention by name; they do not restate it):** after performing each mandatory step below, state a one-line receipt quoting a value obtainable only by actually performing that step — the caller-supplied `session_id`, an absolute `workspace_path`, an artifact file count, or a value read back from disk. A receipt must never be a bare adjective such as "done" or "passed".

1. **Start or resume**: Having completed the Step 0 check above, if a valid `workspace/<session_id>/workspace_state.json` exists for the requested session, resume from the recorded `current_stage`. Otherwise begin a new session. Your receipt for this step is the resumed `current_stage` value read back from the state file, or an explicit "no existing session — starting new" statement.
2. **Progressive intake**: Ask one question at a time, branching adaptively. Do not show the full questionnaire. After one failed clarification retry, record unresolved gaps and continue only where safe.
3. **Full intake confirmation**: Present the complete captured answer set — project, purpose, audience, data status, safety, dimensions, indicators, outputs, branding, and review requirements — to the practitioner now and get explicit confirmation before creating the workspace. A detailed up-front prompt is the input you are confirming, not a reason to skip this step. Your receipt is the practitioner's explicit confirmation of the answer set.
4. **Workspace creation**: use your Bash tool to run `python3 hooks/init_workspace.py --session-id <slug> --workspace-root <dir> --intake-path <path>` now. This creates `workspace/<session_id>/` in the invocation directory (not inside the package) and persists `intake.json`, `workspace_state.json`, and the full skeleton: `intake/`, `inputs/`, `normalised/`, `stage-outputs/`, `outputs/`, `logs/`, `handoffs/`. Your receipt is the `session_id` and absolute `workspace_path` read back from the script's stdout JSON.
5. **Workflow route confirmation**: Confirm the selected workflow ID, required outputs, compatible add-ons, blocked outputs, and unresolved gaps before advancing.
6. **Stage delegation**: open `internal-skills/gesi-orchestrator/SKILL.md` now, then delegate each stage in sequence (ORCH-04) by loading internal stage instructions by relative path. Your receipt is confirmation that the orchestrator instructions are loaded before any stage work begins — do not proceed on the assumption that you already know its contents.
7. **Handoff validation**: read and validate each stage handoff against `schemas/stage_handoff.schema.json` before advancing. Do not advance without schema-valid handoff and expected artifacts (ORCH-05). Your receipt is the validated handoff file path plus the schema-valid result.
8. **Privacy before analysis/output**: the privacy guard MUST run before mapping, analysis, interpretation, and output generation (ORCH-03) — see `internal-skills/gesi-privacy-guard/SKILL.md` for the gate mechanics and its own receipt convention. Block these stages when privacy guard artifacts are absent.
9. **Blocked-state messaging**: When blocked, state what is blocked, why, what action is needed, resume hint, and what can continue. Unsafe external/public outputs are blocked while safe internal work continues.
10. **QA before final delivery**: synthesise final output instructions only after QA passes and required draft artifacts exist (ORCH-07). Your receipt is the QA-passed result plus confirmation that the required draft artifacts exist on disk.

## Loading Instructions

Use `scripts/asset_loader.py` to load the relevant stage instructions, prompt snippets, references, templates, and lookup tables for the current workflow stage.

```bash
# Load asset registry and build context pack for a given stage — run this now with your Bash tool
python3 scripts/asset_loader.py --stage <stage_name> --use-cases <use_case>
```

## Internal Stage Skills

Internal stage skills are located under `internal-skills/<skill-name>/` and loaded by the orchestrator at runtime using relative paths. They are instruction content, not entry points.

| Stage | Skill Path |
|-------|-----------|
| Orchestration | `internal-skills/gesi-orchestrator/SKILL.md` |
| Ingest and Profile | `internal-skills/gesi-ingest-profiler/SKILL.md` |
| Privacy Guard | `internal-skills/gesi-privacy-guard/SKILL.md` |
| Field Mapping | `internal-skills/gesi-field-mapper/SKILL.md` |
| Indicator Mapping | `internal-skills/gesi-indicator-mapper/SKILL.md` |
| Disaggregation Check | `internal-skills/gesi-disagg-checker/SKILL.md` |
| Equity Analysis | `internal-skills/gesi-equity-analyser/SKILL.md` |
| Intersection Review | `internal-skills/gesi-intersection-reviewer/SKILL.md` |
| Context Interpretation | `internal-skills/gesi-context-interpreter/SKILL.md` |
| Action Planning | `internal-skills/gesi-action-planner/SKILL.md` |
| Report Building | `internal-skills/gesi-report-builder/SKILL.md` |
| Deck Building | `internal-skills/gesi-deck-builder/SKILL.md` |
| Dashboard Building | `internal-skills/gesi-dashboard-builder/SKILL.md` |
| Quality Review | `internal-skills/gesi-quality-reviewer/SKILL.md` |

## Safety Requirements

- The privacy guard (`internal-skills/gesi-privacy-guard/`) MUST run before analysis and again before any external output.
- Draft marking is a universal rule — see `references/safe-language/global-invariants.md` (rule 1); every output must carry "Draft for human review."
- Hard stops must block unsafe requests, PII leaks, and unsuppressed small cells.
- Human specialist review is required when sensitive or weak-evidence contexts arise.

## Package Structure

See `README.md` for install and usage instructions.
See `DISCLAIMER.md` for scope and liability notes.
See `docs/USER_GUIDE.md` for full practitioner guidance.

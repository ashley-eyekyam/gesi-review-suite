# GESI Review Suite

**GESI Review Suite — structured gender equality and social inclusion reviews for development-sector projects.**

Version: 1.0.0 | Owner: Eyekyam Risk Resolutions | Status: Phase 7 Complete

---

## What This Package Does

The GESI Review Suite is a structured, safety-gated Claude Skill bundle that helps development-sector practitioners turn mixed project inputs — datasets, reports, PDFs, spreadsheets, presentations, images, and narrative evidence — into safe, rigorous, donor-ready inclusion outputs.

It supports:
- Donor reporting inclusion annexes
- Equity gap reviews for programme adaptation
- Proposal evidence and impact inclusion packs
- Baseline, midline, or endline GESI reviews
- Data collection improvement notes
- Client presentation packs

## Install and Usage

### Requirements

- Python 3.12+
- Required packages: `python-docx`, `python-pptx`, `openpyxl`, `jsonschema`, `PyYAML`, `pytest`
- See `install-check.md` for a full checklist and smoke-test instructions

### Upload to Claude Desktop

1. Zip the entire `gesi-review-suite/` folder: `zip -r gesi-review-suite.zip gesi-review-suite/`
2. In Claude Desktop, go to Settings > Skills > Upload Skill Package
3. Select `gesi-review-suite.zip`
4. The skill will appear as `gesi-review-suite` in your skill list

### Usage in Claude Code

Open `gesi-review-suite/` in Claude Code. The top-level `SKILL.md` is the entrypoint. Claude Code will load it as a skill context automatically.

### Start a Review

Once installed, start a review by saying:

> "Start a GESI review. I have [data files / reports / etc.] for [project name]."

The orchestrator guides you through progressive intake (one question at a time), confirms the full answer set, then creates a runtime workspace in your current directory.

### Resume a Review

To resume an existing session:

> "Resume my GESI review for [session-id]."

The orchestrator locates the existing workspace, validates the state, and continues from where you left off.

### Runtime Workspace Location

**Runtime workspaces are created in the directory from which you invoke the skill bundle, not inside the uploadable `gesi-review-suite/` package.** Each session creates `workspace/<session-id>/` in your current working directory with:

- `intake/intake.json` — confirmed intake answers
- `inputs/` — original source files preserved unchanged
- `normalised/` — normalised copies of source assets (separate from originals)
- `stage-outputs/` — intermediate stage outputs
- `outputs/` — final draft outputs (all marked "Draft for human review")
- `logs/` — operational logs (redacted; no raw source contents or personal data)
- `handoffs/` — per-stage handoff files with `stage_handoff.json` as the latest pointer
- `workspace_state.json` — full session state for resumability

**Never include runtime workspace data when zipping the `gesi-review-suite/` package for upload.** The `scripts/zip_package_check.py` script hard-fails (exit code 2) if session data is found inside the package.

### Blocked-State Repair

If a workspace becomes blocked (missing intake confirmation, invalid state, missing privacy guard), the orchestrator provides a structured blocked-state message with:

- What is blocked and why
- Required user action to resolve
- Safety severity level
- Resume hint for next steps
- Which outputs are still allowed

Use the repair guidance to fix the issue, then resume the session.

## Package Structure

```
gesi-review-suite/
├── SKILL.md          — top-level skill entrypoint (this is the only auto-discovered skill)
├── README.md         — this file
├── DISCLAIMER.md     — scope and liability disclaimer
├── LICENSE.md        — proprietary licence
├── VERSION           — version string
├── manifest.yaml     — package metadata
├── install-check.md  — environment requirements and smoke test
├── brand/            — Eyekyam branding assets
├── internal-skills/  — 14 internal stage skills (loaded by relative path, not auto-discovered)
├── intake/           — intake schema, questions, validation rules, and UI spec
├── hooks/            — workflow lifecycle hooks (preflight, init_workspace, handoff)
├── workspace/        — package skeleton ONLY; runtime sessions go outside this folder
├── scripts/          — Python automation scripts (handoff_store, context_store, asset_loader)
├── schemas/          — JSON Schema contracts for all data structures
├── references/       — reference fragments (standards, donor patterns, indicators, safe language)
├── prompt-snippets/  — stage-specific prompt snippets
├── templates/        — DOCX, PPTX, HTML, Markdown, XLSX output templates
├── assets/           — sample data, lookup tables, examples, checklists
├── tests/            — package tests and golden fixtures
└── docs/             — user and technical guides
```

## Safety and Privacy

- The privacy guard runs before mapping, analysis, interpretation, and outputs
- All outputs are marked "Draft for human review"
- Hard stops block unsafe requests, PII leaks, and unsuppressed small cells
- Human specialist review is required when sensitive or weak-evidence contexts arise
- Operational logs contain metadata only — no raw source file contents or personal data

## Status Note

All phases (1 through 7) are complete. The GESI Review Suite is ready for use. The test suite contains 502 passing tests.

## Contact

- Ashley: ashley@eyekyam.com
- Vidya: vidya@eyekyam.com
- Organisation: Eyekyam Risk Resolutions

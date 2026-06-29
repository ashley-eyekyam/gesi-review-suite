# Claude Code Usage Guide — GESI Review Suite

**Status:** Phase 2 implemented (orchestrator, intake, workspace, handoffs)
**Version:** 1.0.0
**Prepared by:** Eyekyam Risk Resolutions

---

## Installation

Before using the GESI Review Suite from Claude Code, install the skill bundle onto your system.

### Step 1: Extract the Bundle

Download the `gesi-review-suite.zip` file and extract it to a location on your machine:

```bash
unzip gesi-review-suite.zip -d /path/to/your/tools/
```

This creates a `gesi-review-suite/` folder containing the full skill bundle.

### Step 2: Choose Your Installation Method

**Claude Desktop** — the simplest path for most practitioners:
1. Zip the `gesi-review-suite/` folder: `zip -r gesi-review-suite.zip gesi-review-suite/`
2. Open Claude Desktop and go to **Settings → Skills → Upload Skill Package**
3. Select the `gesi-review-suite.zip` file
4. The skill appears as `gesi-review-suite` in your skill list
5. See `docs/CLAUDE_DESKTOP_UPLOAD.md` for detailed upload steps (available in Phase 7)

**Claude Code — personal installation** (available across all your projects):
```bash
cp -r gesi-review-suite/skills/gesi-review-suite/ ~/.claude/skills/gesi-review-suite/
```
Claude Code auto-discovers skills in `~/.claude/skills/` on startup.

**Claude Code — project installation** (scoped to a specific project):
```bash
cp -r gesi-review-suite/skills/gesi-review-suite/ .claude/skills/gesi-review-suite/
```
Place the bundle inside your project's `.claude/skills/` directory.

**Claude Code — using --add-dir** (point Claude Code at any location):
```bash
claude --add-dir /path/to/gesi-review-suite/
```
This tells Claude Code to include the bundle directory in its context without copying it into a skills folder. Useful for testing or when the bundle lives in a shared tools directory.

**Claude Cowork:**
Copy the `gesi-review-suite/` folder into your Cowork workspace. The top-level `SKILL.md` is the entrypoint — Cowork loads it as a skill context automatically.

### Step 3: Verify Your Environment

After installation, run the guided setup check to verify your Python environment:

```bash
python3 gesi-review-suite/scripts/setup_check.py
```

This script detects your Python version, checks for required packages, offers to install missing ones, and confirms everything is ready. See `install-check.md` for a full manual checklist.

---

This guide explains how to use the GESI Review Suite from Claude Code, including the start/resume flow, workspace management, script usage, and safety ordering.

---

## Starting a Review

From Claude Code, say:

> "Start a GESI review. I have [data files / reports] for [project name]."

The orchestrator runs progressive intake — one question at a time, branching adaptively based on your answers. After all required answers are captured, the orchestrator shows the full answer set for confirmation. Only after confirmation does it create the workspace.

## Resuming a Review

> "Resume my GESI review for [session-id]."

The orchestrator locates the existing workspace, validates `workspace_state.json`, and continues from the current stage. If the workspace state is invalid, it blocks with a repair explanation rather than overwriting.

## Runtime Workspace Location

**Runtime workspaces are created outside the uploadable `gesi-review-suite/` package.** The workspace is created at `workspace/<session-id>/` in your current working directory.

Each workspace contains:

| Directory | Purpose |
|-----------|---------|
| `intake/` | Confirmed `intake.json` with the full answer set |
| `inputs/` | Original source files preserved byte-for-byte unchanged |
| `normalised/` | Normalised copies of source assets (separate from originals) |
| `stage-outputs/` | Intermediate stage outputs (canonical directory name) |
| `outputs/` | Final draft outputs — all marked "Draft for human review" |
| `logs/` | Operational logs with redacted error text (no raw source contents) |
| `handoffs/` | Per-stage handoff files (`handoffs/<stage>.json`) |

Plus `stage_handoff.json` as the latest handoff pointer and `workspace_state.json` for full session state.

**Note on `stage-outputs/` vs `stage_outputs`:** The runtime directory is always `stage-outputs/` (hyphenated). The JSON key in `workspace_state.json` paths uses `stage_outputs` (underscore) for Python compatibility, but the value always points to the `stage-outputs/` directory.

## Blocked-State Repair

When a workspace is blocked, the orchestrator provides:

- **What is blocked** — the stage or action that cannot proceed
- **Why** — the reason (missing intake, invalid state, missing privacy guard, etc.)
- **Required action** — what you need to do to resolve it
- **Severity** — critical, high, or medium
- **Resume hint** — how to proceed after fixing
- **Outputs allowed** — which output modes are still safe

Common block reasons:
- `missing_intake_confirmation` — confirm the full intake before workspace creation
- `invalid_workspace_state` — repair `workspace_state.json` against the schema
- `missing_privacy_guard` — run the privacy guard before analysis or output
- `qa_not_passed` — run quality review before final delivery

## Privacy and Safety Ordering

The privacy guard runs before mapping, analysis, interpretation, and output generation. The orchestrator enforces this ordering — attempting to advance past these stages without privacy guard artifacts blocks with `missing_privacy_guard`.

Final delivery requires QA to pass and all required draft artifacts to exist.

## Running Scripts

```bash
# Package validation
python3 gesi-review-suite/scripts/zip_package_check.py gesi-review-suite

# Workspace creation (typically called by the orchestrator)
python3 gesi-review-suite/hooks/init_workspace.py \
  --session-id my-review \
  --workspace-root ./workspace \
  --intake-path ./confirmed-intake.json

# Handoff store operations
python3 gesi-review-suite/scripts/handoff_store.py write --workspace ./workspace/my-review --stage intake --input handoff.json
python3 gesi-review-suite/scripts/handoff_store.py read --workspace ./workspace/my-review --stage intake
python3 gesi-review-suite/scripts/handoff_store.py list --workspace ./workspace/my-review
python3 gesi-review-suite/scripts/handoff_store.py latest --workspace ./workspace/my-review

# Preflight validation
python3 gesi-review-suite/hooks/preflight.py --workspace-path ./workspace/my-review --stage mapping --require-privacy
```

## Running Scripts — Phase 6 Output Generation

Phase 6 adds the output rendering scripts. These are typically called by the output_hook but can be run manually:

```bash
# Build the report JSON source model (called before rendering)
python3 gesi-review-suite/scripts/report_json_builder.py \
  --workspace ./workspace/my-review \
  --report-type donor_annex

# Render DOCX report
python3 gesi-review-suite/scripts/render_docx.py \
  --report-json ./workspace/my-review/stage-outputs/report.json \
  --template-path ./gesi-review-suite/templates/docx/ \
  --output ./workspace/my-review/outputs/report.docx

# Render PDF report (direct ReportLab — not from DOCX)
python3 gesi-review-suite/scripts/render_pdf.py \
  --report-json ./workspace/my-review/stage-outputs/report.json \
  --output ./workspace/my-review/outputs/report.pdf

# Render Markdown report
python3 gesi-review-suite/scripts/render_markdown.py \
  --report-json ./workspace/my-review/stage-outputs/report.json \
  --output ./workspace/my-review/outputs/report.md

# Render HTML dashboard
python3 gesi-review-suite/scripts/render_dashboard_html.py \
  --report-json ./workspace/my-review/stage-outputs/report.json \
  --client-safe true \
  --output ./workspace/my-review/outputs/gesi_dashboard.html

# Render PPTX presentation
python3 gesi-review-suite/scripts/render_pptx.py \
  --deck-json ./workspace/my-review/stage-outputs/deck.json \
  --template-path ./gesi-review-suite/templates/pptx/ \
  --output ./workspace/my-review/outputs/presentation.pptx
```

## Running Tests

```bash
# All tests (500+ passing as of Phase 7)
python3 -m pytest gesi-review-suite/tests/ -v

# Single test file
python3 -m pytest gesi-review-suite/tests/test_qa_runner.py -v

# Single test by name
python3 -m pytest gesi-review-suite/tests/ -k test_identifier_leak -v

# Collect-only (no execution)
python3 -m pytest gesi-review-suite/tests/ --collect-only
```

## Phase 7: QA and Package Validation

Phase 7 adds the QA runner and enhanced package validation:

```bash
# Run QA on a workspace (all 11 checks)
python3 gesi-review-suite/scripts/qa_runner.py \
  --workspace ./workspace/my-review

# Run a single QA check
python3 gesi-review-suite/scripts/qa_runner.py \
  --workspace ./workspace/my-review \
  --check identifier_leak

# Run QA hook (writes qa_result.json, qa_summary.md, final_review_checklist.md)
python3 gesi-review-suite/hooks/qa_hook.py \
  --workspace-path ./workspace/my-review

# Enhanced package validation (Phase 7 — includes schema validation and skill loadability)
python3 gesi-review-suite/scripts/zip_package_check.py gesi-review-suite

# Exit codes: 0=pass, 1=warnings, 2=hard fail (delivery blocked or workspace data in package)
```

The QA runner performs text-extraction checks on all rendered outputs (DOCX, PDF, HTML, Markdown). Exit code 2 blocks delivery until hard failures are resolved.

The enhanced zip_package_check.py in Phase 7 additionally validates:
- All internal skill SKILL.md files are readable with required frontmatter
- All 20 JSON schemas pass Draft 2020-12 validation
- All sample data files are valid CSV/JSON
- All hook scripts are executable with argparse CLI
- manifest.yaml and the on-disk package contents are bidirectionally consistent

## Package Boundary

**Never include runtime workspace data when zipping the package.** The `gesi-review-suite/workspace/` directory contains only `.gitkeep`, `README.md`, and `workspace_schema.json`. All session data lives outside the package in your invocation directory.

All generated outputs remain drafts for human review until explicitly approved.

---
name: gesi-orchestrator
description: Manages intake, workspace creation, workflow routing, and delegation to the appropriate pipeline stage.
phase: "2"
disable-model-invocation: true
user-invocable: false
---

# GESI Orchestrator — Internal Stage Skill

Internal stage skill — loaded by the orchestrator via relative path; not a top-level skill.

## Purpose

Coordinates the end-to-end GESI review workflow: conducts structured intake, creates the session workspace, selects the workflow path, delegates to internal stage skills in sequence, enforces safety gate ordering, and synthesises final outputs.

## Stage

Orchestration layer — runs from session start to final output delivery, wrapping all other stage skills.

## Start and Resume

**Act now — this step is already performed at the entrypoint:** the top-level `SKILL.md` Start/Resume Flow makes the start-or-resume decision before this document is ever loaded — Step 0 checks for an existing `workspace/*/workspace_state.json`, and Step 1 decides between resuming and starting new. Cite the receipt that decision produced (entrypoint compliance-receipt convention, cited by name — not restated here): the resumed `current_stage` value read back from the state file, or the explicit "no existing session — starting new" statement. Do not re-make the decision when this document loads — re-deciding an already-settled session start wastes the practitioner's time and risks forking state.

**Mid-session / direct-resume exception — the only path that legitimately re-derives entrypoint state:** if this document is consulted mid-session outside the normal entrypoint-first flow (for example, a direct resume without re-reading the top-level `SKILL.md`), re-derive your position by reading `current_stage`, `completed_stages`, and `blocked_state` from `workspace/<session_id>/workspace_state.json`. If the workspace state is invalid, block with a repair explanation rather than overwriting or silently forking. Receipt: the `current_stage` value read back from the state file, or the stated repair-explanation reason.

## Progressive Intake

**Act now — this step is already performed at the entrypoint:** progressive intake runs at the top-level `SKILL.md` Start/Resume Flow Step 2, before this document is ever loaded; its outcome is the captured answer set. Cite that captured answer set as your receipt (entrypoint compliance-receipt convention, cited by name — not restated here). Do not re-ask intake questions when this document loads at Stage Delegation or on resume — ask intake questions from here only when the mid-session exception in ## Start and Resume applies AND the re-derived workspace state shows intake genuinely unfinished.

The reference prose below describes how entrypoint Step 2 behaves and governs that exception path: ask one question at a time, branching adaptively based on the practitioner's answers. This is the intake fast-path: when the practitioner's opening message already states answers to several sections, extract those candidate answers, present them back for the practitioner to confirm or correct, and only ask fresh questions for what is still missing — a rich prompt speeds up intake, it does not replace the confirmation step below (cites the entrypoint's rich-prompt rule by name; not restated here). Do not show the full questionnaire. Required answers block progression, but after one clarification retry, record unresolved gaps and continue only where safe.

Sections to cover: project, organisation, donor, sector, geography, reporting period, purpose, audience, data status, safety, sensitive data status, consent, dimensions, indicators, comparison, outputs, branding, and review requirements.

Optional document templates, donor templates, and structured intake JSON are offered after core basics. Structured intake JSON is an advanced import path only — do not present it as a normal practitioner input .

## Logo Inspection and Palette Extraction (D-10)

When a logo file path is captured during the branding intake question, the orchestrator performs model-assisted colour extraction before any renderer calls `brand_loader.load_brand()`. This workflow produces a workspace `brand/custom-brand.yaml` with confirmed palette values for the current session.

### 1. Inspect the Logo

The orchestrator instructs the host model to examine the provided logo image. The model's vision capability handles any format the host natively supports (PNG, JPG, SVG, WebP, etc.). No script-based colour extraction is used — this is a model-vision step only.

### 2. Suggest a 3-Colour Palette

The model proposes three hex values based on the dominant and complementary colours observed in the logo:
- **primary_colour**: the most prominent or brand-defining colour
- **secondary_colour**: a supporting or contrasting colour
- **accent_colour**: a highlight or detail colour

Present the suggested palette to the user as a single confirmation question with brief colour descriptions:

> primary: `#1A4C7B` — dark blue, secondary: `#F5A623` — amber, accent: `#FFFFFF` — white — confirm or adjust?

### 3. User Confirms or Adjusts

Accept confirmed hex values or user-supplied replacements in one exchange. Do not re-inspect the logo on adjustment — apply the user's corrected values directly. The user may provide any valid hex colour codes (with or without `#` prefix).

### 4. Write custom-brand.yaml

Once values are confirmed, write `workspace/<session_id>/brand/custom-brand.yaml`. Create the `brand` subdirectory if it does not exist. The file must contain exactly these six fields:

- `org_name`: from intake
- `org_short_name`: from intake
- `logo_path`: the path provided by the user during branding intake
- `primary_colour`: confirmed hex value
- `secondary_colour`: confirmed hex value
- `accent_colour`: confirmed hex value

### 5. Non-Overrideable Fields Omitted

Fonts and layout defaults come from the package `brand/brand.yaml` (per D-09). Do not write `heading_font`, `body_font`, `table_font`, `chart_style`, `page_size`, or any neutral colour values to the workspace override file. The `brand_loader.load_brand()` function merges only the six OVERRIDEABLE_FIELDS listed above.

### 6. Skip Case

If the user does not provide a logo file path during intake, no `custom-brand.yaml` is written. Eyekyam defaults apply silently with no warning to the user. This is a valid and expected workflow path — many users will use the standard Eyekyam branding.

## Full Intake Confirmation Before Workspace Creation

**Act now — this step is already performed at the entrypoint:** the top-level `SKILL.md` Start/Resume Flow Step 3 presents the complete captured answer set — project, purpose, audience, data status, safety, dimensions, indicators, outputs, branding, and review requirements — and obtains the practitioner's explicit confirmation before the workspace is created. Cite that explicit confirmation as your receipt (entrypoint compliance-receipt convention, cited by name — not restated here). Do not re-present the answer set or re-ask for confirmation when this document loads or on resume — re-litigating an already-confirmed session with the practitioner is precisely the failure mode this disclaimer prevents. The standing invariant remains in force: do not create the workspace from an unconfirmed intake.

## Workflow Route and Output Confirmation

**Act now — this step is already performed at the entrypoint:** the top-level `SKILL.md` Start/Resume Flow Step 5 confirms the workflow route — the selected workflow ID, required outputs, compatible output add-ons, any blocked outputs with reasons, and unresolved gaps — before this document is ever loaded. Cite that confirmed route as your receipt (entrypoint compliance-receipt convention, cited by name): the confirmed workflow ID plus the confirmed output set. Do not re-select the route or re-confirm the output set when this document loads.

For reference, the route derives from `purpose.primary_use_case` plus `outputs.requested_outputs` in the routing matrix. Mixed-purpose reviews use one primary workflow with compatible output add-ons, not multiple full workflows.

## Workspace Creation

**Act now — this step is already performed at the entrypoint:** the top-level `SKILL.md` Start/Resume Flow Step 4 runs `hooks/init_workspace.py` and reads back its receipt (the `session_id` and absolute `workspace_path`) before the orchestrator is reached. Cite that receipt here; do not re-run or restate the script invocation (SSOT — no duplicate CLI).

Create `workspace/<session_id>/` in the invocation directory, not inside the uploadable package. The skeleton includes: `intake/`, `inputs/`, `normalised/`, `stage-outputs/`, `outputs/`, `logs/`, `handoffs/`, and `workspace_state.json`.

Persist `intake/intake.json` from the confirmed intake. Logs contain operational information only — stage names, timestamps, paths, statuses, warnings, and redacted error messages. Do not log raw intake answers, row values, or sensitive snippets.

## Getting Input Files Into the Workspace

The orchestrator needs your source files (CSV, XLSX, DOCX, PDF, PPTX, images, JSON, Markdown, TXT) placed in the `workspace/<session_id>/inputs/` directory before ingestion stages can run. How you get them there depends on your platform:

### Claude Desktop
Share your files through the chat interface. Attach them to your message, and the orchestrator will save them into `workspace/<session_id>/inputs/`. This is the simplest path — Claude Desktop handles the file transfer for you.

### Claude Code / VS Code Extension
Place your data files into `workspace/<session_id>/inputs/` manually:
- **Drag and drop** files into the folder using your file manager.
- **Copy from terminal**: `cp /path/to/your/data.csv workspace/<session_id>/inputs/`
- **Create the directory first** if the workspace does not yet exist on resume.

### CI / Automated Mode
Pre-stage files in the `workspace/<session_id>/inputs/` directory before invoking the orchestrator. The orchestrator discovers and ingests whatever is present. Ensure the directory exists and contains all required files before the session begins.

## Stage Delegation

**Act now:** load internal stage instructions by explicit relative path from `internal-skills/<stage-skill>/SKILL.md`. Delegate each stage in the workflow sequence defined by `workflow-plans.yaml`. The orchestrator does not implement stage internals — it delegates and consumes handoffs.

**Per-stage progress note (UX-01):** at each major stage boundary, emit a one-line progress note to the practitioner before delegating — for example, "Working on D2 FGD Pack..." — naming the stage or deliverable now in progress. This note rides the entrypoint's compliance-receipt convention (cited by name, not restated): one progress line plus one gate receipt per stage boundary is enough; do not emit a note per internal action.

## Handoff Validation Before Advancement

**Act now:** before advancing to the next stage, use your Read tool to load the candidate handoff from `handoffs/<stage>.json` and validate it against `schemas/stage_handoff.schema.json`. Check that required files exist, schemas validate, and expected artifacts are present. Do not mark a stage complete or advance state until validation passes (ORCH-05). Receipt (entrypoint compliance-receipt convention, cited by name): the validated handoff file path plus the schema-valid result read back from the check.

Invalid candidate data must not replace `handoffs/<stage>.json` and must not update the `stage_handoff.json` compatibility pointer.

## Blocked States

**Act now:** when the orchestrator cannot proceed safely, state the blocked-state message directly to the user — do not proceed silently, and do not substitute a narrative summary for the fields below. Every blocked-state message must be direct and procedural and include:

- **What is blocked**: the stage or output that cannot proceed.
- **Reason**: a stable reason ID (e.g. `missing_intake_confirmation`, `invalid_workspace_state`, `missing_source_files`, `failed_schema_validation`, `missing_privacy_guard`, `unsafe_external_output`, `required_human_answer_missing`, `hard_stop_present`, `qa_not_passed`).
- **Required action**: what the user must do to unblock.
- **Severity**: low, medium, high, or critical.
- **Resume hint**: how to retry or repair.
- **What can continue**: which outputs or internal work remains allowed.

Receipt (entrypoint compliance-receipt convention, cited by name): the reason ID plus the "what can continue" list actually stated to the user.

## Output-Specific Safety Blocks

**Act now:** if requested outputs are unsafe for the chosen audience, block only the unsafe outputs with reasons and required review — safe outputs continue unless a whole-workflow hard stop applies (preserve this safe-partial-continue branch; do not escalate a single unsafe output into a full-workflow block). Whole-workflow hard stops include: core safety violations, missing source files, invalid workspace state, missing intake confirmation, failed schema validation, and missing privacy guard before analysis or output.

## Privacy Before Analysis and Output

**Act now:** confirm the privacy guard (`internal-skills/gesi-privacy-guard/`) has run and written its artifacts before advancing to mapping, analysis, interpretation, or output generation — do not run or restate the `safety_hook.py` invocation here; open `internal-skills/gesi-privacy-guard/SKILL.md` for the gate mechanics and its own receipt convention (Tier-3 canonical home; cite, do not duplicate). The orchestrator must not advance to these stages when privacy guard artifacts are absent (ORCH-03). The privacy guard re-checks before any external output. Receipt: the privacy-guard artifact-presence result cited from that skill's own receipt convention, never a narrative summary here.

## QA Before Final Delivery

**Act now:** synthesise the terminal instruction set only after (ORCH-07):

- `quality_review` has run and passed.
- Required draft artifacts for the selected outputs exist.
- Stage handoffs are schema-valid.
- Outputs retain "Draft for human review", limitations, methods, safety notes, and required human/specialist review markers.

Receipt (entrypoint compliance-receipt convention, cited by name): the QA-passed result plus confirmation that the required draft artifacts exist on disk.

**In-chat review before write (UX-01):** during a multi-deliverable run, present each generated deliverable in-chat for the practitioner to review before it is written to `workspace/<session_id>/outputs/`. This is an output-ordering gate only — it does not relax the QA-passed precondition above, and every deliverable still carries "Draft for human review" once written.

## Inputs Expected

- User-provided project description, purpose, and audience (from intake)
- Uploaded or pasted input files: CSV, XLSX, DOCX, PDF, PPTX, images, JSON, Markdown, TXT
- Optional: structured intake JSON (advanced import only), document template, donor template
- Optional: previous workspace for session resumption

## Outputs Produced

**Review-before-write (UX-01):** each deliverable below is presented in-chat for practitioner review before being written to disk (see QA Before Final Delivery); "Draft for human review" marking is applied once written, and this ordering never bypasses the QA-passed precondition.

- Session workspace at `workspace/<session_id>/`
- Completed `intake.json` persisted to workspace
- `handoffs/<stage>.json` updated at each stage boundary
- `stage_handoff.json` compatibility pointer updated after validation
- Delegated outputs from each internal stage (passed by relative reference)
- Final synthesis: report JSON, rendered documents, dashboard, deck, QA result

## Safety Requirements

- MUST invoke `gesi-privacy-guard` before analysis begins and again before any output is produced
- MUST NOT proceed past intake if `safety_status` is `blocked`
- MUST surface human review warnings at final output regardless of output type
- MUST fail-safe: if any stage produces a `hard_stops` entry, halt and explain before continuing
- MUST NOT infer sensitive attributes from names, photos, or location clues

## Loading Notes

The top-level `gesi-review-suite/SKILL.md` loads this file by constructing the path at runtime:

```
internal-skills/gesi-orchestrator/SKILL.md
```

The orchestrator is NOT registered as an auto-discovered entrypoint. It is invoked as an instruction document read into the model context by the top-level skill's `asset_loader.py` call.

## Handoff Contract

See `internal-skills/gesi-orchestrator/handoff-contract.md` for the full handoff contract, storage rules, status semantics, and advancement rules.

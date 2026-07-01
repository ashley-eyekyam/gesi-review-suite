---
name: gesi-quality-reviewer
description: Validates rendered outputs for identifier leaks, suppression compliance, claim support, calculation consistency, and required markers before delivery.
phase: "7"
disable-model-invocation: true
user-invocable: false
---

# GESI Quality Reviewer — Internal Stage Skill

Internal stage skill — loaded by the orchestrator via relative path; not a top-level skill.

## Purpose

This skill executes the final quality gate before any output is delivered. It dispatches `qa_runner.py` for automated checks and presents results in a structured conversational format. It never delivers outputs if any hard fail is present. The gate is the last line of defence before files leave the controlled workspace.

When a session passes QA, outputs are cleared for human review. When a session fails QA, no output may be distributed until the failures are resolved and QA is re-run using the same workspace.

## Stage

Final quality gate — runs after all outputs are generated (`workspace/<session_id>/outputs/`), immediately before delivery to the user. Called once per session by the orchestrator.

## When to Activate

Activate after the output stage handoff (`handoffs/output.json`) exists and all requested output files are present in `workspace/<session_id>/outputs/`. Activate only once per session per the stage ordering in the orchestrator.

## Check Dispatch

The skill dispatches checks by calling `qa_runner.run_qa(workspace_path)`, which runs 11 checks across two severity levels. The skill presents the results — it does not perform the checks itself.

**Hard-fail checks** — any single failure blocks delivery (exit code 2):

| Check name | Description |
|---|---|
| `identifier_leak` | No email, phone, GPS coordinate, or name patterns found in any output file |
| `unsuppressed_small_cell` | No count below the suppression threshold visible in any output |
| `unsupported_strong_claim` | No strong causal or overclaiming language unsupported by findings |
| `missing_denominator` | All percentage and ratio figures are accompanied by a denominator qualifier |
| `recoverable_suppression` | No suppressed cell is recoverable by subtraction from published totals |
| `external_internal_field` | No internal-only field values appear in client-safe outputs |
| `missing_human_review_warning` | Every output file carries the "Draft for human review" marker |

**Soft-fail checks** — warnings only (exit code 1, delivery permitted after acknowledgement):

| Check name | Description |
|---|---|
| `weak_evidence_claim` | No claims with insufficient evidence basis |
| `missing_specialist_note` | Sensitive or intersectional findings include a specialist review note |
| `incomplete_completeness` | Disaggregation completeness score meets the minimum threshold |
| `caveat_gap` | Key analytical findings include caveat or limitation language |

## Hard Fail Handling

When `qa_result.json` shows `overall_status` = `"hard_fail"`:

Deliver the following conversational output exactly:

**Delivery is blocked.** QA found [N] hard failure(s) that must be resolved before any output can be distributed.

**Hard failures:**
1. `[check_name]` — [filename]: [detail]
2. [...]

**Required action:** [specific resolution step per failure type — one bullet per failure]

These failures prevent external distribution. Do not share any outputs until all hard failures are resolved and QA is re-run.

**Rules:**
- Check names always appear in backtick code spans
- The bold "Delivery is blocked" sentence comes first
- No matched PII strings are revealed — only category counts
- The skill does not bypass or override the hard fail decision

## Soft Fail Handling

When `overall_status` = `"soft_fail"` (no hard fails, one or more soft fails):

Deliver the following conversational output exactly:

QA passed with [N] warning(s). Review warnings before distributing outputs.

**Warnings:**
1. `[check_name]` — [filename]: [detail]
2. [...]

**Next step:** Review each warning, acknowledge the limitations in your output, then complete the sign-off checklist.

**Rules:**
- Check names always appear in backtick code spans
- "Next step:" is always the last line

## Clean Pass

When `overall_status` = `"pass"` and `delivery_blocked` = `False`:

Deliver the following conversational output exactly:

QA complete. All [N] checks passed.

**Outputs cleared for human review:**
- [filename 1]
- [filename 2]

**Next step:** Review the final checklist (`workspace/qa/final_review_checklist.md`) and sign off before distributing outputs to external audiences.

**Rules:**
- "Next step:" is always the last line

## Delivery Blocking Rules

Delivery is blocked on any non-empty `hard_fails` list in `qa_result.json`. The `qa_hook.py` script enforces this programmatically with exit code 2. The skill must not bypass, override, or soften this decision. When `delivery_blocked` is `True`, the conversational output must clearly state that distribution is prevented.

## Human Review Requirement

Draft marking is a universal rule — see `../../references/safe-language/global-invariants.md` (rule 1); this QA gate enforces that every output carries **"Draft for human review"** regardless of QA pass status. QA pass authorises human review — it does not constitute final approval or distribution clearance. Before any output is shared with an audience, the reviewer must complete and sign the `final_review_checklist.md`. Specialist review is required when sensitive categories, intersectional findings, or weak-evidence contexts are present.

## Handoff Contract

When QA completes, `handoffs/qa.json` must be written via `handoff_store.write_handoff("qa", ...)` with:

- `handoff_metadata.stage`: `"qa"`
- `handoff_metadata.session_id`: the workspace directory name
- `overall_status`: `"pass"` | `"soft_fail"` | `"hard_fail"`
- `delivery_blocked`: `true` if any hard fails are present, `false` otherwise
- `hard_fails`: list of hard-fail result objects (empty if none)
- `soft_fails`: list of soft-fail result objects (empty if none)
- `scores`: per-dimension scores object from `compute_scores()`
- `qa_result_path`: path to `workspace/qa/qa_result.json`

The skill does not write output files directly. The `qa_hook.py` script handles file I/O (writing `qa_result.json`, `qa_summary.md`, and `final_review_checklist.md` to `workspace/qa/`).
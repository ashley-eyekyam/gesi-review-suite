---
name: gesi-privacy-guard
description: Scans for PII and consent issues, enforces suppression rules, and gates all downstream analysis stages.
phase: "3"
disable-model-invocation: true
user-invocable: false
---

# GESI Privacy Guard — Internal Stage Skill

Internal stage skill — loaded by the orchestrator via relative path; not a top-level skill.

## Purpose

Applies privacy and data safety checks before analysis begins and again before any output is produced: detects PII in column names and cell values, checks consent documentation, flags sensitive field categories, enforces small-cell suppression policy, checks complementary suppression risk, assigns four-status output verdicts per SAFE-09, and issues hard stops for unsafe external outputs. Produces the five SAFE-04 privacy artifacts and writes blocked or caution handoffs for the orchestrator.

## Stage

Safety gate — runs in two mandatory passes:

1. **Pre-analysis pass** (`safety_hook.py --pass pre_analysis`): Runs after ingestion and before field mapping or analysis. Scans all ingested CSV files for PII patterns and sensitive fields, checks consent evidence, and writes the five SAFE-04 artifacts: `safety_review.json`, `pii_scan_report.json`, `suppression_policy.json`, `restricted_fields.json`, `safe_output_rules.json`. Exits 2 if `review_status` is `blocked`.

2. **Pre-output pass** (`safety_hook.py --pass pre_output`): Runs before any rendered output (DOCX, PDF, PPTX, HTML dashboard, annex, safe table, suppression log, claim bank, action matrix) is delivered. Re-scans data using the same `scan_file()` / `scan_dataframe()` API with `output_mode="pre_output"`, loads suppression policy and safe output rules, checks for unsuppressed small cells, recoverable suppressed values, and internal-only fields in final outputs. Exits 2 if any output verdict is `blocked`.

**An in-context or narrative privacy check does NOT satisfy ORCH-03 — only the five on-disk JSON artifacts above do.** Reasoning through "privacy looks fine" or stating "no PII found" from model judgement alone, without having actually run `safety_hook.py` and having the five artifacts present on disk, is not compliance — it is a fake pass, and a fake pass is worse than an honest skip because it launders an unsafe run as safe.

## Inputs Expected

- `file_manifest.json` from ingest stage
- Data profiles from ingest stage
- `intake.json` (provides consent information, audience type, and sensitivity context)
- `assets/lookup-tables/sensitive-fields.yaml` — PII column patterns and sensitive field categories
- For pre-output pass: `suppression_policy.json`, `safe_output_rules.json`, `restricted_fields.json`, suppression logs, protected table metadata, draft output paths

## Outputs Produced

All outputs are written to `workspace/<session_id>/`:

- **Five SAFE-04 artifacts:**
  - `safety_review.json` — Aggregate review status, PII findings, sensitive fields, restricted fields, field output statuses, output verdicts, hard stops, specialist review flags, consent status
  - `pii_scan_report.json` — Per-file PII scan results with findings and review status
  - `suppression_policy.json` — Small-cell suppression threshold, marker, complementary suppression toggle
  - `restricted_fields.json` — Restricted field entries with category, default output, and specialist review flags
  - `safe_output_rules.json` — Safe output configuration including suppression policy, restricted field list, blocked outputs, and field output statuses

- **Handoffs:** `handoffs/privacy_guard.json` (pre-analysis) and `handoffs/privacy_guard_pre_output.json` (pre-output) with blocked/caution state, hard stops, and next-stage recommendations

- **Stage handoff update:** `stage_handoff.json` latest pointer is updated to reflect privacy guard completion

## Safety Requirements

- **MUST hard stop (exit 2)** if: any direct individual identifiers (name, phone, GPS, unique ID) appear in data intended for external output per D-07
- **MUST hard stop** if: inference-request column names or prompts attempt to derive sensitive attributes from names, photos, appearance, addresses, or location clues per D-12
- **MUST hard stop** if: identifiable stories lack consent evidence and external output is requested per D-10
- **MUST suppress** any group with n < 5 in external outputs (configurable threshold via `suppression_policy.json`, default 5 per D-04)
- **MUST check complementary suppression**: if suppressing one cell allows reverse-calculation of another suppressed cell, suppress additional cells per D-03
- **MUST flag** `gbv_survivor`, `hiv_status`, `religion`, `caste`, `tribe` as internal-only by default — these MUST NOT appear in external outputs without specialist review confirmation per D-08
- **MUST flag** `disability`, `migration_status`, `ethnicity`, `household_income` as aggregated-only by default per D-08
- **MUST assign** one of four output statuses per field: `client-safe`, `external-safe`, `internal-review`, `blocked` per D-09
- **MUST require** specialist review for the SAFE-08 trigger set: GBV, child protection, health status, weak disability findings, caste, tribe, ethnicity, religion, minority status, migration, displacement, resource allocation, small communities, public sensitive-output risks per D-13
- **MUST NOT** proceed to analysis if `review_status` is `blocked` — return explanation and guidance to user per SAFE-02
- **MUST NOT** treat an in-context or narrative privacy check as satisfying ORCH-03 — only the five on-disk JSON artifacts written by `safety_hook.py` do; a narrative-only "privacy checked" or "PASSED" claim is not compliance (fake-compliance on this gate is the highest-stakes failure mode — it is worse than an honest skip because it launders an unsafe run as safe)
- **MUST** follow the five universal safety rules (draft marking "Draft for human review", UK English, no inference of sensitive attributes, non-stigmatising language, suppression before output) on every user-facing safety note and output — see `../../references/safe-language/global-invariants.md` (rules 1-5); this stage's sensitive-attribute hard stop (per D-12 above) and suppression enforcement (per D-03/D-04 above) remain in force.

## Refusal and Redirection

When the privacy guard blocks processing, it must:

1. State **what is blocked** (specific file, field, or output)
2. State **why** (specific safety rule violated)
3. Provide **required user action** to resolve the block
4. Offer **alternative paths** (e.g., remove the column and re-upload, produce an internal-only output instead)
5. Use **non-stigmatising, constructive language** — never blame the user for having sensitive data

See `refusal-and-redirection.md` for refusal templates and `safety-rules.md` for the complete rule set.

## Loading Notes

The orchestrator calls this skill at two defined checkpoints: after ingestion (pre-analysis pass) and before output generation (pre-output pass). The `safety_hook.py` hook handles both passes via `--pass pre_analysis` and `--pass pre_output` CLI arguments.

**Act now, at each checkpoint — both `--workspace-path` and `--pass` are required arguments:**

- After ingestion, before field mapping or analysis: use your Bash tool to run `python3 hooks/safety_hook.py --workspace-path <ws> --pass pre_analysis [--intake-context <path>]` now.
- Before any rendered output is produced: use your Bash tool to run `python3 hooks/safety_hook.py --workspace-path <ws> --pass pre_output` now.

**Read back, then report — never a bare adjective.** After each Bash call, read back `review_status` from `safety_review.json` (and `pii_scan_report.json`) — one of `clear`, `caution`, or `blocked`. This follows the entrypoint compliance-receipt convention (see `SKILL.md` Start/Resume Flow — cited here by name, not restated). Your receipt must cite all five absolute artifact paths plus the read-back `review_status` value, for example: "wrote `workspace/<session_id>/safety_review.json`, `pii_scan_report.json`, `suppression_policy.json`, `restricted_fields.json`, `safe_output_rules.json`; read back `review_status` = `clear`." A receipt of "PASSED", "done", or "privacy checked" alone is never acceptable — see the artifacts-only truth clause under `## Stage` above.

`safety_hook.py` exits 2 when `review_status` is `blocked` — a hard stop; do not proceed. If the ENF-05 Write-tool fallback is ever used in place of the Bash call, it must write the same schema-valid JSON to the same five artifact paths, and the receipt requirement above still applies unchanged.

## Handoff Contract

When privacy guard stage completes, `handoffs/privacy_guard.json` (or `handoffs/privacy_guard_pre_output.json`) must contain the full stage handoff payload per `stage_handoff.schema.json`:

- `handoff_metadata.stage`: `"privacy_guard"` or `"privacy_guard_pre_output"`
- `status`: one of `complete`, `partial`, `blocked`, `failed`
- `blocked`: boolean — whether the orchestrator must pause
- `hard_stops`: list of blocking conditions with `code`, `severity`, `message`, `next_user_action`, `blocks`
- `missing_prerequisites`: list of conditions to resolve before safe continuation
- `next_stage_recommendation`: stage, action (continue/block/manual_review), rationale
- `next_stage_context.safety_constraints`: list of enforced safety rules
- `next_stage_context.allowed_output_modes`: list of allowed output modes per SAFE-09

## Key Algorithms and Rules

PII detection runs via `pii_scan.py` and consent checking via `consent_checker.py`; output-status assignment and sensitivity categorisation follow the canonical rule set. See `safety-rules.md` for the complete definitions (output statuses, sensitivity categories, consent and suppression rules). Stage-specific safety MUST-statements remain in `## Safety Requirements` above.

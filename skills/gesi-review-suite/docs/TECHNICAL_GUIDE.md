# GESI Review Suite — Technical Guide

**Version:** 1.0.0
**Prepared by:** Eyekyam Risk Resolutions
**Audience:** developer
**Diataxis type:** reference

---

This reference covers the complete architecture, all scripts, all schemas, and all hooks for developers extending or debugging the GESI Review Suite bundle. It is a technical reference — the primary audience is a developer who needs to understand the pipeline, add a new stage, or debug a failure in an existing stage.

---

## Architecture

### Stage Pipeline

The suite implements a 15-stage, hook-mediated state machine. Each stage is coordinated by an internal skill that loads its instructions by relative path from `internal-skills/<stage>/SKILL.md`. Hook scripts mediate between stages, validate preconditions, write handoff JSON, and enforce ordering constraints. The pipeline runs sequentially — no stage begins until the previous stage has written a valid handoff.

The stage sequence is:

1. **ORCHESTRATOR** — coordinates the full pipeline via `internal-skills/gesi-orchestrator/SKILL.md`
2. **INTAKE** — progressive questionnaire, confirmation, workspace creation
3. **INGEST** — file reading, profiling, normalisation
4. **PRIVACY GUARD** — PII scan, suppression policy, consent check
5. **FIELD MAPPING** — field-to-dimension mapping confirmation
6. **INDICATOR MAPPING** — indicator selection and data mapping
7. **DISAGGREGATION CHECK** — completeness profiling across dimensions
8. **EQUITY ANALYSIS** — group counts, parity ratios, gap classification
9. **INTERSECTION REVIEW** — sensitive intersection detection
10. **INTERPRETATION** — claim checking, finding building, visibility filtering
11. **RECOMMENDATIONS** — recommendation generation with priority ranking
12. **OUTPUT GENERATION** — DOCX, PDF, Markdown, HTML dashboard, PPTX render
13. **QA** — quality assurance scan of all outputs
14. **FINAL REVIEW** — human sign-off and delivery preparation
15. **QUALITY REVIEWER** — gate-keeping skill that blocks or clears delivery

### Directory Layout

```
gesi-review-suite/
├── SKILL.md               — top-level entrypoint (auto-discovered by Claude)
├── README.md
├── manifest.yaml          — package bill of materials
├── VERSION               — semantic version string
├── brand/                — Eyekyam brand YAML and logo
├── internal-skills/      — 14 internal stage skills (loaded by relative path)
│   ├── gesi-orchestrator/
│   ├── gesi-intake/
│   ├── gesi-ingest-profiler/
│   ├── gesi-privacy-guard/
│   ├── gesi-field-mapper/
│   ├── gesi-indicator-mapper/
│   ├── gesi-disagg-checker/
│   ├── gesi-equity-analyser/
│   ├── gesi-intersection-reviewer/
│   ├── gesi-context-interpreter/
│   ├── gesi-action-planner/
│   ├── gesi-report-builder/
│   ├── gesi-dashboard-builder/
│   ├── gesi-deck-builder/
│   └── gesiquality-reviewer/
├── hooks/                — workflow lifecycle hook scripts
├── scripts/              — Python automation scripts
├── schemas/              — JSON Schema contracts (20 schemas)
├── references/           — reference fragments, lookup tables, safe language
├── prompt-snippets/      — stage-specific prompt fragments
├── templates/            — DOCX, PPTX, HTML, Markdown, XLSX output templates
├── assets/               — sample data, lookup tables, checklists
│   └── sample-data/      — sector-agnostic-demo.csv, small-cell-demo.csv, etc.
├── tests/                — pytest test suite and golden fixtures
└── docs/                — user and technical guides
```

### Workspace Directory Structure

Runtime workspaces are created **outside** the package at `workspace/<session-id>/` in the invocation directory. The package's own `workspace/` directory contains only skeleton files and must never hold session data.

```
workspace/<session-id>/
├── intake/                    — confirmed intake.json
├── inputs/                    — original source files preserved byte-for-byte
├── normalised/               — normalised copies of source assets
├── stage-outputs/            — per-stage JSON outputs
├── outputs/                   — final draft outputs (DOCX, PDF, MD, HTML, PPTX)
├── qa/                        — QA results (qa_result.json, qa_summary.md)
├── logs/                      — operational logs (redacted)
├── handoffs/                  — per-stage handoff JSON files
│   └── <stage>.json
└── stage_handoff.json          — latest handoff pointer
```

---

## Stage Pipeline

| Stage | Skill | Hook | Key Scripts |
|-------|-------|------|-------------|
| Orchestrator | gesi-orchestrator | — | asset_loader.py |
| Intake | gesi-intake | init_workspace.py | — |
| Ingest | gesi-ingest-profiler | ingest_hook.py | ingest_files.py, data_profile.py, extract_docx.py, extract_pdf.py, extract_pptx.py, extract_xlsx.py, table_normaliser.py |
| Privacy Guard | gesi-privacy-guard | safety_hook.py | pii_scan.py, small_cell_suppression.py, complementary_suppression.py, consent_checker.py |
| Field Mapping | gesi-field-mapper | mapping_hook.py | field_mapper.py, missingness_profile.py |
| Indicator Mapping | gesi-indicator-mapper | — | indicator_mapper.py, data_profile.py |
| Disaggregation Check | gesi-disagg-checker | — | disagg_completeness.py, group_counts.py |
| Equity Analysis | gesi-equity-analyser | analysis_hook.py | group_counts.py, equity_gap.py |
| Intersection Review | gesi-intersection-reviewer | — | intersectional_table.py, complementary_suppression.py |
| Interpretation | gesi-context-interpreter | interpretation_hook.py | narrative_claim_checker.py, finding_builder.py |
| Recommendations | gesi-action-planner | — | recommendation_builder.py |
| Output Generation | gesi-report-builder, gesi-dashboard-builder, gesi-deck-builder | output_hook.py | render_docx.py, render_pdf.py, render_markdown.py, render_dashboard_html.py, render_pptx.py, report_json_builder.py |
| QA | gesi-quality-reviewer | qa_hook.py | qa_runner.py |
| Final Review | gesi-quality-reviewer | — | — |

---

## Script Catalog

All scripts in `scripts/` are listed below. Phase column indicates when the script was introduced.

| Script | Purpose | Key Function(s) | Phase |
|--------|---------|-----------------|-------|
| asset_loader.py | Load skill assets, context packs, workflow plans | load_registry(), load_workflow_plans(), get_context_pack(use_case, stage) | 1 |
| brand_loader.py | Load and validate Eyekyam brand configuration | load_brand(workspace_path) | 1 |
| complementary_suppression.py | Apply complementary suppression and check disclosure risk | apply_complementary_suppression(df, suppression_log), check_disclosure_risk(df, suppression_log) | 3 |
| consent_checker.py | Verify consent coverage for sensitive categories | check_consent(intake_context, pii_scan_result, workspace_path) | 2 |
| context_store.py | Persist and retrieve session context and operational logs | load_context(workspace_path), save_context(data, workspace_path), append_operational_log(workspace_path, entry) | 2 |
| create_starters.py | Generate binary starter templates (DOCX, PPTX, XLSX) | create_starter_docx(path, template_name, phase), create_starter_pptx(path, template_name, phase), create_starter_xlsx(path, template_name, phase) | 1 |
| data_profile.py | Profile a DataFrame for data types, missingness, cardinality | profile_dataframe(df), profile_from_file(source_path) | 3 |
| disagg_completeness.py | Check disaggregation completeness across dimensions | check_completeness(df, dimensions) | 4 |
| equity_gap.py | Calculate parity ratios and classify gap severity | calculate_parity_ratio(group_count, baseline_count, total_count), classify_gap_severity(parity_ratio, is_suppressed, threshold), calculate_equity_gaps(counts, baseline_group) | 4 |
| extract_docx.py | Extract text and tables from DOCX files | extract(source_path) | 3 |
| extract_image_manifest.py | Extract and manifest images from evidence directory | extract(source_path), extract_batch(workspace_path) | 3 |
| extract_pdf.py | Extract text from PDF files | extract(source_path) | 3 |
| extract_pptx.py | Extract text and table data from PPTX files | extract(source_path) | 3 |
| extract_xlsx.py | Extract data from XLSX files | extract(source_path) | 3 |
| field_mapper.py | Map source data fields to GESI dimension fields | map_fields(df_columns, lookup_path), apply_mapping(df, field_mapping) | 3 |
| finding_builder.py | Build structured findings from analysis results | derive_evidence_strength(group_count, completeness_score, parity_ratio), build_skeleton_narrative(finding), attach_data_caveats(finding, intake), cap_visibility(finding_visibility, field_status), build_finding_shells(disagg_review, equity_analysis, intersection_review, intake, restricted_fields) | 5 |
| group_counts.py | Compute group counts and cross-tabulations | count_groups(df, dimensions, output_col), count_cross_tab(df, row_dimension, col_dimension, output_col) | 4 |
| handoff_store.py | Read, write, list, and validate stage handoffs | validate_handoff(data), write_handoff(stage, data, workspace_path), read_handoff(stage, workspace_path), list_handoffs(workspace_path), latest_handoff(workspace_path) | 2 |
| indicator_mapper.py | Map source fields to GESI indicators via lookup | map_indicators(fields, lookup_path), build_indicator_plan(indicator_mapping, data_profile) | 3 |
| ingest_files.py | Ingest a batch of source files into the workspace | ingest_file(source_path, workspace_path, source_type, paste_index), ingest_batch(source_paths, workspace_path) | 2 |
| intersectional_table.py | Detect sensitive intersections and build intersection tables | detect_sensitive_combinations(dimensions, yaml_path), build_intersection_table(df, dimensions, threshold) | 4 |
| missingness_profile.py | Profile missing values across dimensions | profile_missingness(df) | 3 |
| narrative_claim_checker.py | Check narrative claims against evidence strength | check_claim(claim_text, evidence_refs, skeleton_data), check_claims_batch(claims, evidence_refs, skeleton_data_list) | 5 |
| pii_scan.py | Scan files and DataFrames for personal identifiers | scan_file(path, workspace_path, output_mode), scan_dataframe(df, workspace_path, output_mode) | 3 |
| qa_runner.py | Run full QA suite on workspace outputs | extract_text(file_path), get_output_files(workspace_path), check_identifier_leak(workspace_path), check_unsuppressed_small_cell(workspace_path), check_unsupported_strong_claim(workspace_path), check_missing_denominator(workspace_path), check_recoverable_suppression(workspace_path), check_external_internal_field(workspace_path), check_missing_human_review_warning(workspace_path), check_weak_evidence_claim(workspace_path), check_missing_specialist_note(workspace_path), check_incomplete_completeness(workspace_path), check_caveat_gap(workspace_path), compute_scores(results), run_single_check(check_name, workspace_path), run_qa(workspace_path) | 7 |
| recommendation_builder.py | Generate prioritised recommendations from findings | match_recommendation_type(finding), derive_urgency(severity), build_evidence_basis(finding), build_data_collection_recommendation(finding), build_recommendations(findings, context), prioritise_recommendations(recommendations) | 5 |
| render_dashboard_html.py | Render standalone HTML dashboard from report JSON | build_dashboard_state(report_json, client_safe), render(dashboard_state, output_path) | 6 |
| render_docx.py | Render DOCX report from report JSON | render(report_json, template_path, output_path) | 6 |
| render_markdown.py | Render Markdown report from report JSON | render_section(section_name, section_data, report_json), render(report_json, output_path) | 6 |
| render_pdf.py | Render PDF report directly from report JSON (ReportLab) | rl_escape(text), render(report_json, output_path) | 6 |
| render_pptx.py | Render PPTX presentation from deck JSON | render(deck_json, template_path, output_path) | 6 |
| report_json_builder.py | Build report JSON source model from analysis results | filter_findings(findings, report_type), filter_claims(claims, report_type), build_report_json(workspace_path, report_type), validate_report_json(report_json, schema_path) | 6 |
| setup_check.py | Verify Python version and required packages | check_python_version(), check_packages(quiet), install_missing(missing) | 1 |
| small_cell_suppression.py | Apply primary suppression to cells below threshold | suppress_table(df, threshold, total_col, highly_sensitive_fields, percentage_cols) | 3 |
| table_normaliser.py | Normalise pasted and unstructured tables | extract(source_path), normalise_table(raw_table) | 3 |
| zip_package_check.py | Validate package completeness and workspace isolation | check_package_name(root), check_top_level_skill(root), check_required_files(root), check_required_directories(root), check_internal_skill_paths(root), check_required_schemas(root), check_starter_binaries(root), check_internal_skill_loadability(root), check_all_schemas_valid(root), check_sample_data_valid(root), check_hook_scripts_executable(root), check_bidirectional_manifest(root), check_no_workspace_sessions(root), validate_zip_paths(zf), extract_zip_to_temp(zip_path), run_all_checks(root) | 1 |

---

## Schema Reference

All 20 JSON schemas in `schemas/` are listed below.

| Schema | Purpose | Required Fields | Constraints |
|--------|---------|---------------|-------------|
| intake.schema.json | Captured intake answers | purpose, audience, donor, sector, geography, reporting_period, dimensions, outputs | enum values for purpose, audience, donor_type |
| workspace_state.schema.json | Full session state | session_id, current_stage, intake_path, workspace_root | stage must be valid stage name |
| stage_handoff.schema.json | Stage handoff payload | stage, timestamp, artifacts, next_stage_context | timestamp ISO 8601 |
| field_mapping.schema.json | Field-to-dimension mapping | mappings[], confirmed | mappings[].source_field, mappings[].target_dimension |
| indicator_mapping.schema.json | Indicator plan | indicators[], data_profile_ref | indicator codes from indicator library |
| safety_review.schema.json | Privacy guard result | pii_findings[], suppression_policy, restricted_fields, safe_output_rules | PII severity levels |
| disagg_review.schema.json | Disaggregation completeness | dimension, completeness_score, missing_fields, coverage_pct | score 0.0-1.0 |
| equity_analysis.schema.json | Equity gap analysis | group_counts[], parity_ratios[], gap_indicators[], calculation_log | — |
| intersection_review.schema.json | Sensitive intersection detection | intersections[], suppressed_intersections[], specialist_review_required[] | — |
| interpretation.schema.json | Interpreted findings with caveats | findings[], claims[], visibility_map, restricted_fields | finding evidence strength enum |
| recommendations.schema.json | Prioritised recommendations | recommendations[], prioritisation_rationale | urgency enum |
| full_review_report.schema.json | Complete report JSON source model | session_id, intake, safety_review, disagg_review, equity_analysis, interpretation, recommendations, outputs | all sections must be present |
| qa_result.schema.json | QA runner result | session_id, overall_status, hard_fails[], soft_fails[], scores{}, delivery_blocked | overall_status enum: pass/soft_fail/hard_fail |
| data_collection_note.schema.json | Data quality note for a field or dimension | field, note_type, description | note_type enum |
| deck_manifest.schema.json | PPTX deck structure manifest | session_id, slides[], speaker_notes[] | — |
| donor_annex.schema.json | Donor annex report payload | donor, reporting_period, findings[], limitations | — |
| management_brief.schema.json | Management brief payload | organisation, period, recommendations[], limitations | — |
| proposal_pack.schema.json | Proposal evidence pack payload | proposal_reference, findings[], limitations | — |
| file_manifest.schema.json | Package file manifest | files[], total_size, checksum | — |

---

## Hook Lifecycle

The orchestrator calls hook scripts at key lifecycle events. Each hook validates preconditions, performs filesystem operations, and writes a handoff JSON. Exit codes: 0 = success, 1 = soft fail or warning, 2 = hard fail or blocked state.

| Hook | Event Trigger | Expected Outputs | Exit Codes |
|------|--------------|-----------------|-----------|
| preflight.py | Before advancing to any stage | Validates stage prerequisites, privacy gate, workspace state | 0=ok, 1=warning, 2=blocked |
| init_workspace.py | After intake confirmation | Creates workspace directory structure, writes intake.json, workspace_state.json | 0=ok, 2=cannot create |
| ingest_hook.py | After workspace init | Reads source files, writes normalised copies, writes data_profile.json | 0=ok, 1=no files found, 2=read error |
| safety_hook.py | After ingest profiling | Writes safety_review.json, pii_scan_report.json, suppression_policy.json | 0=ok, 2=critical PII found |
| mapping_hook.py | After safety_hook | Writes field_mapping.json, missingness_profile.json | 0=ok, 2=required field missing |
| analysis_hook.py | After mapping confirmation | Writes equity_analysis.json, disagg_review.json | 0=ok, 1=incomplete data |
| interpretation_hook.py | After analysis | Writes interpretation.json, findings[] | 0=ok, 1=no findings |
| output_hook.py | After interpretation | Writes output_paths[] to stage-outputs, triggers renderers | 0=ok, 2=renderer error |
| qa_hook.py | After output generation | Writes qa_result.json, qa_summary.md, final_review_checklist.md to qa/ | 0=all pass, 1=warnings, 2=hard fail |
| handoff.py | After any stage completes | Writes handoffs/<stage>.json | 0=ok, 2=schema invalid |

**Ordering constraints:** The orchestrator enforces privacy before analysis and QA before delivery. The `preflight.py` hook checks these constraints before allowing stage advancement. Any stage that requires privacy artifacts will hard-fail if safety_hook has not completed.

---

## Data Flow

The suite follows a JSON-first data flow: source evidence is ingested and normalised, privacy is checked, fields are mapped, analysis scripts calculate results and write structured JSON, and renderers consume the JSON to produce final outputs. The model interprets findings and drafts narrative text; scripts never invent facts.

```
Source Evidence (CSV/XLSX/PDF/DOCX/PPTX)
  → ingest_files.py / extract_*.py / table_normaliser.py
  → normalised/ + data_profile.json
  → pii_scan.py + small_cell_suppression.py + complementary_suppression.py
  → safety_review.json (privacy gate)
  → field_mapper.py + indicator_mapper.py
  → field_mapping.json
  → group_counts.py + equity_gap.py + disagg_completeness.py
  → equity_analysis.json + disagg_review.json
  → intersectional_table.py + narrative_claim_checker.py + finding_builder.py
  → interpretation.json (findings + claims + visibility map)
  → report_json_builder.py + recommendation_builder.py
  → full_review_report.json
  → render_docx.py / render_pdf.py / render_markdown.py / render_dashboard_html.py / render_pptx.py
  → outputs/ (DOCX, PDF, MD, HTML, PPTX)
  → qa_runner.py (scans rendered outputs)
  → qa_result.json + qa_summary.md + final_review_checklist.md
```

Scripts calculate. The model interprets.

---

## Running Tests

Run the full test suite from the project root:

```bash
python3 -m pytest gesi-review-suite/tests/ -v
```

Run all tests with a summary line:

```bash
python3 -m pytest gesi-review-suite/tests/ -q
```

Run a single test file:

```bash
python3 -m pytest gesi-review-suite/tests/test_qa_runner.py -v
```

Run a single test by name:

```bash
python3 -m pytest gesi-review-suite/tests/test_qa_runner.py -k test_identifier_leak -v
```

Collect tests without running them:

```bash
python3 -m pytest gesi-review-suite/tests/ --collect-only
```

The test suite covers schema validation, script function contracts, hook lifecycle, handoff store operations, privacy and suppression logic, analysis calculations, output rendering, QA runner checks, and golden fixture comparison. The full suite contains over 500 passing tests as of Phase 7.

---

## Extending the Suite

### Adding a New Stage Skill

1. Create `internal-skills/<skill-name>/SKILL.md` with required frontmatter:
   - `name`, `description`, required fields in the skill block
2. Add the skill to the orchestrator routing in `internal-skills/gesi-orchestrator/SKILL.md`
3. Create any required hook script in `hooks/<stage>_hook.py` following the argparse CLI pattern
4. Add the stage to the workflow_hooks.yaml ordering sequence
5. Write tests in `tests/test_<stage>.py`

### Adding a New QA Check

1. Add the check name to `HARD_FAIL_CHECKS` (hard fail) or `SOFT_FAIL_CHECKS` (warning) in `qa_runner.py`
2. Implement the check function: `check_<check_name>(workspace_path) -> dict`
3. Add the dispatch case to `run_single_check()`
4. Add the dimension mapping to `compute_scores()`
5. Add at least one test to `tests/test_qa_runner.py`

---

*Prepared by Eyekyam Risk Resolutions. Draft for human review.*

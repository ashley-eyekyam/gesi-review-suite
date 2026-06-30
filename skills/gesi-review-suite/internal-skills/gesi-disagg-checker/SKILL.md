---
name: gesi-disagg-checker
description: Checks disaggregation completeness across mandatory dimensions and classifies data gaps for each indicator.
phase: "4"
disable-model-invocation: true
user-invocable: false
---

# GESI Disaggregation Checker — Internal Stage Skill

Internal stage skill — loaded by the orchestrator via relative path; not a top-level skill.

## Purpose

Checks disaggregation completeness across GESI dimensions using deterministic scoring. Applies the 80% completeness threshold gate per D-01 to determine which dimensions are safe for equity analysis. Dimensions below the threshold are blocked and receive data collection improvement recommendations rather than being analysed with unreliable data.

## Stage

analysis — runs after mapping, before equity gap analysis. This is the first analysis stage in the Phase 4 pipeline.

## Belongs To

`gesi-orchestrator` — loaded as an internal stage skill at `internal-skills/gesi-disagg-checker/SKILL.md`.

## When to Activate

The orchestrator activates this stage when:
- `handoffs/mapping.json` exists and is not blocked
- The user's review purpose includes disaggregation reporting, equity review, or intersectional analysis
- Normalised data tables are available in `workspace/<session_id>/normalised/`

## Inputs Expected

- `handoffs/mapping.json` — mapped fields with standard GESI concepts per dimension
- `data_profile.json` — pre-computed missingness statistics per column (optional, used if available)
- `assets/lookup-tables/sensitive-fields.yaml` — field sensitivity classification for dimension routing
- Normalised data tables in `normalised/` — CSV or JSON data ready for analysis
- `assets/lookup-tables/common-field-names.yaml` — standard concept names for dimension identification

## Outputs Produced

- `stage-outputs/disagg_review.json` — completeness scores per dimension, blocked dimensions list, data collection recommendations, warnings
- `stage-outputs/disagg_calculation_log.json` — per D-13: every completeness calculation logged (operation, inputs, formula, result, run_id, timestamp, human_readable)
- `handoffs/analysis.json` — stage handoff with disagg review results written by `analysis_hook.py`

## Activation Notes

The deterministic script `scripts/disagg_completeness.py` performs all completeness calculations. The model reviews the scores and interprets the findings but does not perform arithmetic. The `analysis_hook.py` coordinator calls `check_completeness()` and writes `disagg_review.json`; the model's role is to:
- Confirm dimension selection is appropriate for the programme context
- Flag additional dimensions from the dataset that the script may have missed
- Interpret the completeness scores in light of the sector context

## Safety Notes

- Completeness is not data quality — a dimension with 100% completeness may still have inaccurate values. Always caveat.
- Dimensions below the 80% threshold (D-01) are blocked from equity analysis — the checker must gate on this and never pass low-completeness dimensions through to the equity analyser.
- Single-dimension availability (D-04) produces a warning, not a block. Equity analysis may proceed with the available dimension, but intersectional analysis will be limited.
- Missing data is not evidence of absence — a dimension with low completeness does not prove that the unmeasured groups were excluded or included.

## Handoff Expectations

The disagg checker stage writes its output to `stage-outputs/disagg_review.json`. The `analysis_hook.py` coordinator reads this file and incorporates its results into `handoffs/analysis.json` for Phase 5 interpretation. The stage itself does not write handoffs directly — that is the hook's responsibility.

## Completeness Rules (D-01 through D-04)

Completeness gate: blocks under-covered dimensions from equity analysis and raises a single-dimension warning when only one dimension is reportable. See `completeness-rules.md` for the full D-01 through D-04 definitions (threshold, scoring formula, default dimensions).

---
name: gesi-intersection-reviewer
description: Reviews intersectional dimension combinations for analytical viability, applying small-cell suppression where required.
phase: "4"
disable-model-invocation: true
user-invocable: false
---

# GESI Intersection Reviewer — Internal Stage Skill

Internal stage skill — loaded by the orchestrator via relative path; not a top-level skill.

## Purpose

Performs safe intersectional analysis across reportable GESI dimensions using stricter suppression thresholds for sensitive combinations. Detects sensitivity dynamically from `sensitive-fields.yaml` per D-10, classifies visibility per D-11, and defaults to 2-way dimension pairs per D-12. Blocked combinations (2+ highly_sensitive fields) produce no intersection cells at all.

## Stage

analysis — runs after equity analysis. This is the third and final analysis stage in the Phase 4 pipeline.

## Belongs To

`gesi-orchestrator` — loaded as an internal stage skill at `internal-skills/gesi-intersection-reviewer/SKILL.md`.

## When to Activate

The orchestrator activates this stage when:
- `stage-outputs/disagg_review.json` exists with at least 2 `reportable` dimensions (per D-12, 2-way pairs are the minimum)
- The user's review purpose includes intersectional analysis or donor reporting
- Suppression policy and sensitive-fields.yaml are available from Phase 3

## Inputs Expected

- `stage-outputs/disagg_review.json` — reportable dimensions list (status == "reportable")
- `stage-outputs/equity_analysis.json` — equity gaps for contextual interpretation
- `assets/lookup-tables/sensitive-fields.yaml` — highly_sensitive and sensitive field classifications (read dynamically per D-10)
- `suppression_policy.json` — minimum cell size threshold
- Normalised data tables in `normalised/`

## Outputs Produced

- `stage-outputs/intersection_review.json` — intersection cells with visibility classification (blocked/internal_only/external_safe), suppressed cell count, blocked combinations
- `stage-outputs/intersection_calculation_log.json` — per D-13: every cross-tabulation logged with operation/inputs/formula/result/run_id/timestamp/human_readable
- `handoffs/analysis.json` — stage handoff with intersection review results written by `analysis_hook.py`

## Activation Notes

The deterministic script `scripts/intersectional_table.py` generates cross-tabulations and applies sensitivity detection. The model reviews results and tags findings but does not perform crosstab construction. The `analysis_hook.py` coordinator calls `build_intersection_table()` for every 2-way pair of reportable dimensions, writes `intersection_review.json`, and incorporates results into the handoff.

## Safety Notes

- Intersections involving 2+ highly_sensitive fields are **blocked** entirely — the combination does not appear even in internal review output. Matches Phase 3 D-08 which already forces highly_sensitive fields to `internal_only` at the field level.
- Internal-only cells MUST NOT appear in external-safe exports. The `visibility` field on each intersection cell drives output filtering in Phase 7 QA.
- Stricter threshold = 2× standard suppression threshold per D-09 for sensitive combinations. At the default threshold of 5, sensitive intersections suppress cells with count < 10.
- The intersection reviewer reads `sensitive-fields.yaml` dynamically per D-10 — no static hard-coded list. Changes to field sensitivity in the lookup table propagate automatically to intersectional thresholds.

## Intersection Rules (D-09 through D-12)

### D-09: 2× Threshold for Sensitive Combinations

Sensitive intersections (1+ highly_sensitive OR 2+ sensitive fields, per D-10) use 2× the standard cell suppression threshold. At the default threshold of 5, cells with count < 10 are suppressed for sensitive combinations.

### D-10: Dynamic YAML Detection

Sensitive dimension combinations are detected dynamically from `assets/lookup-tables/sensitive-fields.yaml`. The file is read at runtime via `yaml.safe_load()`. Field names are normalised (lowercase, underscores stripped) before comparison against dimension names. No static hard-coded list of sensitive combinations.

### D-11: Two-Tier Visibility Classification

| Visibility | Condition | Behaviour |
|-----------|-----------|-----------|
| **blocked** | 2+ highly_sensitive fields intersect | No intersection cells produced. Only the blocked combination name appears in `blocked_combinations`. |
| **internal_only** | 1+ highly_sensitive OR 2+ sensitive fields intersect | Cells produced but flagged as internal_only. Stricter threshold (2×) applied. |
| **external_safe** | 0 highly_sensitive AND ≤1 sensitive field | Standard threshold applied. Cells may appear in external-safe exports. |

### D-12: 2-Way Default

Default intersection analysis builds one cross-tabulation for every pair of reportable dimensions. 3-way intersections (e.g., sex × disability × location) are only computed when explicitly requested, and use 3× the standard threshold (n<15 at default) with a prominent small-cell risk caveat.

## Handoff Expectations

The intersection reviewer stage writes its output to `stage-outputs/intersection_review.json`. The `analysis_hook.py` coordinator incorporates intersection results into `handoffs/analysis.json`. The handoff carries: intersection cells with visibility tags, suppressed cell count, blocked combinations, and analysis findings for Phase 5 interpretation.

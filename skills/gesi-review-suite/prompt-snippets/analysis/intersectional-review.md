# Intersectional Review

**Phase:** 4
**Status:** scaffolded; implementation belongs to Phase 4.
**Belongs to:** `internal-skills/gesi-intersection-reviewer/`

## Purpose

Review cross-dimension analysis results, apply the sensitivity matrix to tag findings by audience appropriateness (external-safe, caution, internal-only), and confirm which intersectional findings are eligible for each output type.

## When to Activate

After `intersectional_table.py` produces cross-tabulation results, after equity gap review is complete.

## Inputs Expected

- `intersection_review.json` (partial — cross-tabulations from intersectional_table.py)
- `safety_review.json` (sensitive field flags and suppression decisions)
- Sensitivity matrix from `internal-skills/gesi-intersection-reviewer/sensitivity-matrix.md`

## Outputs Produced

- Finalised `intersection_review.json` with findings tagged by audience appropriateness
- Suppressed intersectional cells logged in suppression log
- Internal-only findings flagged for exclusion from external outputs

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/analysis/intersectional-review.md`

Loaded after intersectional_table.py runs. The model applies sensitivity matrix rules and tags findings.

## Safety Notes

- Any cross-dimension finding involving a sensitive dimension must default to internal-only
- Stricter suppression applies to intersectional cells — double the standard threshold

## Handoff Expectations

Finalised `intersection_review.json` is complete in the workspace. External-safe findings are passed to the context interpreter. Internal-only findings are retained in the workspace but excluded from external output scripts.

## TODO (Phase 4)

- [ ] Implement sensitivity matrix rule application: map each dimension pair to sensitivity level and tag findings accordingly
- [ ] Implement stricter suppression for intersectional cells (2× threshold)
- [ ] Implement internal-only tagging and exclusion flag
- [ ] Wire to intersectional_table.py output and analysis_hook.py

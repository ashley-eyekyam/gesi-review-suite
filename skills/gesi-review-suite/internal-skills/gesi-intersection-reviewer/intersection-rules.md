# Intersection Rules

**Status: implemented Phase 4. Defines rules for selecting, performing, and reviewing intersectional analyses per D-09, D-10, D-11, and D-12.**

## Eligible Dimension Pairs (2-Way Default)

Per D-12: the intersection reviewer builds cross-tabulations for every pair of reportable dimensions. If N dimensions are reportable, this produces N(N-1)/2 cross-tabulations (all combinations of 2 from N).

The dimension pairs are derived at runtime from `disagg_review.json` — only dimensions with status `"reportable"` (completeness ≥ 80%) are eligible.

**No static list of eligible pairs exists.** The pairs are determined entirely by which dimensions pass the D-01 completeness gate.

## 3-Way Intersections (Opt-In Only)

3-way intersections (e.g., sex × disability × location) are **not computed by default**. They require an explicit user request. When requested:

- **Threshold:** 3× the standard suppression threshold (n<15 at the default of n<5)
- **Caveat:** "3-way intersection requested — uses 3× standard threshold. Small-cell risk is elevated; interpret with caution."
- **Sensitivity:** The same D-10/D-11 sensitivity classification applies. A 3-way combination involving 2+ highly_sensitive fields is still blocked.

The analysis_hook.py orchestrator does not currently support a --three-way flag. 3-way support is documented for Phase 5+ extension and should be implemented as an opt-in CLI parameter on the intersectional_table.py script.

## Minimum Sample Size for Intersectional Reporting

Per D-09: the effective suppression threshold for each intersection cell depends on the sensitivity classification:

| Visibility | Effective Threshold (default) | Standard Threshold |
|-----------|------|------|
| `external_safe` | 5 | n<5 suppressed |
| `internal_only` | 10 (2×) | n<10 suppressed |
| `blocked` | No cells produced | All cells blocked |

Cells with count=0 are reported but not suppressed (marked with is_suppressed=false). Only cells with count > 0 and count < effective_threshold are suppressed.

## Visibility Tagging Rules

Each intersection cell carries a `visibility` field:

- `external_safe` — no sensitive fields involved, above standard threshold. May appear in external-facing outputs (subject to Phase 3 output-status rollup).
- `internal_only` — at least one sensitive field involved as per D-10 classification. Cells are suppressed below 2× threshold. May appear in internal review mode only.
- `blocked` — the entire dimension combination is blocked. No individual cells are produced — only the combination name appears in `blocked_combinations`.

The visibility classification is **per-cell**, not per-pair. Within the same dimension pair, some cells may be external_safe if they survive the stricter threshold while others may be internal_only.

## Intersectional Finding Language Standards

When describing intersectional findings in narratives:

- Always note both dimensions involved: "sex × disability intersection for female participants with functional difficulty"
- Always include population counts: "12 of 150 participants (8%) are women with self-reported functional difficulty"
- Always note that intersectional patterns require contextual interpretation beyond what crosstab counts alone confirm
- Use the same direction language standards as equity gaps: "lower" / "higher" not "worse" / "better"

## Limitation Acknowledgement Rule

When fewer than 2 dimensions are reportable, intersectional analysis produces no results. The intersection reviewer must note:

> "Intersectional analysis requires at least 2 reportable dimensions. Only `[N]` dimension(s) reached the 80% completeness threshold. Broader intersectional patterns cannot be examined with current data."

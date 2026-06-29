# Gap Rules

**Status: implemented Phase 4. Defines equity gap identification, severity classification, and reporting rules per D-06 and D-15.**

## Four-Tier Gap Severity Classification (D-06)

| Gap Severity | Parity Ratio | Interpretation |
|-------------|-------------|----------------|
| **none** | ≥ 0.95 | No significant gap detected. Group participation rate is within 5% parity. |
| **marginal** | 0.80 – 0.94 | Small gap detected. Monitoring recommended; may close with modest programme adaptation. |
| **moderate** | 0.50 – 0.79 | Substantial gap detected. Programme adaptation likely needed. Flag for programme review. |
| **severe** | < 0.50 | Critical gap detected. Requires programme response. The group is receiving less than half the baseline group's share. |

**Boundary rules:**
- Parity ratio = 0.95 → `none` (the boundary belongs to none)
- Parity ratio = 0.80 → `marginal` (the boundary belongs to marginal)
- Parity ratio = 0.50 → `moderate` (the boundary belongs to moderate)
- Parity ratio < 0.50 → `severe`

## Suppression Priority Override (D-15)

The `is_suppressed` flag on a group takes priority over the numeric parity ratio. The rule is:

```
if is_suppressed == True:
    gap_severity = "not enough data"
elif parity_ratio is None:
    gap_severity = "not enough data"
else:
    gap_severity = classify by D-06 tiers above
```

**Rationale:** When a cell is suppressed (count below threshold, or highly-sensitive category forced to suppress), the parity ratio is unreliable regardless of numeric value. "Not enough data" is the honest response — it defers reporting rather than presenting a potentially misleading ratio.

This means:
- A suppressed cell with a theoretical parity ratio of 0.85 is reported as "not enough data"
- An unsuppressed cell with parity ratio 0.85 is reported as "marginal"
- A cell where `calculate_parity_ratio()` returned `None` (zero-baseline, zero-total) is reported as "not enough data"

## Minimum Sample Size for Gap Reporting

Both reference (baseline) and comparison groups must have counts above the suppression threshold for a gap to be reported. This is enforced by `group_counts.py` which applies `small_cell_suppression.suppress_table()` before the counts reach `equity_gap.py`.

If either group is suppressed, the gap entry has `is_suppressed: true` and `gap_severity: "not enough data"`.

## Direction Language Standards

When describing equity gaps in narratives or findings:

- Use **"lower" / "higher"** rather than "worse" / "better" / "disadvantaged" — these are value judgements requiring contextual interpretation.
- Use **"under-represented" / "over-represented"** relative to the baseline group, not "excluded" / "privileged".
- Always state the absolute counts alongside the direction: "The female group participation rate (42 of 150, 28%) is lower than the male group rate (108 of 150, 72%)."
- Never use stigmatising language — avoid terms like "lagging", "problematic", or "failing".

## Uncertainty Caveat Requirement

All equity gap findings must carry:

1. **Sample size** — the total count and group-specific counts
2. **Missingness rate** — the completeness score for the dimension from `disagg_review.json`
3. **Confidence note** — a statement that the finding is deterministic (script-calculated) but interpretation requires human review

Example caveat: "Equity gap calculated from `[N]` total records with `[completeness_score]%` completeness for the `[dimension]` dimension. The parity ratio is deterministic; interpretation of its causes and programme implications requires human review."

# Unsafe Before / Safe After — GESI Language Examples

**Status:** starter; Phase 5 will populate from claim_checker evidence
**Purpose:** Reference examples showing the difference between unsafe over-claims and safe evidence-based alternatives

**Warning:** The "UNSAFE EXAMPLE" entries in this file are illustrative examples of problematic language. They are included to show what to avoid, not as reusable content. Every unsafe example has a corresponding safe alternative and rationale.

---

## How to Use This Reference

- The "UNSAFE EXAMPLE" column shows language that over-claims, misrepresents data limitations, or could cause harm
- The "Why Unsafe" column explains the specific problem
- The "Safe Alternative" column shows evidence-based language that accurately represents the data
- All unsafe examples are clearly labelled — never use them in outputs

---

## Examples

| Context | UNSAFE EXAMPLE | Why Unsafe | Safe Alternative |
|---------|---------------|------------|-----------------|
| Disability inclusion | "The programme achieved full inclusion of persons with disabilities." | Over-claims: no dataset has zero missing disability data; "full inclusion" is not verifiable from reach counts alone | "The programme reached [N] participants who identified as having a functional difficulty ([%] of participants with recorded disability status). Disability data was missing for [%] of participants, which limits the completeness of this assessment." |
| Gender balance | "The programme successfully addressed gender inequality." | Reach parity does not equal addressed inequality; no outcome data supports this claim | "The programme reached approximately equal numbers of women and men ([F%] female, [M%] male). Participation data alone does not indicate whether gender inequality in the programme context was reduced." |
| Small subgroup | "Women with disabilities benefited significantly from the programme." | Vague and potentially based on a small suppressed cell | "Data on the intersection of sex and disability was suppressed due to small cell sizes (fewer than [threshold] individuals). No claim about women with disabilities can be supported from this dataset without additional data." |
| Missing data | "Despite limited data, the programme clearly included all vulnerable groups." | "Clearly" is an unsupported qualifier; "all vulnerable groups" cannot be confirmed without complete data | "The available data covers [X] GESI dimensions. Data on [Y] dimensions was unavailable or incomplete. This assessment cannot confirm inclusion of [missing groups] without additional data collection." |
| Displacement | "Displaced participants were fully integrated and faced no additional barriers." | Integration is a complex outcome not measurable from a monitoring dataset; "no additional barriers" cannot be claimed | "Displaced participants represented [%] of the total sample ([N] individuals). The programme's monitoring data does not include indicators of integration experience or barriers faced by this group." |

---

## Additional Examples

[TODO Phase 5: claim_checker.py will populate this table with live examples from the interpretation step, drawing from references/safe-language/safe-claims.md and unsafe-claims.md]

---

## Reference Fragments

For safe language guidance, see:
- `references/safe-language/safe-claims.md`
- `references/safe-language/unsafe-claims.md`
- `references/safe-language/caveat-bank.md`
- `references/safe-language/avoid-stigma.md`

# Category Normalisation

**Status: implemented in Phase 3.**

This file defines the rules for normalising category values within mapped fields. These rules govern how the field mapper converts inconsistent, mixed-case, abbreviated, or non-standard category values into the canonical form required for disaggregation analysis. The rules align with `assets/lookup-tables/common-category-values.yaml` and preserve original values alongside normalised equivalents.

## Sex and Gender Normalisation

Canonical set: `male`, `female`, `non_binary`, `prefer_not_to_say`, `unknown`.

Common alias mappings:
- M, m, Male, male, 1 → `male`
- F, f, Female, female, 2 → `female`
- non-binary, non binary, NB, Non-Binary → `non_binary`
- "not stated", prefer not to say, PNS → `prefer_not_to_say`
- Unknown, unspecified, not specified, "" → `unknown`

## Age Normalisation

Numeric age values are mapped to age bands using `assets/lookup-tables/age-group-sets.yaml`. Text band values are standardised to the canonical set defined in the lookup table.

## Disability Normalisation (Washington Group Short Set)

Canonical response set: `no_difficulty`, `some_difficulty`, `a_lot_of_difficulty`, `cannot_do_at_all`.

Common alias mappings handle variations in wording (e.g., "cannot do at all", "unable to do", "completely unable").

## Location Normalisation

Settlement types are normalised to canonical forms: `urban`, `rural`, `peri_urban`. Administrative levels use the standard hierarchy from the lookup tables. Precise GPS coordinates never appear in normalised outputs per privacy guard rules.

## Category Preservation Rules

- `unknown`, `not disclosed`, and `prefer not to say` are always distinct values and must never be collapsed into a generic missing category.
- `Prefer not to say` is an active participant choice, not missingness — it must never be treated as missing data.
- Consolidation of category values (e.g., merging "Santal", "Munda", "Oraon" into "scheduled_tribe") requires an explicit user confirmation prompt and is logged with reason per D-28.
- Without explicit user confirmation, sensitive categories stay distinct and are skipped from aggregation.

## Catch-All Rule for Unknown Categories

When a category value is not recognised by any lookup table:
1. Preserve the original value unchanged.
2. Flag for user review with a human question.
3. Do not infer meaning or fabricate a category assignment.

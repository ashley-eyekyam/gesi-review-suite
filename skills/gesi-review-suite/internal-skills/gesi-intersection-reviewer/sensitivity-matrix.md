# Sensitivity Matrix

**Status: implemented Phase 4. Defines sensitivity classification logic for intersectional dimension combinations per D-10 and D-11.**

## Dynamic YAML Detection (D-10)

The sensitivity matrix is **not a static table** — it is computed dynamically at runtime from `assets/lookup-tables/sensitive-fields.yaml`. The script `intersectional_table.py` loads this file via `yaml.safe_load()` and uses its field classifications to determine whether a given dimension combination is sensitive.

### YAML Structure Used

The `sensitive_field_categories` key in `sensitive-fields.yaml` contains:

```yaml
highly_sensitive:
  fields:
    - gbv_survivor
    - hiv_status
    - religion
    - caste
    - tribe

sensitive:
  fields:
    - disability
    - migration_status
    - ethnicity
    - household_income
```

### Matching Logic

Dimension names are normalised (lowercased, underscores stripped) before comparison against YAML field names. A dimension matches a sensitivity level if its normalised name contains or is contained by a normalised YAML field name (substring matching).

This means:
- A dimension named `disability_functioning` matches `disability` in the sensitive set
- A dimension named `caste_group` matches `caste` in the highly_sensitive set
- A dimension named `sex` or `age` matches nothing in either set → not sensitive

## Classification Table (D-11)

| Condition | Visibility | Behaviour |
|-----------|-----------|-----------|
| 2+ dimensions match highly_sensitive fields | `blocked` | No intersection cells produced. Combination added to `blocked_combinations`. |
| 1 dimension matches highly_sensitive OR 2+ match sensitive fields | `internal_only` | Stricter threshold (2×) applied. Cells flagged as internal_only. |
| Neither condition applies | `external_safe` | Standard threshold. Cells eligible for external-safe exports. |

### Detailed Examples

| Dimensions | Highly-Sensitive Matches | Sensitive Matches | Classification |
|-----------|------------------------|-------------------|----------------|
| `["caste", "religion"]` | 2 (caste, religion) | 0 | `blocked` |
| `["caste", "location"]` | 1 (caste) | 0 | `internal_only` |
| `["disability", "migration_status"]` | 0 | 2 (disability, migration_status) | `internal_only` |
| `["disability", "age"]` | 0 | 1 (disability) | `external_safe` |
| `["sex", "age"]` | 0 | 0 | `external_safe` |
| `["hiv_status", "ethnicity", "location"]` (3-way) | 1 (hiv_status) | 1 (ethnicity) | `internal_only` |

## Highly-Sensitive Field Names (from sensitive-fields.yaml)

The following fields are classified as `highly_sensitive` in the committed YAML:

- `gbv_survivor` — Gender-based violence survivor status
- `hiv_status` — HIV status disclosure
- `religion` — Religious affiliation
- `caste` — Caste identification
- `tribe` — Tribal/indigenous identification

These fields always trigger `internal_only` when present alone, and `blocked` when two or more intersect.

## Sensitive Field Names (from sensitive-fields.yaml)

The following fields are classified as `sensitive` in the committed YAML:

- `disability` — Disability or functional difficulty status
- `migration_status` — Migration, displacement, or refugee status
- `ethnicity` — Ethnic group identification
- `household_income` — Household income level

These fields trigger `internal_only` classification only when two or more of them intersect. A single sensitive field combined with a non-sensitive field (e.g., `disability × location`) is `external_safe`.

## Escalation Rule

If a combination is `internal_only` but involves a very small subgroup (<3× standard threshold), escalate the visibility classification by one tier: `internal_only` → `blocked`. This is a precaution against re-identification risk when intersectional cells are so small that even internal review could expose individuals.

**Implementation note:** This escalation is not currently implemented in `intersectional_table.py` and is reserved for a future privacy hard-stop enhancement.

## Propagation

Changes to `sensitive-fields.yaml` (adding, removing, or reclassifying fields) automatically propagate to intersectional analysis. No code changes are needed. The sensitivity matrix is a pure function of the YAML file at runtime.

## Context-Dependent Overrides

In fragile, conflict-affected, or high-risk settings, some `external_safe` combinations may warrant `internal_only` classification. The intake context (via `intake.json`) may signal such settings. This override is available for human reviewers to apply but is not automated — the intersection reviewer produces the classification based on YAML rules only.

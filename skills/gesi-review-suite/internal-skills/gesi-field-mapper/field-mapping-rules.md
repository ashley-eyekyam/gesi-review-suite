# Field Mapping Rules

**Status: implemented in Phase 3.**

This file defines the rules for mapping source data fields and document section labels to standard GESI concepts. These rules govern how the field mapper selects among candidate standard concepts, assigns confidence scores, identifies ambiguous cases requiring confirmation, and records unmapped fields with structured reasons. The rules align with the alias lookup table in `assets/lookup-tables/common-field-names.yaml`.

## Standard Concept Vocabulary

The target concepts for field mapping include: `sex_or_gender`, `age`, `disability`, `location`, `vulnerability`, `migration_displacement`, `caste_tribe_ethnicity`, `household_type`, `livelihood_group`, `education`, `employment`, `gbv_survivor`, `hiv_status`, `religion`.

## Confidence Scoring Rules

- **Exact alias match** (confidence = 1.0): The normalised field name exactly matches an alias in `common-field-names.yaml`.
- **Token-subset match** (confidence = 0.8-0.95): A subset of tokens in the field name matches an alias, with edit distance determining the exact score.
- **Pattern/lexicon match** (confidence = 0.6-0.8): Keyword overlap or shared substrings indicate a probable match.
- **Sensitive category match** (confidence forced to 0.79 or below): By policy, sensitive categories always map to a confidence below the 0.8 confirmation threshold, ensuring they never proceed invisibly.

## Confirmation Trigger

The confirmation threshold is **0.8**. Any mapping with confidence below 0.8 requires user sign-off before the mapping can be used in downstream analysis. Sensitive categories (GBV, health, religion, caste, tribe, disability, ethnicity, household income, migration status) are forced below this threshold by design per D-25.

## Unmapped Field Handling

Fields that cannot be matched to any standard concept are logged with a structured reason:
- `no_alias_match`: no alias or pattern match in the lookup tables
- `ambiguous`: multiple candidates with similar confidence
- `likely_non_gesi`: appears to be an administrative or non-GESI field
- `out_of_scope`: exceeds the supported concept vocabulary

Unmapped fields are surfaced in the stage handoff as `unmapped_fields` and included in `next_stage_context.unresolved_gaps`.

## Sensitive Concept Mapping Rules

The following standard concepts trigger automatic sensitive-field handling regardless of confidence score:
- GBV status / survivor status
- Health status / HIV status
- Religion
- Caste and tribe
- Disability (Washington Group questions)
- Ethnicity
- Household income
- Migration status

When any of these concepts are detected, the mapper:
1. Forces confidence to 0.79 (below the confirmation threshold)
2. Sets `mapping_source` to `sensitive_gate`
3. Raises a human question requiring explicit user confirmation
4. Marks the field as `category_status: sensitive`
5. Requires specialist review before the mapped concept can be used in public or external outputs

## No-Invention Rule

The mapper must **never** invent or fabricate:
- Mapping standards where no alias match exists
- Donor requirements or reporting standards
- Sensitive category values from indirect fields (names, addresses, photos, location)
- Category relationships that are not explicitly in the lookup tables

When no match can be found, ambiguity is surfaced as a human question — the user must confirm or provide the correct mapping manually.

## Category Preservation

Values representing `unknown`, `not disclosed`, and `prefer not to say` must always remain distinct and must never be auto-consolidated. Consolidation requires an explicit user confirmation prompt per D-28.

## Language and Output Standards

- All user-facing mapping questions and cautions must use **UK English** spelling.
- Use non-stigmatising language throughout: refer to "persons with disabilities" not "the disabled", "GBV survivors" not "victims", etc.
- Mark mapping questions and unresolved items as `Draft for human review`.
- Human review is required for any mapping with confidence below 0.8.
- Specialist review is required when sensitive categories are involved.

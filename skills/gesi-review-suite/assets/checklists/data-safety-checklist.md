# Data Safety Checklist

**Purpose:** Verify that data safety requirements are met at every stage of the review. Complete this checklist before generating any outputs and before sharing results.

**Status:** Phase 1 starter; reviewed and expanded in Phase 3

---

## PII and Privacy

- [ ] PII scan completed for all input files
- [ ] Columns with direct identifiers (names, IDs, phone numbers) documented
- [ ] GPS coordinate columns identified and documented
- [ ] PII columns excluded from all analysis outputs
- [ ] No direct identifiers present in any generated report, dashboard, or PPTX

## Consent and Data Use Authority

- [ ] Consent status confirmed for all data sources
- [ ] Data use authority documented (consent column, ethical approval, organisational permission)
- [ ] Data with unclear consent status excluded from analysis pending clarification

## Sensitive Field Handling

- [ ] Sensitive fields identified and cross-referenced with sensitive-fields.yaml
- [ ] Highly sensitive fields (gbv_survivor, hiv_status, religion, caste, tribe) flagged
- [ ] Specialist review arranged for highly sensitive field categories before analysis
- [ ] Sensitive fields set to aggregated_only output level

## Cell Suppression

- [ ] Suppression threshold confirmed (default: fewer than 5 individuals in a cell)
- [ ] Primary suppression applied to all cells below threshold
- [ ] Complementary suppression applied where reverse-calculation is possible
- [ ] Suppression log generated and attached to output
- [ ] All suppressed cells marked as "[suppressed]" in outputs — no estimated values

## Output Safety

- [ ] No PII in any section of the report, dashboard, or presentation
- [ ] No data present that could allow identification of individuals via combination of fields
- [ ] Disclaimer present on all draft outputs: "Draft for human review"
- [ ] Human sign-off checklist completed before distribution

## Workspace Data

- [ ] Session workspace data stored only in the workspace/ runtime directory
- [ ] Session workspace NOT included in any package ZIP or shared upload
- [ ] Workspace cleared after session if required by data governance policy

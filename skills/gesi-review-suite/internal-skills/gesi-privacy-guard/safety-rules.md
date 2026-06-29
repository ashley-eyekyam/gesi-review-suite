# Safety Rules

**Status: Phase 3 implementation.**

This file defines the complete set of safety rules enforced by the GESI privacy guard at both the pre-analysis and pre-output passes. Rules are ordered from most restrictive (hard stops) to advisory (caution flags).

## Rule 1: Direct Identifier Hard Stop — SAFE-01, SAFE-02, D-07

**Severity: HARD STOP (blocks processing)**

Any data file containing column names or cell values matching `direct_identifiers`, `biometric`, or certain `contact_details` patterns in `sensitive-fields.yaml` triggers a hard stop. Processing does not proceed for the offending file; other files in the batch continue.

**Trigger columns:** `participant_name`, `full_name`, `first_name`, `last_name`, `family_name`, `national_id`, `passport_number`, `id_number`, `phone_number`, `phone`, `mobile`, `email`, `email_address`, `contact_number`, `fingerprint`, `photo_id`, `face_image`, `household_gps_lat`, `household_gps_long`, `gps_lat`, `gps_long`, `latitude`, `longitude`, `village_exact`, `home_address`, `address`

**Required user action:** "Remove or redact the [column] column(s) and re-upload the file."

**Exit code:** 2 (safety_hook.py)

## Rule 2: Inference Request Refusal — SAFE-05, SAFE-07, D-12

**Severity: HARD STOP (refuses unsafe request)**

Column names or user prompts that attempt to infer sensitive attributes from names, photos, appearance, addresses, or location clues are refused. The guard matches patterns like `gender_from_name`, `infer_disability_from_photo`, `derive_sex_from_name`, `estimate_age_from_photo`, `predict_ethnicity_from_surname`.

**Trigger patterns:** Column names matching `/infer_|derive_|predict_|estimate_|guess_/` followed by a sensitive attribute, or patterns like `/gender_from_name/`, `/disability_from_photo/`, etc.

**Required user action:** "Remove the inference request column and collect the data directly with informed consent."

## Rule 3: Missing Consent for Identifiable Stories — SAFE-03, SAFE-08, D-10

**Severity: HARD STOP (for external/client-safe outputs); INTERNAL REVIEW (for internal use)**

When identifiable stories are detected (named individuals + narrative, photo, or case study) and no consent evidence is found in the intake context, external and client-safe outputs are blocked. Internal review remains possible.

**Consent evidence keys:** `consent_obtained`, `ethics_approval`, `data_sharing_agreement`, `anonymisation_confirmed`, `informed_consent`, `written_consent`, `verbal_consent`, `community_consent`, `parental_consent`

**Required user action:** "Obtain informed consent for the identifiable stories or anonymise the evidence."

## Rule 4: Highly Sensitive Category Restriction — SAFE-08, SAFE-09, D-08, D-13

**Severity: INTERNAL-ONLY (all outputs restricted); SPECIALIST REVIEW FLAGGED**

Fields in the `highly_sensitive` category default to `internal_only` output mode:
- `gbv_survivor`, `hiv_status`, `religion`, `caste`, `tribe`

These fields:
- Cannot appear in any external, client-safe, or public output without explicit specialist review confirmation
- Are flagged with `specialist_review: true` in `restricted_fields.json`
- Propagate `specialist_review_required: true` to the safety review
- Are always suppressed regardless of cell size (overrides threshold)
- Require specialist review per SAFE-08 trigger set

## Rule 5: Sensitive Category Restriction — SAFE-08, SAFE-09, D-08

**Severity: AGGREGATED-ONLY (outputs restricted to aggregated form)**

Fields in the `sensitive` category default to `aggregated_only` output mode:
- `disability`, `migration_status`, `ethnicity`, `household_income`

These fields:
- May appear in disaggregated outputs at the aggregate level (counts, percentages)
- Must not appear with individual-level identifiers
- Require small-cell suppression before any output
- Do not trigger specialist_review by default, but may do so in context

## Rule 6: Small-Cell Suppression — SAFE-06, D-04, D-05

**Severity: OUTPUT BLOCK (if unsuppressed)**

Any group count below the configured threshold (default: 5) in an external, client-safe, or public output must be suppressed with the suppression marker `*`.

**Policy:**
- Default threshold: 5 (configurable via `suppression_policy.json`)
- Five suppression labels (PRD ANAL-08): `privacy`, `small group size`, `internal review only`, `insufficient data`, `sensitive intersection`
- Labels attach to raw count cells AND derived percentages
- Labels propagate through charts, dashboards, annexes, renderers, and JSON source models

## Rule 7: Complementary Suppression — SAFE-06, D-03

**Severity: OUTPUT BLOCK (if at risk)**

After primary small-cell suppression, if any remaining cells allow reverse-calculation of suppressed values (e.g., by subtracting from row totals), complementary suppression is required.

**Rule:** Suppress at least one complementary cell per row or column wherever a primary cell is suppressed. Choose the smallest non-suppressed cell to minimise data loss.

**Disclosure risk check:** `complementary_suppression.check_disclosure_risk()` is called during the pre-output pass. If risk is detected, the output is blocked.

## Rule 8: Output Status Assignment — SAFE-09, D-09

**Severity: ROLL-UP BLOCK (per output)**

Each field gets one of four output statuses: `client-safe`, `external-safe`, `internal-review`, `blocked`. Per-output verdicts are derived from the fields they contain:

- If ANY contributing field is `blocked` → output is `blocked`
- If ANY contributing field is `internal-review` → output is `internal-review`
- Otherwise → output inherits the safest contributing field status

## Rule 9: Internal-Only Field Exclusion — SAFE-10, D-09

**Severity: OUTPUT BLOCK (for that output)**

Fields marked `internal_only` in `restricted_fields.json` are excluded from all external, client-safe, and public outputs. If an output attempts to include an internal-only field, that output is blocked.

**Includes:** All highly-sensitive fields, contact details, and location identifiers default to internal-only treatment.

## Rule 10: Pre-Output Re-Run — SAFE-10, D-11

**Severity: MANDATORY CHECK (before any output delivery)**

The privacy guard must re-run on final JSON source models AND rendered outputs (DOCX, PDF, PPTX, HTML) before delivery. The re-run uses the same `scan_file()` / `scan_dataframe()` API with `output_mode="pre_output"`.

**Pre-output checks:**
1. Verify suppression compliance: no cell value below threshold without marker
2. Call `check_disclosure_risk()` to verify complementary suppression
3. Check internal-only fields are excluded from the output audience
4. Check direct identifiers are not present
5. Check sensitive individual-level data is not present
6. Check identifiable stories have consent for the requested audience
7. Block output and write explicit blocked reasons if any check fails

## Rule 11: Safety-Facing Language Standards — SAFE-04

**Severity: ADVISORY (test-enforced)**

All safety-facing text (refusal messages, caution notes, hard-stop explanations) must:
- Use UK English spelling and grammar
- Use non-stigmatising wording — never blame, never reveal specific sensitive values
- Include `Draft for human review` marking on all user-facing safety notes
- Include explicit human/specialist review caution where required
- Be framed constructively: state what is blocked, why, and what to do instead

## Rule 12: Privacy Before Mapping and Output — ORCH-03, D-30

**Severity: WORKFLOW INVARIANT (not skippable)**

Privacy guard MUST run before mapping/analysis AND before output generation. The orchestrator's workflow_hooks.yaml enforces this ordering. Preflight.py blocks analysis/output stages when privacy guard artifacts are absent.

## Suppression Policy Summary (D-04)

| Parameter | Default | Configurable | Set By |
|-----------|---------|-------------|--------|
| Small-cell threshold | 5 | Yes (intake `min_cell_size`) | `suppression_policy.json` |
| Suppression marker | `*` | No | Global constant |
| Complementary suppression | Enabled | Yes | `suppression_policy.json` |
| Highly-sensitive override | Always suppress | No | Code rule (overrides threshold) |

## Consent Check Rules (D-10)

| Condition | Result |
|-----------|--------|
| Identifiable story + consent confirmed | External/client-safe allowed |
| Identifiable story + no consent | Internal review only |
| Anonymous/aggregated + any consent state | Client-safe allowed |
| GBV/child protection context | Specialist review flagged |
| Sensitive category + no consent | Gap flagged, human review required |

## Specialist Review Triggers (SAFE-08, D-13)

Specialist review is required (not optional) when any of these are present:

- GBV (gender-based violence) data
- Child protection / child safeguarding data
- Health status data (including disability with weak evidence)
- Caste, tribe, ethnicity, or religion data
- Minority or indigenous status
- Migration or displacement status
- Resource allocation decisions (where data informs funding)
- Small communities (where group sizes could identify individuals)
- Public sensitive-output risks
- Any highly-sensitive field from `sensitive-fields.yaml`

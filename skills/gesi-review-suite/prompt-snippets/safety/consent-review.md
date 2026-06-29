# Consent Review

**Phase:** 3
**Status:** scaffolded; implementation belongs to Phase 3.
**Belongs to:** `internal-skills/gesi-privacy-guard/`

## Purpose

Review whether appropriate consent exists for the data analysis and intended outputs, flag consent gaps, and advise the user on what is safe to proceed with based on available consent information.

## When to Activate

During the pre-analysis privacy guard pass, after anonymisation-first acknowledgement and before PII scanning begins, when `intake.json` contains consent-related fields.

## Inputs Expected

- `intake.json` consent fields (consent_for_reporting column, data sharing agreement status, donor consent requirements)
- `file_manifest.json` for data type context

## Outputs Produced

- Consent review result added to `safety_review.json`: `consent_status` field with value `confirmed`, `partial`, or `missing`
- If consent is missing or partial: user-facing advisory with specific gap description and recommended next step

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/safety/consent-review.md`

Loaded after anonymisation-first and before PII scan, as part of the sequential pre-analysis safety pass.

## Safety Notes

- If consent is missing for external outputs, processing may continue for internal-only analysis but external output must be blocked until consent is confirmed
- Do not infer consent from the presence of data alone — explicit consent confirmation is required for external reporting

## Handoff Expectations

The consent review result is recorded in `safety_review.json`. If consent is `missing`, a hard stop flag is added for external output. If `partial`, a caution note is added to all outputs.

## TODO (Phase 3)

- [ ] Implement consent field detection from intake.json (consent_for_reporting, data_sharing_agreement)
- [ ] Implement consent status classification: confirmed, partial, missing
- [ ] Implement external output block for missing consent
- [ ] Wire to consent_checker.py for systematic consent field scanning in data files

# Anonymisation First

**Phase:** 3
**Status:** scaffolded; implementation belongs to Phase 3.
**Belongs to:** `internal-skills/gesi-privacy-guard/`

## Purpose

Establish and communicate the anonymisation-first principle at the start of the privacy guard stage, reminding the model and the user that all analysis and outputs will use aggregated, anonymised data — never individual-level records.

## When to Activate

At the start of the pre-analysis privacy guard pass, before any data is examined at the field or value level.

## Inputs Expected

- `file_manifest.json` listing the received data files
- `intake.json` for audience and output type context

## Outputs Produced

- Brief confirmation to the user that the review will operate on anonymised, aggregated data
- Note logged in `safety_review.json` that anonymisation-first principle was acknowledged

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/safety/anonymisation-first.md`

This snippet is always loaded at the start of the privacy guard pre-analysis pass, regardless of data type or review purpose.

## Safety Notes

- This snippet must be loaded before any cell-level data is examined — the anonymisation principle applies to all stages
- If the user challenges the anonymisation requirement, explain the safety rationale and maintain the principle — it is not negotiable

## Handoff Expectations

After loading, the privacy guard proceeds with pii_scan.py and related checks with the anonymisation-first principle active for all subsequent decisions.

## TODO (Phase 3)

- [ ] Implement anonymisation-first acknowledgement in safety_review.json
- [ ] Implement user-facing confirmation message template
- [ ] Wire to safety_hook.py pre_analysis pass startup
- [ ] Define what "anonymisation" means in this context: group-level aggregation, no individual records in outputs, no re-identification paths

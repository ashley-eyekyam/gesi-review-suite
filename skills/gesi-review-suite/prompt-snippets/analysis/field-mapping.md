# Field Mapping

**Phase:** 3
**Status:** scaffolded; implementation belongs to Phase 3.
**Belongs to:** `internal-skills/gesi-field-mapper/`

## Purpose

Guide the model through the field mapping process: present ambiguous or low-confidence mappings to the user for confirmation, and accept confirmed field-to-concept assignments before analysis proceeds.

## When to Activate

After `field_mapper.py` produces the initial alias-matching results and identifies mappings with confidence below the confirmation threshold.

## Inputs Expected

- Initial `field_mapping.json` from field_mapper.py (includes confidence scores)
- `file_manifest.json` for column context
- List of unmapped or low-confidence fields requiring user review

## Outputs Produced

- Confirmed field mapping added to `field_mapping.json` for each reviewed field
- Unmapped fields list finalised with structured reasons
- User-facing summary of confirmed mappings before proceeding to indicator mapping

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/analysis/field-mapping.md`

This snippet is only loaded when there are ambiguous or low-confidence mappings to review. If all mappings are high-confidence, the model skips directly to indicator mapping.

## Safety Notes

- Never infer sensitive fields from indirect evidence (do not map a column named "status" to disability without strong evidence)
- Require explicit user confirmation for any field mapped to a sensitive concept

## Handoff Expectations

After confirmation, the finalised `field_mapping.json` is complete and the orchestrator proceeds to indicator mapping. Unmapped fields are documented with reasons and do not block progression.

## TODO (Phase 3)

- [ ] Implement confirmation prompt for ambiguous mappings: present field name, data samples (anonymised), candidate concepts, and ask user to confirm or reject
- [ ] Implement batch confirmation for low-confidence mappings in related groups
- [ ] Implement mapping override: allow user to select a different concept from the standard vocabulary
- [ ] Wire to field_mapper.py output and mapping_hook.py

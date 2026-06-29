# Final Review

**Phase:** 7
**Status:** scaffolded; implementation belongs to Phase 7.
**Belongs to:** `internal-skills/gesi-quality-reviewer/`

## Purpose

Compile the complete QA result from all check modules, present the overall pass or fail status to the user, and provide specific correction guidance for any hard fail conditions before outputs are delivered.

## When to Activate

After all individual QA checks (narrative honesty, calculation check, suppression check, source check, marker check) have run and recorded results in `qa_result.json`.

## Inputs Expected

- Complete `qa_result.json` with all check results
- List of hard fail conditions (if any)
- List of advisory flags (if any)

## Outputs Produced

- Overall QA summary presented to the user: pass or fail, with explanation
- If fail: specific list of corrections required before outputs can be delivered
- If pass with advisory flags: delivery proceeds with advisory notes attached to outputs
- Human review checklist attached to all output files before delivery

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/qa/final-review.md`

This is the last snippet activated before output delivery. If hard fails are present, outputs are withheld pending correction.

## Safety Notes

- Hard fails cannot be waived — outputs must not be delivered if any hard fail is present
- Advisory flags must be surfaced in the QA summary even if delivery proceeds
- The human review checklist must be attached to every delivered output file

## Handoff Expectations

After final review, if passed: outputs are delivered to the user with the QA summary and human review checklist. If failed: the user receives the QA summary and correction list; no output files are delivered until correction and re-QA.

## TODO (Phase 7)

- [ ] Implement QA summary compilation from qa_result.json all check results
- [ ] Implement overall pass/fail status determination: any hard fail = fail
- [ ] Implement correction guidance generation: map each hard fail to specific correction steps
- [ ] Implement human review checklist attachment to all output files
- [ ] Wire to output_hook.py delivery gate

# Final Review Checklist

**Status: Phase 7 implementation complete.**

> **Note on file roles:** This file (`internal-skills/gesi-quality-reviewer/final-checklist.md`) is a static reference checklist template that lives inside the package. At runtime, `qa_hook.py` generates a session-specific `final_review_checklist.md` in `workspace/qa/` — that file is an instance populated with session-specific QA findings. This static template documents what every instance must cover. Both files coexist; they are not duplicates.

---

## Before Sharing Outputs

Complete the following verification items before distributing any output to any audience:

1. QA gate has been run and `qa_result.json` shows `overall_status` of `"pass"` or `"soft_fail"` (not `"hard_fail"`).

2. All hard-fail checks passed:
   - `identifier_leak`
   - `unsuppressed_small_cell`
   - `unsupported_strong_claim`
   - `missing_denominator`
   - `recoverable_suppression`
   - `external_internal_field`
   - `missing_human_review_warning`

3. All output files carry the "Draft for human review" marker — reviewer has sighted this in each file.

4. Any soft-fail warnings have been read and explicitly acknowledged below (see Section 2).

5. Output files have been reviewed by a GESI specialist or MEAL officer with relevant domain knowledge.

6. No participant-identifiable information is visible in any output — secondary check beyond the automated `identifier_leak` scan.

7. Caveats and limitations sections are present and accurately reflect the data gaps identified in the analysis.

## Soft-Fail Acknowledgement

**Complete this section only if `qa_result.json` shows `overall_status = "soft_fail"`.**

If the session passed cleanly with no soft fails, skip to Section 3.

For each soft-fail warning, record a one-line acknowledgement that you have read and understood the limitation before distributing outputs:

| Check Name | Finding Summary | Reviewer Acknowledgement | Date |
|---|---|---|---|
| `weak_evidence_claim` | [copy from qa_summary.md] | [I acknowledge this claim has a weak evidence basis] | YYYY-MM-DD |
| `missing_specialist_note` | [copy from qa_summary.md] | [I acknowledge specialist review is required for this finding] | YYYY-MM-DD |
| `incomplete_completeness` | [copy from qa_summary.md] | [I acknowledge completeness gaps and their implications] | YYYY-MM-DD |
| `caveat_gap` | [copy from qa_summary.md] | [I acknowledge the caveat gaps identified] | YYYY-MM-DD |

Add a row for each soft-fail check present. Copy the check name and finding summary verbatim from `workspace/qa/qa_summary.md`.

## Final Sign-Off

By signing below, you confirm that you have reviewed all QA findings, understood all caveats and limitations, and accept responsibility for decisions made based on this draft.

**Reviewer name:**

**Role:**

**Date:** YYYY-MM-DD

**Organisation:**

**Signature:**

> Reviewer sign-off: I confirm I have reviewed all findings, understood all caveats, and accept responsibility for decisions made based on this draft.

This sign-off authorises outputs to leave "Draft for human review" status for internal distribution. External distribution or publication requires an additional organisational approval step that is outside the scope of this checklist.

## Re-Review Triggers

A new QA run and a new checklist instance are required when any of the following events occur after sign-off:

- Any output file is modified after sign-off
- The underlying dataset is updated or replaced
- Suppression thresholds or indicator mappings are changed
- More than 30 days have passed since sign-off and outputs are still in active use

To re-run QA, invoke `qa_hook.py` with the same workspace path:

```bash
python hooks/qa_hook.py --workspace-path workspace/<session_id>
```

A new `qa_result.json` and `qa_summary.md` will be generated. Complete this checklist again in full for the new session.
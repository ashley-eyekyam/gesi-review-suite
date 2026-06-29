# Final Gate Rules

**Status: Phase 7 implementation complete.**

This file defines the three delivery gate states and the re-run protocol. The gate is the final control point before outputs leave the controlled workspace.

## Clean Pass

**Trigger:** `overall_status = "pass"` and `delivery_blocked = False`

All 11 checks have passed with zero hard fails and zero soft fails.

**qa_hook.py exit code:** 0

**Skill output:** The conversational clean-pass format (see SKILL.md).

**Next step:** Review and sign the final checklist. Outputs may be shared with the intended audience after sign-off.

**Conditions that must hold:**
- All hard-fail checks returned `passed: true`
- `delivery_blocked` is `false`
- The workspace contains at least one output file in `outputs/`

## Soft Warning Pass

**Trigger:** `overall_status = "soft_fail"` and `delivery_blocked = False`

Zero hard fails are present, but one or more soft-fail checks returned warnings.

**qa_hook.py exit code:** 1

**Skill output:** The conversational pass-with-warnings format (see SKILL.md).

**Next step:** The reviewer must read and acknowledge each warning before distributing outputs. Acknowledgement is recorded in the workspace log.

**Conditions that must hold:**
- `hard_fails` list is empty
- `soft_fails` list is non-empty
- `delivery_blocked` is `false`

**Reviewer obligations:**
- Read every soft-fail finding
- Explicitly acknowledge each warning (even if choosing to proceed)
- Sign the soft-fail acknowledgement section of the final checklist
- Record the date and their name

## Hard Fail Block

**Trigger:** `overall_status = "hard_fail"` and `delivery_blocked = True`

One or more hard-fail checks have failed. Delivery is blocked.

**qa_hook.py exit code:** 2

**Skill output:** The conversational hard-fail format beginning with **Delivery is blocked.** (see SKILL.md).

**Next step:** No outputs may be distributed. The practitioner must resolve each failure and re-run the output stage and QA.

**Conditions that must hold:**
- `hard_fails` list is non-empty
- `delivery_blocked` is `true`

**Blocked actions:**
- No output file from `outputs/` may be shared with any audience
- No handoff to an external system or recipient
- No printed copies of any output document

## Re-Run Protocol

When a session is blocked by a hard fail, the following steps must be completed in order to restore the session to a passable state:

1. **Identify failures:** Read the hard-fail list from `qa_result.json` or the conversational output.

2. **Resolve each failure** — specific to the failure type:
   - `identifier_leak`: Remove or redact the personal data from the affected output file(s). Update the source data or intake to prevent re-identification.
   - `unsuppressed_small_cell`: Re-run the suppression step. Verify suppression labels are applied in all output formats.
   - `unsupported_strong_claim`: Revise the claim language in the interpretation stage. Ensure all claims trace to a finding_id.
   - `missing_denominator`: Add denominator qualifiers to all ratio and percentage figures in the narrative or table footnotes.
   - `recoverable_suppression`: Re-run complementary suppression. Verify the suppressed value cannot be recovered from published totals.
   - `external_internal_field`: Re-run the visibility filter in the output stage. Ensure restricted fields do not appear in client-safe outputs.
   - `missing_human_review_warning`: Add the "Draft for human review" marker to any output file missing it.

3. **Re-generate affected outputs:** Re-run the output stage for any modified output files. Do not reuse stale output files.

4. **Re-run QA:** Invoke `qa_hook.py` with the same workspace path:
   ```bash
   python hooks/qa_hook.py --workspace-path workspace/<session_id>
   ```

5. **Verify the new result:** Check `qa_result.json` for `overall_status = "pass"` or `"soft_fail"`. If hard fails persist, repeat from step 2.

**Important:** A re-run is not a new session. Use the same workspace directory. Do not delete `workspace/<session_id>/` between re-runs. Deleting the workspace discards the audit trail and may cause data loss.

**Re-run is not needed when:** Only soft fails are present. The session may proceed to sign-off after acknowledgement.
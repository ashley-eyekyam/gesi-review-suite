# Data Safety Guide — GESI Review Suite

**Status:** Phase 2 implemented (workspace safety, log redaction, package boundary)
**Version:** 1.0.0
**Prepared by:** Eyekyam Risk Resolutions

---

This guide explains the data safety features of the GESI Review Suite, including workspace isolation, log redaction, privacy-before-analysis ordering, and package boundary enforcement. It is essential reading before using the suite with real beneficiary data.

---

## Runtime Workspace Isolation

**Runtime workspaces are created outside the uploadable `gesi-review-suite/` package.** Each session creates `workspace/<session-id>/` in the directory from which you invoke the skill bundle. This ensures:

- Session data never enters the package ZIP
- The uploadable package remains clean and distributable
- Session data stays on your local machine under your control

The package's `workspace/` directory contains only `.gitkeep`, `README.md`, and `workspace_schema.json`. The `zip_package_check.py` script hard-fails (exit code 2) if any runtime session data is found inside the package.

## Original File Preservation

Original source files supplied during intake are preserved byte-for-byte under `inputs/` in the workspace. Normalised copies are stored separately under `normalised/`. This ensures:

- Original files are never modified by the suite
- Hash and size metadata are recorded for audit
- Normalised assets are clearly separated from originals

## Operational Log Redaction

Operational logs under `logs/` contain metadata only:

- Stage names, timestamps, paths, statuses, and warning IDs
- Redacted error messages (sensitive content replaced with `[redacted]`)
- Source file counts and hashes (never raw file contents)

Logs **never** contain:
- Raw intake answers
- Row values from source files
- Personal identifiers or sensitive snippets
- Exception text that might include source data

## Privacy-Before-Analysis Ordering

The privacy guard must run before mapping, analysis, interpretation, and output generation. The orchestrator enforces this ordering through preflight validation:

- Attempting to advance to mapping, analysis, interpretation, or output without privacy guard artifacts blocks with `missing_privacy_guard`
- Privacy guard artifacts include `safety_review.json`, `pii_scan_report.json`, `suppression_policy.json`, `restricted_fields.json`, and `safe_output_rules.json`
- A privacy handoff in `handoffs/privacy_guard.json` also satisfies the gate

## QA-Before-Final-Delivery

Final delivery requires QA to pass and all required draft artifacts to exist. The preflight validation blocks final delivery when:

- No QA handoff exists in `handoffs/qa.json`
- No QA result exists in `outputs/qa_result.json`

## Blocked-State Safety

When the workspace enters a blocked state, the blocked-state payload includes:

- **Stage** — what is blocked
- **Reason** — why it is blocked (e.g., `missing_intake_confirmation`, `invalid_workspace_state`, `missing_privacy_guard`)
- **Required action** — what needs to happen to resolve the block
- **Severity** — critical, high, or medium
- **Resume hint** — how to proceed after fixing
- **Outputs allowed** — which output modes remain safe (e.g., `["internal"]` only)

Safety blocks affecting only external or public outputs do not stop all internal-review work. Safe internal work continues while external/public outputs remain blocked.

## Output Safety

All generated outputs are marked "Draft for human review" until explicitly approved. The suite:

- Blocks unsafe requests that would cause harm
- Blocks external-facing output containing direct identifiers or unsuppressed small cells
- Refuses to remove necessary caveats or fabricate donor requirements
- Distinguishes client-safe, external-safe, internal-review, and blocked output status

## Consent and Sensitive Data

- Sensitive categories (GBV, child protection, health status, caste, tribe, ethnicity, etc.) require documented consent
- The suite refuses to infer sensitive attributes from names, photos, appearance, addresses, or location clues
- Small-cell suppression hides counts below the configured threshold
- Complementary suppression prevents reverse calculation of suppressed values
- Specialist review is required when sensitive or weak-evidence contexts arise

## Package ZIP Boundary

When zipping the `gesi-review-suite/` folder for upload or distribution:

1. **Never include runtime workspace data** — session data contains sensitive participant information
2. The `workspace/` directory should contain only `.gitkeep`, `README.md`, and `workspace_schema.json`
3. Run `python3 gesi-review-suite/scripts/zip_package_check.py gesi-review-suite` before zipping
4. The script hard-fails (exit code 2) if session data is detected

## QA Verification of Safety Controls

The quality assurance runner (qa_runner.py) automatically verifies that safety controls have been correctly applied throughout the pipeline before any output is delivered. The QA checks relevant to data safety are:

- **Suppression carry-through:** QA scans every output file and confirms that cells below the suppression threshold are labelled with the suppression notice rather than showing a raw count.
- **Identifier absence:** QA scans all output text for personal identifiers using the same PII pattern library as the privacy guard. Any match is a hard failure that blocks delivery.
- **Internal-only field non-exposure:** QA confirms that fields categorised as internal-only during the privacy guard stage do not appear in the client-safe outputs or the public dashboard view.

If the QA runner reports a hard failure related to a safety check, the output must not be distributed. Resolve the issue by re-running the relevant stage or by correcting the source data, then re-run QA.

A QA hard fail on any safety-related check means that personal data or unsuppressed small cells may be visible in an output. Do not remove the QA warning or bypass the QA gate. Re-run the pipeline after correcting the issue.

---

## Escalation Procedures

When a hard stop is triggered:

1. Read the blocked-state message for the reason and required action
2. Do not attempt to bypass the safety gate
3. If the block relates to privacy, run the privacy guard before continuing
4. If the block relates to QA, run quality review before final delivery
5. If unsure, involve a GESI or safeguarding specialist before proceeding

---

*Eyekyam Risk Resolutions — GESI Review Suite v1.0.0*

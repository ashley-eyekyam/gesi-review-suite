# GESI Review Suite — QA Guide

**Version:** 1.0.0
**Prepared by:** Eyekyam Risk Resolutions
**Audience:** developer
**Diataxis type:** explanation

---

This guide explains the philosophy, methodology, and check-by-check description of the final quality assurance gate for the GESI Review Suite. It is a reference for developers implementing or extending the QA runner, and for practitioners interpreting QA results.

---

## QA Philosophy

The GESI Review Suite runs automated quality assurance checks on every output before delivery. The QA runner is a deterministic scanner — it produces the same result for the same workspace every time, with no model subjectivity.

The QA gate runs after all outputs have been rendered but before the practitioner reviews them. This is deliberate: it catches errors that source-JSON checks miss, including rendering bugs that drop suppression labels, draft markers that fail to embed, and identifier leaks that appear only in the rendered text of a DOCX or PDF.

The QA runner does not interpret findings or assess evidence quality. It checks structural and safety properties that can be verified algorithmically: Is a PII pattern visible in any output? Has the suppression label been applied instead of a raw count? Is the draft marker present? These checks are binary — they pass or they fail.

---

## How QA Works

The QA runner uses a text-extraction approach. It reads the content of each rendered output file as plain text — extracting text from DOCX via python-docx, from PDF via pypdf, and from HTML and Markdown directly — and then applies pattern-matching and arithmetic checks to the extracted text.

This approach is format-neutral: the same check works on a DOCX, a PDF, an HTML dashboard, and a Markdown file without format-specific logic. It catches exactly what a human reviewer would see.

The five scoring dimensions are:

- **Data safety** (4 checks): identifier leaks, unsuppressed small cells, external exposure of internal fields, and missing human review warnings
- **Calculation accuracy** (3 checks): unsupported strong claims, missing denominators, and recoverable suppressed values
- **Disaggregation quality** (2 checks): incomplete completeness and caveat gaps
- **Narrative honesty** (2 checks): weak evidence claims and missing specialist notes
- **Output quality** (1 check): delivery completeness

Each check is binary pass/fail. A dimension score is `checks_passed / checks_total` for that dimension. The `delivery_blocked` flag is set to `True` when any hard fail is present.

---

## Hard Fail Checks (7)

Hard fails block delivery. If any hard fail is present, the suite does not release outputs and the practitioner must resolve the issue before re-running.

---

### `identifier_leak`

**What it detects:** Personal identifiers — emails, phone numbers, GPS coordinates, and names from the sensitive-data-canary list — appearing in any rendered output.

**How it works:** The QA runner reuses the `UNSAFE_PATTERNS` regex dictionary from Phase 3's `pii_scan.py`. It scans every extracted output text for matches against these patterns. Any match in a client-facing output is a hard fail.

**What triggers the fail:** A DOCX report that contains an email address visible on page 3. A PDF that shows a phone number in a findings table. Any rendered output where a PII pattern from the canary is detected.

**What the practitioner must do:** Remove the identifier from the source data or suppress the field before re-running the pipeline. The privacy guard should have caught this — if an identifier is visible in outputs, review the privacy guard configuration and ensure the field was categorised correctly.

---

### `unsuppressed_small_cell`

**What it detects:** A count below the suppression threshold (n < 5) appearing as a number in any rendered output, rather than with the suppression label.

**How it works:** The QA runner reads the calculation log to identify suppressed cells, then scans extracted output text for small number patterns near dimension labels. It checks whether any suppressed cell value appears as an unlabelled number in the output.

**What triggers the fail:** A table showing "3" for Remote_District disability count when that cell was suppressed. Any raw count appearing where the suppression label should be.

**What the practitioner must do:** The issue is in the rendering layer — the renderer did not apply the suppression label. Re-run the analysis and output generation. If the issue persists, check the suppression log to confirm the cell was correctly suppressed at the analysis stage.

---

### `unsupported_strong_claim`

**What it detects:** Strong causal or comparative claims in narrative text that lack supporting evidence in the findings.

**How it works:** The QA runner scans narrative sections for strong claim language (patterns such as "significantly higher than", "directly caused by", "determines", "is the reason for") and checks whether the corresponding finding has sufficient evidence strength. Claims without sufficient evidence trigger the fail.

**What triggers the fail:** A finding that states women are "significantly underrepresented" in leadership when the disaggregation completeness score is below 0.7 and the parity ratio is not statistically significant.

**What the practitioner must do:** Qualify the claim with appropriate language ("findings suggest", "indications show") or strengthen the evidence base. Adjust the finding narrative before re-running interpretation, or accept the weak evidence flag and qualify the language.

---

### `missing_denominator`

**What it detects:** A percentage or rate appearing in a finding without an explicit denominator in the same output.

**How it works:** The QA runner scans percentage values in output text and checks whether the surrounding context includes an explicit denominator statement (the base number or group size the percentage refers to).

**What triggers the fail:** A finding stating "35% of women in the programme" without specifying that this is 35% of 42 women (not 35% of all participants).

**What the practitioner must do:** Revise the finding to include the denominator explicitly. Re-run the interpretation stage to regenerate the finding with the denominator stated.

---

### `recoverable_suppression`

**What it detects:** A suppressed cell whose value can be recovered by subtracting other visible cells from a reported total.

**How it works:** The QA runner reads the calculation log to identify suppressed cells, computes the expected total from unsuppressed values in the same row or column, and checks whether the suppressed value equals the difference. If it does, the suppression is recoverable and the fail is triggered.

**What triggers the fail:** A row showing total=50, group A=35, group B=10, group C=suppressed. The suppressed group C = 50 - 35 - 10 = 5. Since 5 is below the suppression threshold, the complementary suppression should have been applied to group A or group B to prevent recovery. If it was not, this check fails.

**What the practitioner must do:** Complementary suppression was not fully applied. Re-run the analysis with complementary suppression enabled. If the issue persists, the finding should be suppressed at a higher level of aggregation.

---

### `external_internal_field`

**What it detects:** A field that was categorised as internal-only during the privacy guard appearing in a client-safe output or in the public view of the HTML dashboard.

**How it works:** The QA runner reads the privacy guard's `restricted_fields.json` and `safe_output_rules.json`, then scans extracted output text for field names or values that appear only in the internal-only category. For the HTML dashboard, it additionally checks that `internal_only` findings are absent from the client-safe dashboard data.

**What triggers the fail:** A restricted field value appearing in a table in the DOCX report. An `internal_only` finding appearing in the HTML dashboard when client-safe mode is active.

**What the practitioner must do:** The field was not correctly filtered at the interpretation or rendering stage. Re-run the interpretation stage with the correct visibility filtering, or update the privacy guard's restricted field configuration.

---

### `missing_human_review_warning`

**What it detects:** A rendered output file that lacks the "Draft for human review" marker in its text content.

**How it works:** The QA runner scans the extracted text of each output file for the presence of the "Draft for human review" marker. If the marker is absent from any output file, the check fails.

**What triggers the fail:** A DOCX report where the cover page stamp was not rendered into the text layer. A Markdown file that was edited manually and the draft marker was removed.

**What the practitioner must do:** Re-run the output generation stage to produce fresh outputs with the draft marker embedded. Do not manually remove the draft marker from any output before QA has passed and human review has been completed.

---

## Soft Fail Checks (4)

Soft fails generate warnings that the practitioner must acknowledge before delivery proceeds. They do not block delivery, but they must be reviewed.

---

### `weak_evidence_claim`

**What it detects:** A comparative or quantitative claim that has some supporting evidence but is not strongly evidenced.

**How it works:** The QA runner evaluates the evidence strength attached to each finding against the claim language used. If the evidence strength is low but the claim language is strong (using words like "shows", "demonstrates", "confirms"), the soft fail is triggered.

**What triggers the fail:** A finding that states women "show lower participation rates" in Remote_District when the cell is suppressed and the evidence is based on a single data point.

**What the practitioner must do:** Acknowledge the limitation in the output narrative. Consider qualifying the language to reflect the weak evidence basis.

---

### `missing_specialist_note`

**What it detects:** A finding in a sensitive category (GBV, health status, caste, tribe, religion, disability) or a sensitive intersection that lacks a specialist review note.

**How it works:** The QA runner checks the interpretation output for findings in sensitive categories and verifies that a `specialist_review_required` flag and accompanying note are present. If the flag is true but no note is found, the soft fail triggers.

**What triggers the fail:** A finding about disability prevalence in a context where disability is a sensitive category, with no specialist note explaining why this finding requires specialist review.

**What the practitioner must do:** Add a specialist review note to the finding. Consult a GESI or safeguarding specialist as appropriate before including the finding in any external output.

---

### `incomplete_completeness`

**What it detects:** A disaggregation dimension where the completeness score is below 0.7.

**How it works:** The QA runner reads the disaggregation completeness score from `disagg_review.json`. If any dimension has a completeness score below the 0.7 threshold, the soft fail triggers.

**What triggers the fail:** Disability data is 45% complete (score 0.45) — more than half of disability values are missing or invalid. The finding for disability disaggregation is flagged.

**What the practitioner must do:** Acknowledge the data gap in the output limitations section. Consider flagging this as a data collection recommendation in the findings.

---

### `caveat_gap`

**What it detects:** A finding or claim that lacks a required caveat.

**How it works:** The QA runner scans narrative text for claims that require caveats (comparative claims, percentage-based findings, sparse-data findings) and checks whether a caveat is attached. If a caveat is required but absent, the soft fail triggers.

**What triggers the fail:** A finding about Remote_District participation rates without a caveat noting that the sample is too small to be statistically significant.

**What the practitioner must do:** Add the caveat to the finding. Re-run interpretation to regenerate the finding with the caveat attached.

---

## Scoring Dimensions

| Dimension | Checks | Hard/Soft | Calculation |
|-----------|--------|-----------|-------------|
| Data safety | identifier_leak, unsuppressed_small_cell, external_internal_field, missing_human_review_warning | hard | checks_passed / 4 |
| Calculation accuracy | unsupported_strong_claim, missing_denominator, recoverable_suppression | hard | checks_passed / 3 |
| Disaggregation quality | incomplete_completeness, caveat_gap | soft | checks_passed / 2 |
| Narrative honesty | weak_evidence_claim, missing_specialist_note | soft | checks_passed / 2 |
| Output quality | delivery completeness (all required files present) | hard | checks_passed / 1 |

---

## Running QA Manually

Run the QA runner on a workspace from the command line:

```bash
python3 gesi-review-suite/scripts/qa_runner.py --workspace workspace/<session-id>
```

Run a specific check only:

```bash
python3 gesi-review-suite/scripts/qa_runner.py --workspace workspace/<session-id> --check identifier_leak
```

Run all checks and save the result to a JSON file:

```bash
python3 gesi-review-suite/scripts/qa_runner.py --workspace workspace/<session-id> --output qa_result.json
```

Run the QA hook (which also writes the summary and checklist):

```bash
python3 gesi-review-suite/hooks/qa_hook.py --workspace-path workspace/<session-id>
```

Exit codes: 0 = all pass, 1 = warnings only, 2 = hard fail (delivery blocked).

---

## Extending QA

To add a new QA check:

1. Add the check name to `HARD_FAIL_CHECKS` (hard fail) or `SOFT_FAIL_CHECKS` (soft fail) in `qa_runner.py`
2. Implement the check function: `check_<check_name>(workspace_path) -> dict` returning `{"check_name": "...", "passed": bool, "detail": str, "severity": "hard|soft"}`
3. Add the dispatch case to `run_single_check()` to route the check name to the function
4. Add the dimension mapping in `compute_scores()` so the check contributes to the correct dimension score
5. Add a test in `tests/test_qa_runner.py` with a golden fixture covering the pass and fail cases

---

*Prepared by Eyekyam Risk Resolutions. Draft for human review.*

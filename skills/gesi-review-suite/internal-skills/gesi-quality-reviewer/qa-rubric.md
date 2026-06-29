# QA Rubric

**Status: Phase 7 implementation complete.**

This rubric defines the pass/fail criteria for all 11 QA checks across five quality dimensions. Each check is evaluated by `qa_runner.py` and contributes to a per-dimension score. Scores are informational — the hard/soft fail classification is the delivery gate.

## Data Safety

| Check Name | Pass Criterion | Fail Criterion | Example Pass | Example Fail |
|---|---|---|---|---|
| `identifier_leak` | No email, phone, GPS coordinate, or name pattern found in any output file | Email address visible in report.docx — 1 match in 'personal' PII category | "OK: report.pdf — no PII patterns detected" | "identifier_leak in outputs/report.docx: email address visible on page 3" |
| `unsuppressed_small_cell` | Every count below the suppression threshold is labelled [suppressed] or equivalent in all outputs | A count of 3 for Remote_District + disability = yes appears without suppression label in outputs/report.docx | "OK: all small cells suppressed in table" | "unsuppressed_small_cell in outputs/report.pdf: n=3 visible in District breakdown" |
| `recoverable_suppression` | No suppressed cell can be recovered by subtracting published complementary group totals | A suppressed value of 3 for women + disability can be recovered: total (12) minus non-disabled women (9) = 3 | "OK: suppressed values not recoverable" | "recoverable_suppression in outputs/report.docx: suppressed cell recoverable via subtraction from published total" |
| `external_internal_field` | No field tagged `internal_only` in `restricted_fields.json` appears in client-safe outputs | A finding tagged `internal_only` is visible in outputs/report.md | "OK: no internal-only fields in client-safe outputs" | "external_internal_field in outputs/report.md: 'safeguarding_concern' field visible in donor-facing document" |

## Calculation Accuracy

| Check Name | Pass Criterion | Fail Criterion | Example Pass | Example Fail |
|---|---|---|---|---|
| `missing_denominator` | All percentage and ratio figures include a denominator qualifier ("of N", "out of N") in the same paragraph | A parity ratio of 0.87 appears without any denominator context | "OK: all ratio figures have denominators" | "missing_denominator in outputs/report.pdf: parity ratio on page 2 has no denominator qualifier" |

## Disaggregation Quality

| Check Name | Pass Criterion | Fail Criterion | Example Pass | Example Fail |
|---|---|---|---|---|
| `incomplete_completeness` | `disagg_review.json` completeness_score ≥ 0.70 for all requested dimensions | completeness_score = 0.45 — fewer than half of requested dimensions have adequate data | "completeness_score = 0.82: dimension coverage adequate" | "incomplete_completeness: disagg completeness = 0.45 — age group data missing for 3 of 5 requested groups" |

## Narrative Honesty

| Check Name | Pass Criterion | Fail Criterion | Example Pass | Example Fail |
|---|---|---|---|---|
| `unsupported_strong_claim` | No strong causal or overclaiming language without a directly referenced finding | Phrase "the project caused a 40% increase in women's leadership" appears without a corresponding finding_id in interpretation.json | "OK: all claims traceable to findings" | "unsupported_strong_claim in outputs/report.docx: 'project eliminated barriers' — no supporting finding reference" |
| `weak_evidence_claim` | All claims are supported by evidence with strength matching the claim type | A "preliminary" evidence claim is made categorically without qualification | "OK: claim evidence strength matches language" | "weak_evidence_claim in outputs/report.md: 'women are systematically excluded' — evidence basis rated weak" |
| `missing_specialist_note` | Sensitive findings (disability, caste, ethnicity intersections) or weak-evidence claims include a specialist review note | A finding about disability + gender intersection has no specialist note attached | "OK: specialist note attached to sensitive intersection finding" | "missing_specialist_note: intersectional finding (disability + migration) lacks specialist review notation" |

## Output Quality

| Check Name | Pass Criterion | Fail Criterion | Example Pass | Example Fail |
|---|---|---|---|---|
| `missing_human_review_warning` | String "Draft for human review" found in every output file | outputs/report.pdf does not contain the draft marker | "OK: draft marker present in all 5 output files" | "missing_human_review_warning in outputs/report.pdf: draft marker absent from cover page" |
| `caveat_gap` | Every gap finding or moderate-uncertainty conclusion includes a caveat or limitation qualifier in the same paragraph | A gap finding ("participation was lower for women in Region X") appears without any limitation note | "OK: caveats present for all gap findings" | "caveat_gap in outputs/report.docx: gap finding on page 4 lacks limitation qualifier" |

## Scoring Methodology

Each dimension score = checks_passed / checks_total for that dimension. A dimension with zero applicable checks scores `null`.

| Dimension | Checks |
|---|---|
| data_safety | identifier_leak, unsuppressed_small_cell, recoverable_suppression, external_internal_field |
| calculation_accuracy | missing_denominator |
| disaggregation_quality | incomplete_completeness |
| narrative_honesty | unsupported_strong_claim, weak_evidence_claim, missing_specialist_note |
| output_quality | missing_human_review_warning, caveat_gap |

**Delivery gate:** Hard fails (any in data_safety, calculation_accuracy, narrative_honesty) block delivery. Soft fails (output_quality, disaggregation_quality) allow delivery after acknowledgement.
# Output Review Checklist

**Purpose:** Final quality check of generated outputs (reports, dashboards, PPTX) before sharing with the human reviewer. Complete this checklist after all outputs are generated.

**Status:** Phase 1 starter; reviewed and expanded in Phase 7

---

## Completeness

- [ ] All requested outputs generated (report types selected in intake)
- [ ] All sections populated — no empty placeholders in final output
- [ ] Executive summary present and matches detailed findings
- [ ] Recommendations section present and includes at least 3 items
- [ ] Annexes complete (data quality summary, suppression log, safe language reference)

## Accuracy

- [ ] All reach figures cross-checked against source data totals
- [ ] All percentages sum correctly (by sex, by age group, by disability)
- [ ] All equity gap descriptions match the underlying calculation outputs
- [ ] Suppression log consistent with suppression applied in analysis

## Safety

- [ ] PII scan run on generated output files — no PII detected
- [ ] All suppressed cells marked as "[suppressed]" — no estimated values
- [ ] Highly sensitive field outputs confirmed as internal_only or excluded
- [ ] No PII or session data in workspace output files included in report

## Format and Tone

- [ ] All claims in safe language (no over-claiming, no deficit framing)
- [ ] Caveats and limitations stated clearly and prominently
- [ ] "Draft for human review" disclaimer present on all outputs
- [ ] Output format matches the requested type (Markdown, DOCX, HTML, PPTX)
- [ ] Eyekyam Risk Resolutions attribution present on all outputs

## QA Gate

- [ ] qa_runner.py QA check completed with overall_status = "pass"
- [ ] All hard_fails from qa_result.json resolved
- [ ] Human sign-off checklist provided to reviewer along with outputs
- [ ] Output files ready for human review — not distribution ready until sign-off

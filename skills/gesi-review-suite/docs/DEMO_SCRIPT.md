# GESI Review Suite: Sector-Agnostic Demonstration

**Version:** 1.0.0
**Prepared by:** Eyekyam Risk Resolutions
**Audience:** programme staff, MEAL officers, gender analysts
**Diataxis type:** tutorial

---

This walkthrough takes you through a complete GESI review using the included sector-agnostic sample dataset. By the end you will have seen all major stages of the pipeline, including a caveated attendance analysis, disability suppression in a sparse district, leadership representation findings, and a donor-ready summary marked as draft for human review. No other software is required beyond Claude Desktop with the GESI Review Suite uploaded.

---

## What You Will Need

- Claude Desktop with the GESI Review Suite uploaded and activated
- No other software or external services required
- The sector-agnostic sample dataset is included in the bundle at `assets/sample-data/sector-agnostic-demo.csv` and does not need to be downloaded separately

The sector-agnostic dataset contains 85 programme participants across 24 fields including sex, age group, disability status, location, district, livelihood group, and programme outcome indicators.

---

## Step 1: Start the Demonstration

Open Claude Desktop in a new conversation. Type the activation phrase to start the GESI Review Suite. The orchestrator will greet you and ask whether you would like to start a new review or resume an existing session.

Select **new review**. The orchestrator will ask which dataset to use. Enter or select the path for `sector-agnostic-demo.csv` from the bundle's assets directory. The orchestrator will confirm the file has been loaded and begin the intake questions.

---

## Step 2: Complete Intake

The orchestrator asks the following questions for the demonstration. Answer each as shown:

- **Purpose:** equity gap review
- **Sector:** multi-sector demonstration
- **Geography:** district-level
- **Dimensions to select:** sex and gender, disability status, age group, location
- **Outputs to request:** DOCX report, Markdown report, HTML dashboard

When the orchestrator shows the full intake summary, confirm all answers are correct and confirm that you are happy to proceed.

---

## Step 3: Privacy Gate

The privacy guard runs automatically. It scans the dataset for personal identifiers and applies suppression rules. The sample dataset includes a `participant_id` column. The suite notes this as an identifier column, does not include it in any outputs, and flags it for internal review.

Expected output: the privacy gate passes with one informational note confirming that the `participant_id` column has been noted as an identifier and excluded from analysis. No hard stop occurs in the demonstration.

---

## Step 4: Review Mapping Confirmations

The orchestrator asks you to confirm field mappings for two or three key fields. For the demonstration:

- For `disability_functioning`, confirm the suggested mapping to the disability disaggregation dimension. The field uses yes/no values which map directly.
- For `remote_location` or equivalent district field, confirm the suggested mapping to the location dimension. The field uses district names including Remote_District.
- Confirm the mapping for any additional fields the orchestrator highlights.

The orchestrator will show the confirmed mappings and proceed to the analysis stage.

---

## Step 5: Analysis Results

The analysis stage produces disaggregated findings across all selected dimensions. In the demonstration, expect the following findings in plain terms:

**Attendance analysis by sex and disability status:** The dataset shows participation rates for female and male participants, with separate analysis for participants with and without a disability. Counts and percentages are shown for each group.

**Remote_District suppression:** The dataset contains sparse data for Remote_District. Three participants in this district have a disability. Because three is below the suppression threshold of five, the Remote_District disability cell is suppressed in all outputs. The suppression label appears in place of the count.

**Leadership representation:** The analysis shows the gender composition of participants in leadership roles. The dataset contains a `leadership_role` field; the analysis disaggregates committee membership and leadership positions by sex.

**Age group breakdown:** Participation and outcome data are broken down by the five-year age bands present in the dataset.

---

## Step 6: Review the Outputs

Three output files are produced in your workspace:

**DOCX report:** A formatted report with cover page, disaggregated findings, suppression notices, and a limitations section. The cover page carries the Eyekyam Risk Resolutions logo and a "Draft for human review" stamp. The suppression notice in the Remote_District section explains that a cell has been suppressed because the group size is below the reporting threshold.

**Markdown report:** The same content in plain text format, with suppression labels shown as text rather than formatted table cells.

**HTML dashboard:** An interactive dashboard showing bar charts for each disaggregation dimension. The Remote_District disability cell in the dashboard is labelled with the suppression notice, not a number. Use the filter panel to explore the data by district, age group, or disability status. Internal-only findings do not appear in the dashboard.

---

## Step 7: QA Gate

The QA runner automatically checks all outputs before delivery. Expected result: all 11 checks pass, exit code 0. The QA summary shows all five scoring dimensions at PASS. A final review checklist is generated in your workspace for you to sign off before distributing any outputs.

---

## What You Have Demonstrated

By completing this walkthrough you have seen:

1. **Attendance analysis:** disaggregated participation counts by sex and disability status, with percentages and parity indicators
2. **Completion analysis:** programme completion rates disaggregated by the selected dimensions
3. **Disability suppression in Remote_District:** a cell with fewer than five participants suppressed to protect individual privacy, with the suppression label visible in all outputs
4. **Leadership representation:** gender composition of participants in committee and leadership roles
5. **Remote grant access:** disaggregated access indicators showing participation differences by location
6. **Missing disability data note:** the suite notes where disability information is absent and flags this for specialist review
7. **Safe and internal dashboard distinction:** the client-safe dashboard view excludes internal-only findings; the safety panel lists those findings for internal use only
8. **Donor-ready wording:** all outputs use appropriate qualifiers, caveated language, and "Draft for human review" status markers

These eight demonstration outcomes map to the QA-09 demonstration requirements for the GESI Review Suite.

---

*Prepared by Eyekyam Risk Resolutions. Draft for human review.*

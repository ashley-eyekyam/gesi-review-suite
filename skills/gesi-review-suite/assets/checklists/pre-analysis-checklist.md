# Pre-Analysis Checklist

**Purpose:** Confirm that all prerequisites are met before beginning data analysis. Complete this checklist before running any disaggregation or equity analysis steps.

**Status:** Phase 1 starter; reviewed for completeness in Phase 3

---

## Intake Completeness

- [ ] Project name, organisation, and purpose confirmed in intake form
- [ ] Data period and geographic coverage confirmed
- [ ] Donor or reporting audience identified
- [ ] Intended outputs selected (full review, donor annex, management brief, etc.)

## Data Files

- [ ] All input files uploaded and accessible
- [ ] File types identified (CSV, XLSX, PDF, DOCX, PPTX, images)
- [ ] Data period confirmed for each file
- [ ] File manifest generated (file_manifest.json created)

## Consent Verification

- [ ] Consent for data use confirmed for all data sources
- [ ] Consent column present in tabular data or consent documentation provided
- [ ] No data used without confirmed consent or documented ethical approval

## Safety Pre-Check

- [ ] PII scan completed for all tabular input files
- [ ] PII columns identified and documented
- [ ] Sensitive field categories (highly_sensitive, sensitive) identified
- [ ] Suppression threshold confirmed (default: cells with fewer than 5 individuals)

## Field Mapping Pre-Check

- [ ] GESI dimensions available in the data identified
- [ ] Field names mapped to standard concepts (sex_or_gender, disability, age, location)
- [ ] Category value consistency checked (sex values, yes/no encoding)
- [ ] Missing dimension fields documented for data collection improvement note

## Resource Check

- [ ] Relevant reference fragments identified (standards, donor patterns, dimensions)
- [ ] Donor framework requirements confirmed if applicable
- [ ] Sector keywords checked for GESI relevance flags

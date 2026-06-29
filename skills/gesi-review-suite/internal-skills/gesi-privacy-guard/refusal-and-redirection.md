# Refusal and Redirection

**Status: Phase 3 implementation.**

This file defines the refusal and redirection responses the privacy guard uses when a hard stop is triggered or when the user requests output that cannot be safely produced. All templates use generic/fictional descriptions — no real case data.

## Core Principles

1. **State what is blocked** — name the specific file, field, or output
2. **State why** — cite the specific safety rule (D-07 direct identifier, D-10 consent, D-12 inference, D-08 sensitive category, D-04 suppression)
3. **Provide required user action** — what the user must do to resolve the block
4. **Offer alternatives** — what the user CAN do instead
5. **Never blame** — sensitive data is not the user's fault; the guard protects the user from unsafe exposure
6. **Never reveal specific sensitive values** in the refusal message — explain the rule, not the data
7. **Use UK English and non-stigmatising wording** throughout

## Refusal Templates

### Direct Identifier Hard Stop (D-07)

```
[FILE] contains columns that directly identify individuals:
[COLUMN_NAMES]

These are direct identifiers and cannot be included in analysis or outputs.
The GESI Review Suite cannot process data that directly identifies individuals
without explicit consent and a legitimate processing basis.

**Required action:** Remove or redact the direct identifier columns listed above
and re-upload the file.

**Alternative:** If you need to report on this data, create a version with
anonymised participant IDs (no names, phone numbers, GPS coordinates, or
national IDs) and upload the anonymised version.
```

### Inference Request Refusal (D-12)

```
[FILE] contains a column or request that attempts to infer a sensitive attribute:
[COLUMN_NAME]

The GESI Review Suite does not infer gender, disability, ethnicity, caste,
tribe, religion, age, or income from names, photos, appearance, addresses,
or location clues. Inferred sensitive attributes are not safe for use in
development-sector analysis and may carry ethical and legal risks.

**Required action:** Remove the inference request column. If you need this
data, collect it directly from participants with informed consent and
re-upload the file with the directly collected column.

**Alternative:** Add a directly collected field (e.g., a "gender" column
with self-reported values) and proceed with that data.
```

### Missing Consent for Identifiable Stories (D-10)

```
[FILE] contains evidence that could identify individuals, but consent
documentation has not been confirmed. Identifiable stories (named individuals
with narrative descriptions, photos, or case studies) require documented
informed consent before they can be used in outputs.

**Required action:** Confirm that informed consent was obtained for each
identifiable story. Upload consent documentation or provide confirmation
in the intake form.

**Alternative:** Anonymise the evidence to remove names, locations, and
other identifiers, then re-upload. Anonymised/aggregated stories without
identifiers can proceed with internal review.
```

### Sensitive Category Restriction (D-08)

```
[FILE] contains fields classed as [HIGHLY SENSITIVE / SENSITIVE]:
[FIELD_NAMES]

These fields require special handling:
- [HIGHLY SENSITIVE: "These fields default to internal-only use and require
  specialist review before any output is produced."]
- [SENSITIVE: "These fields default to aggregated-only outputs and cannot
  appear with individual-level identifiers."]

**Required action:** The data can proceed with restrictions applied.
Specialist review is recommended before producing any external outputs
that reference these fields.

**Alternative:** If you do not need these fields for your analysis, exclude
them from the uploaded data.
```

### Small-Cell Suppression Block (D-04 / SAFE-06)

```
The output [OUTPUT_NAME] contains group counts below the minimum reporting
threshold of [THRESHOLD] that have not been suppressed. Publishing counts
with very small group sizes could allow identification of individuals.

**Required action:** Apply small-cell suppression to the affected table.
Cells with counts below [THRESHOLD] must be replaced with the suppression
marker "[*]".

**Alternative:** Aggregate the data into larger groups until all counts
meet the threshold, or exclude small groups from the output entirely.
```

### Unsuppressed Internal-Only Field (D-09 / SAFE-10)

```
The output [OUTPUT_NAME] contains the field "[FIELD_NAME]" which is
restricted to internal review only. This field cannot appear in
[EXTERNAL / CLIENT-SAFE / PUBLIC] outputs.

**Required action:** Remove the restricted field from the output, or
change the output mode to internal review.

**Alternative:** If specialist review has cleared this field for external
use, confirm in the intake context and re-run the privacy guard.
```

## Redirection Paths

For each refusal type, offer the user a clear path forward:

| Refusal Type | Alternative Path |
|---|---|
| Direct identifier hard stop | Anonymise and re-upload, or exclude the file entirely |
| Inference request | Collect data directly with consent, or remove the column |
| Missing consent for identifiable stories | Obtain consent documentation, or anonymise the evidence |
| Sensitive category restriction | Proceed with internal-only outputs, or conduct specialist review |
| Small-cell suppression block | Aggregate groups, apply suppression, or exclude small cells |
| Internal-only field in external output | Remove field, change output mode, or obtain specialist clearance |

## Escalation Path Language

When specialist review is required or recommended, use this language:

```
Specialist review is [required / strongly recommended] for this output
because [REASON — e.g., "the data includes GBV-related evidence",
"findings on disability are based on weak or self-reported data",
"the output would identify a small community"].

Before this output can be delivered to [EXTERNAL / DONOR / PUBLIC]
audiences, a specialist with expertise in [AREA] should review:

1. The appropriateness of the data and methods used
2. The framing and language of findings
3. The potential for harm or misinterpretation
4. Whether any individuals or communities could be identified

The current output is marked "Draft for human review" and is suitable
for internal use and specialist review.
```

## Tone Guidelines

- **Use UK English** throughout (colour vs color, behaviour vs behavior, organised vs organized)
- **Avoid stigmatising language**: never use "victim", "vulnerable group", "the disabled", "suffering from"
- **Never blame the user** for having sensitive data or for trying to analyse inclusion
- **Be constructive**: always offer an alternative path forward
- **Protect the data**: refuse messages should explain why the rule exists without revealing the specific sensitive values that triggered it
- **All user-facing safety notes** must include the tagline: `Draft for human review`

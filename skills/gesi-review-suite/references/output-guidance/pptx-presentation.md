---
id: "KB-OUT-PPTX"
title: "PPTX Client Presentation Output Guidance"
source_name: "PRD GESI Review Suite"
source_year: ""
last_reviewed: "2026-06-25"
volatile: true
applies_to:
  dimensions: ["sex-and-gender", "age", "disability"]
  outputs: ["pptx-presentation"]
  use_cases: ["donor-reporting", "equity-gap-review"]
scope: "global"
summary: "The PPTX Presentation is a slide deck output for presenting GESI findings to programme teams, management, donors, or community stakeholders. It requires a schema-valid deck manifest before rendering. Slides must use Eyekyam branding and must include 'Draft for human review' on the title slide. starter; source validation pending"
when_to_use: "When GESI findings need to be presented at a stakeholder meeting, learning event, or donor review; when a visual presentation format is more appropriate than a written report; when the audience includes stakeholders who engage better with visual evidence"
how_to_use: "Generate from the deck manifest JSON (deck_manifest.schema.json); select slides appropriate to the audience (executive summary, key findings, recommendations); ensure visualisations are accessible (high contrast, data labels, text alternatives); confirm 'Draft for human review' label on title slide; do not generate without a schema-valid JSON source model"
cautions:
  - "starter; source validation pending"
  - "Never generate without a schema-valid deck manifest (deck_manifest.schema.json)"
  - "Never generate before QA passes"
  - "Slides must carry 'Draft for human review' label on the title slide — this cannot be removed"
  - "Sensitive findings must be handled with care — GBV findings should never appear in presentations to mixed or unvetted audiences"
do_not_use_for:
  - "Generating without a schema-valid deck manifest"
  - "Generating before QA passes"
  - "Presenting GBV or highly sensitive findings in presentations to non-specialist audiences"
related_fragments: ["KB-OUT-FULL-REVIEW", "KB-OUT-DONOR-ANNEX", "KB-LANG-DONOR-TONE"]
status: "starter"
---

# PPTX Client Presentation Output Guidance

The PPTX Presentation output is a slide deck for communicating GESI findings visually to programme teams, management, donors, or community stakeholders. Unlike the written report formats, the presentation format requires careful selection of key messages, strong visual design, and audience-appropriate language — complex statistical findings may need to be translated into accessible charts or infographics.

The presentation is generated from a deck manifest (deck_manifest.schema.json), which specifies the slide content, data visualisations, and key messages in a structured format. This ensures that slides are traceable to the underlying analysis and consistent with the full review report. The manifest approach also enables generation of multiple presentation variants from the same source data — a detailed version for a technical audience and a summarised version for a community meeting.

All PPTX presentations must carry Eyekyam branding (colours, fonts, logo) and the "Draft for human review" label on the title slide. This label cannot be removed — it signals to the audience that the content requires expert confirmation before being cited or acted upon. Slides containing sensitive data (disability rates, equity gaps in sensitive dimensions) should be reviewed by a specialist before the presentation is shared with any audience.

> **CAUTION:** This fragment is a starter. Source validation against the original standard/document is required before treating this summary as authoritative.

# Indicator Taxonomy

**Status: implemented in Phase 3.**

This file defines the taxonomy of GESI indicators used by the indicator mapper to classify available data fields. The taxonomy provides a structured hierarchy of indicator categories, each with its standard definition, the field types required to calculate it, the calculation method reference, and applicable dimensions for disaggregation. The taxonomy aligns with the reference fragments in `references/indicator-library/`.

## Generic Indicator Types (per MAP-06)

### Reach and Participation (access / count)
- **Definition**: Total count of individuals reached, or rate of active participation in programme activities.
- **Field requirement**: Participant count or row-level data with `attended_activity` or equivalent binary/count field.
- **Denominator**: Target population or enrolled population.
- **Uncertainty flag**: `unclear_denominator` if no explicit denominator field is detected.

### Access
- **Definition**: Proportion of a target group who received a specific service, grant, or resource.
- **Field requirement**: `received_service` or equivalent binary field with denominator.
- **Uncertainty flag**: `unclear_denominator` if denominator is absent.

### Completion
- **Definition**: Rate of programme completion or graduation.
- **Field requirement**: `completed` or `graduated` binary flag with enrolled population as denominator.
- **Uncertainty flag**: `unclear_denominator` if enrolled population is unavailable.

### Retention
- **Definition**: Rate of continued participation over a defined period.
- **Field requirement**: `retained` or `ongoing` flag with starting cohort as denominator.

### Outcome
- **Definition**: Change in score, status, or behaviour between baseline and endline.
- **Field requirement**: Baseline and endline paired fields or pre/post scores.
- **Uncertainty flag**: `uncalculable_indicator` if paired baseline/endline data is absent.

### Satisfaction
- **Definition**: Satisfaction rate or mean satisfaction score.
- **Field requirement**: Satisfaction survey responses with rating or binary satisfaction field.

### Leadership and Decision-Making
- **Definition**: Proportion of leadership roles held by specific groups.
- **Field requirement**: `committee_member`, `leadership_role`, or `decision_making` flag with total positions as denominator.

## No-Invention Rule (MAP-08)

The indicator mapper must **never**:
- Invent denominators, donor requirements, or unsupported calculation standards.
- Fabricate a donor alignment where no reference fragment matches.
- Map an indicator to a generic type when the field's purpose is unclear.

All ambiguous or unsupported mappings are flagged as MAP-07 uncertainty and surfaced as human questions requiring user review.

## Specialist Review

When indicator mapping involves sensitive categories (GBV, health status, caste, tribe, ethnicity, religion, disability), specialist review is required before the mapped indicator plan can proceed to analysis. User-facing mapping questions are marked as `Draft for human review`.

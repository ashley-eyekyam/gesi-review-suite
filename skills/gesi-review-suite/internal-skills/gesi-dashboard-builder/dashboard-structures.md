# Dashboard Structures

**Status: scaffolded; implementation belongs to Phase 6.**

This file defines the component structure for the standalone HTML dashboard. When fully implemented, these structures specify what chart types, table components, and narrative panels make up the dashboard, how they are ordered, what data source each component uses from the dashboard_state.json, and how client-safe and internal-review modes differ in the displayed components.

## TODO (Phase 6)

- [ ] Define client-safe dashboard structure: summary banner (programme name, review date, Draft for human review marker), key findings panel (top 3 findings), disaggregation charts by dimension (bar charts with suppressed data), recommendations summary table, data limitations panel
- [ ] Define internal-review dashboard structure: adds intersectional findings panel, internal-only findings panel, full recommendations with evidence basis, suppression log summary
- [ ] Define chart component specifications: chart type, required data fields from dashboard_state.json, axis labels, colour scheme from brand.yaml, accessibility requirements
- [ ] Define table component specifications: column headers, data source fields, suppression display format ("[suppressed — n < 5]"), totals row requirement
- [ ] Define narrative panel specifications: text content source from report JSON, caveat display format, human review note placement

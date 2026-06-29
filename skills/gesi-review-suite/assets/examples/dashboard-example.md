# Dashboard Example — Sector-Agnostic Demonstration

**Status:** Phase 1 skeleton; full example populated in Phase 7
**Purpose:** Annotated example of the standalone HTML dashboard showing client-safe and internal-review modes

---

## What This Example Shows

This example demonstrates the standalone HTML dashboard output generated from the `sector-agnostic-demo.csv` dataset. The dashboard is a self-contained HTML file that can be shared with clients (client_safe mode) or used internally (internal_review mode).

The example is designed to show:
- How the mode-switcher changes what data is visible between client-safe and internal views
- How disaggregation charts are rendered for each GESI dimension
- How suppressed cells are indicated without revealing suppressed values
- How equity gap summary cards are displayed
- How the dashboard handles missing data (incomplete dimensions)

---

## Dashboard Modes

### Client-Safe Mode

[TODO Phase 7: Populate with screenshot or rendered HTML description]

In client-safe mode:
- Aggregated figures only (no individual-level data)
- Suppressed cells shown as "[suppressed — cell count below reporting threshold]"
- Sensitive field disaggregations (disability, displacement) shown with additional caveats
- Download option: PDF export only

### Internal Review Mode

[TODO Phase 7: Populate with screenshot or rendered HTML description]

In internal review mode:
- All available disaggregations visible including dimensions with low completeness
- Data quality flags shown (completeness percentages per dimension)
- Suppression log accessible as expandable section
- Download options: PDF and source JSON

---

## Example Chart Descriptions

### Reach by Sex (Bar Chart)
[TODO Phase 7: Show example chart with fictional data from sector-agnostic-demo.csv]

### Reach by Age Group (Bar Chart)
[TODO Phase 7: Show example chart using broad_reporting bands]

### Reach by Disability (Pie/Donut Chart)
[TODO Phase 7: Show example with not_stated category included]

### Equity Gap Summary Cards
[TODO Phase 7: Show example gap cards with safe language claims]

---

*This example is a Phase 1 skeleton. Full content is populated in Phase 7 once the dashboard rendering pipeline is implemented in Phase 6.*

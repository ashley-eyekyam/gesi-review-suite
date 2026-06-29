# GESI Review Suite — Dashboard Guide

**Version:** 1.0.0
**Prepared by:** Eyekyam Risk Resolutions
**Audience:** programme staff, MEAL officers, gender analysts
**Diataxis type:** how-to

---

The standalone HTML dashboard is a single file that opens in any web browser without an internet connection. It contains aggregated and suppressed data only — no raw personal records, no direct identifiers, and no data that has not passed the privacy gate. The dashboard is designed for sharing with colleagues and stakeholders who need to review findings but do not need access to the full workspace.

---

## Opening the Dashboard

Locate the `gesi_dashboard.html` file in your workspace outputs folder. The file is typically found at `workspace/<session-id>/outputs/gesi_dashboard.html`. Open it by double-clicking the file or by opening it from your browser's File menu. No server, no internet connection, and no additional software are required.

---

## What the Dashboard Shows

The dashboard is organised into panels:

- **Filter panel:** Disaggregation dimension filters allow you to focus on specific groups such as a single district, an age band, or participants with a particular disability status.
- **Chart area:** Bar charts and parity visuals show disaggregated participation and outcome data by each dimension. Each chart is accompanied by a suppression notice where group sizes are too small to display safely.
- **Data table:** A detailed breakdown of counts, percentages, and parity indicators underlying each chart. Suppressed cells are labelled rather than populated with numbers.
- **Methods panel:** A description of the analytical approach, suppression thresholds, and data quality notes. This panel explains how figures were calculated and what limitations apply.
- **Caveats panel:** A mandatory summary of data quality issues, suppression events, completeness scores, and any findings flagged for specialist review. This panel must be read before any figures are shared.
- **Safety panel:** A list of any findings categorised as internal-only. These findings must not appear in any external-facing output and are hidden from the client-safe dashboard view.

---

## Using Filters

The filter panel at the top of the dashboard allows you to narrow the view by disaggregation dimensions. Select one or more values from each filter to update all charts and tables simultaneously.

> **Warning:** When a filtered view produces a group with fewer than five participants, the cell is suppressed and labelled with the suppression notice rather than showing a number. This is intentional and must not be overridden. The suppression threshold is applied to protect the privacy of individuals in small groups.

---

## Print and Presentation Mode

The dashboard includes a print-ready layout. Open the browser's Print dialog to produce a PDF of the current dashboard view. Use presentation mode to display the dashboard on a screen — presentation mode hides the filter panel and maximises the chart area for an audience-facing view.

---

## Caveats and Limitations Panel

The caveats panel is mandatory reading before any dashboard figures are used in reports, presentations, or discussions. It documents:

- Data quality issues identified during profiling, such as missing values or inconsistent categories
- Suppression events and the reason for each suppression label
- Completeness scores for each disaggregation dimension
- Any findings flagged for specialist review due to sensitive categories or weak evidence

---

## Safety Panel

The safety panel lists findings that have been categorised as internal-only by the privacy guard and the interpretation stage. These findings must not be included in any external-facing output such as a client report or donor annex. The panel explains the reason for each internal-only classification and the conditions under which the finding may be shared.

---

*Prepared by Eyekyam Risk Resolutions. Draft for human review.*

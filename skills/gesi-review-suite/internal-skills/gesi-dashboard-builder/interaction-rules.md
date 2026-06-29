# Interaction Rules

**Status: scaffolded; implementation belongs to Phase 6.**

This file defines the interaction rules for the standalone HTML dashboard. When fully implemented, these rules specify what user interactions are supported (filtering, expanding panels, switching between client-safe and internal-review modes), how interactions are implemented in embedded JavaScript without external dependencies, and what safety constraints apply to interactive features.

## TODO (Phase 6)

- [ ] Define supported interactions: dimension filter (select which dimension to display in charts), finding expand/collapse (show full finding text or headline only), mode switch (client-safe ↔ internal-review where applicable)
- [ ] Define interaction safety constraints: mode switch must require explicit user confirmation; internal-review mode must display a persistent banner; no interaction may reveal suppressed cell values
- [ ] Define JavaScript implementation constraints: all JavaScript embedded inline using vanilla JS or a permitted bundled library (no CDN); all chart rendering uses embedded chart library; no external API calls from dashboard
- [ ] Define offline operation requirement: dashboard must function with no network connection after the HTML file is saved; no lazy-loading from external sources
- [ ] Define accessibility interaction requirements: all interactive elements keyboard-navigable; focus indicators visible; chart data available as accessible table alternative

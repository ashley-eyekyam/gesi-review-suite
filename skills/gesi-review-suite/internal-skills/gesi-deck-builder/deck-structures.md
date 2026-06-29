# Deck Structures

**Status: scaffolded; implementation belongs to Phase 6.**

This file defines the slide structure for each supported deck type. When fully implemented, each structure specifies the ordered slides, what content each slide draws from the report JSON, what PPTX layout to use, and what safety markers are mandatory. Deck structures map to the `templates/pptx/` template files.

## TODO (Phase 6)

- [ ] Define client presentation deck structure: title slide (Draft for human review), agenda, programme overview, key findings by dimension (3-5 slides), intersectional highlights (external-safe only), top recommendations, data limitations, next steps, contact slide
- [ ] Define donor summary deck structure: title slide, programme data snapshot, inclusion highlights for donor-required dimensions, evidence quality note, key recommendations, human review note
- [ ] Define management decision deck structure: title slide, priority finding (largest gap), supporting evidence, recommended immediate actions, monitoring plan, human review note
- [ ] Define slide content limits: maximum 5 bullet points per slide, maximum 1 data table per slide, tables must use suppressed data only
- [ ] Define brand application rules per slide: Eyekyam logo on title and closing slides, brand colours for section headers and data highlights

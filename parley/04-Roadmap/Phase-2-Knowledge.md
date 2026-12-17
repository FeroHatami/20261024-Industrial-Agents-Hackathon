---
tags: [roadmap, phase]
status: done-mostly
---
# Phase 2 Knowledge

**Goal:** A dossier and claim library worth trusting.

## Work
- [ ] Generic data model and loaders (SQLite, CSV) for the entities in [[Knowledge-Layer]]
- [x] Dossier v2: quotes with no RFQ and remarks, both OTD figures, notice check, late payments, asked-vs-settled history, alternatives, news, notes
- [x] Situation tag classifier with rules; evaluation against labelled Tacto cases
- [x] Index-justified change from cost drivers; country-adjusted should-cost
- [x] Claim library extended and ranked by tag; local check mirrors the counterpart rules
- [x] Supplier memory store

## Exit criteria
- Dossier built for all Tacto trigger cases; tags match labels on at least 90 %
- Claim checks: zero contradicted over the whole benchmark
- Data hygiene tests (units, duplicates, index ends)

## Notes
Built overnight: `knowledge/` (world, cases, dossier, tags, intake). Case builder makes 19 + 3 cases from the trigger documents. Open: generic loaders beyond the Tacto SQLite world; supplier memory is stored (`supplier_memory`) and shown in the UI but does not yet feed the next dossier.

Back to [[Roadmap]].

---
tags: [roadmap]
---
# Roadmap

Phases, not dates: team size and timeline are open ([[Open-Questions]]). Each phase has exit criteria; a phase is done when they are met and tested, not when code exists.

| Phase | Goal | Status |
|---|---|---|
| [[Phase-0-Foundation]] | Research, plan, vault, repo layout, existing engine moved and green | **done** |
| [[Phase-1-Core-Engine]] | Decouple the core from the arena; typed decisions; environment interface | **done** (MVP overnight; S03 open) |
| [[Phase-2-Knowledge]] | Full dossier, claim library, supplier memory over a generic data model | **done** for the Tacto world; generic loaders open |
| [[Phase-3-Agents]] | LLM analyst, strategist, writer, closer behind a provider interface | **partly done** (analyst, writer, copilot; real model unrun) |
| [[Phase-4-Simulation-and-Eval]] | Persona suppliers, scenario generator, benchmark per commit, red team | **partly done** (personas, bench, red team) |
| [[Phase-5-Product]] | API, cockpit, approvals, mail connector, audit | **MVP done** (`make demo`) |
| [[Phase-6-Pilot]] | ERP connectors, multi-tenant, security, legal, design partners | planned |

## Order and why
Core and knowledge come first because they are testable without a model and hold every binding number. Agents come next, on top of a core that already decides safely. Simulation lands before the product so that every later change is measured. The UI follows the event log, which exists from Phase 1.

## Cross-cutting, every phase
Tests with the change; one-line reasons in events; no secrets in git; update [[Home]] status and the phase note.

## Parked ideas
Voice negotiation; portal agents; cross-customer benchmarks; contract-clause redlining; multi-language e-mail; supplier-facing agent.

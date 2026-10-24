---
tags: [roadmap, phase]
status: planned
---
# Phase 3 Agents

**Goal:** Language and judgment under tight contracts ([[Agents]]).

## Work
- [ ] LLM provider interface, Anthropic first, fake provider for tests
- [ ] Analyst with JSON schema and attachment reading (PDF, XLSX)
- [ ] Strategist chooses among priced options; code prices
- [ ] Writer with the outgoing guard; fallback to plain text
- [ ] Closer/reviewer; deadline budget and deterministic fallback
- [ ] RFQ: parallel threads, rival quotes, oldest reply first
- [ ] Prompt-injection handling in the Analyst

## Exit criteria
- Beats the deterministic engine on the persona benchmark
- Zero guard violations over 500 simulated negotiations
- p95 decision time under the reply-window budget
- Whole suite runs without an API key using the fake provider

## Notes
_Nothing yet._

Back to [[Roadmap]].

---
tags: [roadmap, phase]
status: partly-done
---
# Phase 3 Agents

**Goal:** Language and judgment under tight contracts ([[Agents]]).

## Work
- [x] LLM provider interface, Anthropic first, fake provider for tests
- [x] Analyst with JSON schema and attachment reading (PDF, XLSX)
- [ ] Strategist chooses among priced options; code prices
- [x] Writer with the outgoing guard; fallback to plain text
- [ ] Closer/reviewer; deadline budget and deterministic fallback
- [x] RFQ: parallel threads, rival quotes, oldest reply first
- [x] Prompt-injection handling in the Analyst

## Exit criteria
- Beats the deterministic engine on the persona benchmark
- Zero guard violations over 500 simulated negotiations
- p95 decision time under the reply-window budget
- Whole suite runs without an API key using the fake provider

## Notes
Built overnight: `agents/` (llm, analyst, writer, copilot, negotiator). The Strategist and Closer stay deterministic code (by design, ADR-0002); there is no LLM strategist. Attachments are read as markdown/JSON only (no PDF/XLSX in the Analyst). The real model was never called overnight (no key in the sandbox): `parley smoke-llm` is ready but unrun.

Back to [[Roadmap]].

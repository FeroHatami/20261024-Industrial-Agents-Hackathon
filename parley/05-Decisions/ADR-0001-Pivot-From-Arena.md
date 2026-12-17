---
tags: [adr]
status: accepted
date: 2026-10-24
---
# ADR-0001: Pivot from the Tacto arena to our own product

## Context
We built a buyer agent for the Tacto Negotiation Arena (hackathon). Hosted play was blocked without a team key, and the goal changed: build our own agentic negotiation system for procurement, in the space [[Lio]] addresses.

## Decision
Stop targeting the arena. Keep its **data, rules and our first engine** as a test world and as a source of design lessons ([[Tacto-Arena-Learnings]]). Build a product-shaped system: core, agents, knowledge, environments, runtime, surface.

## Consequences
- The arena kit moves to `resources/` and becomes one environment adapter plus a benchmark ([[ADR-0003-Environment-Interface]]).
- Arena-specific machinery (waves, 60-second clock, leaderboards, final-mode guard) is no longer a design driver; the guard code stays as a pattern for policy enforcement.
- Hackathon notes are archived, not deleted.

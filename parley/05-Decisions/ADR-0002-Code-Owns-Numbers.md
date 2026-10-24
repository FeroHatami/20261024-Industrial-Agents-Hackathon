---
tags: [adr]
status: accepted
date: 2026-10-24
---
# ADR-0002: Code owns every binding number

## Decision
Cost, price, concession, accept and walk decisions are computed by tested pure functions. Models read, classify and write language; they choose among options that code has already priced. Outgoing messages are checked by a guard.

## Why
Models are good at language and poor at consistent arithmetic under pressure; a wrong number costs real money and trust. The strongest teams in the previous Tacto edition converged on the same split ([[Tacto-Arena-Learnings]]).

## Consequences
Strategy needs a rich enough option set for the model to choose from; the pricing core must be well tested ([[Negotiation-Engine]]).

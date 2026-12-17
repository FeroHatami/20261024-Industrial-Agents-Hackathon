---
tags: [adr]
status: proposed
date: 2026-10-24
---
# ADR-0003: One Environment interface for every channel

## Decision
The runtime talks to an `Environment`: `open(case_ref) -> Case`, `threads() -> Threads`, `send(thread, message) -> Reply`, `attachment(id) -> bytes`, `close(action) -> Result`. Implementations: `MailEnv`, `SimEnv` (personas), `ArenaEnv` (Tacto kit, benchmark), later portals and voice.

## Why
Keeps the core free of channel details, lets the same negotiator run in simulation, benchmark and production, and makes `arena_kit` an optional dependency.

## Consequences
Messages and term sheets need a neutral typed shape; the arena adapter translates. Work in [[Phase-1-Core-Engine]].

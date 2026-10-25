---
tags: [roadmap, phase]
status: done-mostly
---
# Phase 1 Core Engine

**Goal:** Make the core independent of the arena and shaped like [[Architecture-Overview]].

## Work
- [x] Rename the package `engine` → `parley`; split into `core/`, `agents/`, `knowledge/`, `envs/`, `runtime/`
- [x] Define the typed domain: `Case`, `Party`, `TermSheet`, `Message`, `Thread`, `Analysis`, `Move`, `Policy`
- [x] Define the `Environment` interface ([[ADR-0003-Environment-Interface]]); move arena code behind `envs/arena.py`
- [x] Add `SimEnv` skeleton; the runtime talks only to `Environment`
- [x] Policy envelope object with autonomy level, limits, approvals ([[ADR-0004-Autonomy-Levels]])
- [x] Replace `agreed`-twice and anchor constants with named strategy parameters in one config
- [ ] Fix known gaps: S03 regression (floor estimate too high), final-log handler test (not done)

## Exit criteria
- No import of `arena_kit` outside `envs/arena.py`
- Same three sim cases pass through `Environment`; scores not worse than 0.87 / 0.86 / 0.53
- Core has no I/O and no model import (checked by a test)
- Events cover every decision with a reason

## Notes
Built overnight 2026-10-25 on branch `night/mvp` (package `parley/`, `engine/` kept as alias shims). Open: the S03 arena-sim regression (score 0.53, floor estimate too high) is not fixed; the scripted arena sim is not part of the benchmark.

Back to [[Roadmap]].

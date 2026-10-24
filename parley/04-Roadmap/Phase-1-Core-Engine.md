---
tags: [roadmap, phase]
status: next
---
# Phase 1 Core Engine

**Goal:** Make the core independent of the arena and shaped like [[Architecture-Overview]].

## Work
- [ ] Rename the package `engine` → `parley`; split into `core/`, `agents/`, `knowledge/`, `envs/`, `runtime/`
- [ ] Define the typed domain: `Case`, `Party`, `TermSheet`, `Message`, `Thread`, `Analysis`, `Move`, `Policy`
- [ ] Define the `Environment` interface ([[ADR-0003-Environment-Interface]]); move arena code behind `envs/arena.py`
- [ ] Add `SimEnv` skeleton; the runtime talks only to `Environment`
- [ ] Policy envelope object with autonomy level, limits, approvals ([[ADR-0004-Autonomy-Levels]])
- [ ] Replace `agreed`-twice and anchor constants with named strategy parameters in one config
- [ ] Fix known gaps: S03 regression (floor estimate too high), final-log handler test

## Exit criteria
- No import of `arena_kit` outside `envs/arena.py`
- Same three sim cases pass through `Environment`; scores not worse than 0.87 / 0.86 / 0.53
- Core has no I/O and no model import (checked by a test)
- Events cover every decision with a reason

## Notes
Starts now.

Back to [[Roadmap]].

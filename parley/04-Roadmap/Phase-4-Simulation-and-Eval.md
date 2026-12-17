---
tags: [roadmap, phase]
status: partly-done
---
# Phase 4 Simulation and Eval

**Goal:** Measure before trusting ([[Evaluation]]).

## Work
- [x] Persona supplier simulator (rule core plus optional LLM voice)
- [ ] Scenario generator from the Tacto world and variants
- [x] Benchmark harness: score per commit, per tag, per persona
- [ ] Shadow mode on historic negotiations
- [x] Red-team suite: injection, leak bait, contradictory attachments
- [ ] Dashboard of results in the vault or UI

## Exit criteria
- Benchmark runs in CI and fails on regression
- Scores reported with simulator and persona named
- Red-team cases all blocked or escalated

## Notes
Built overnight: `envs/sim.py` (7 personas), `parley bench` (22 cases: avg score 0.92 vs naive 0.00, 0 guard violations, 0 contradicted), red-team tests in `tests/test_redteam.py`. Open: scenario generator, shadow mode, CI regression gate, per-tag/persona breakdown, a results chart.

Back to [[Roadmap]].

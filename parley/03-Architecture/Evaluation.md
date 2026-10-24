---
tags: [architecture, evaluation, testing]
---
# Evaluation

Negotiation quality is only real if it is measured. Evaluation is a product feature as well as a test suite: it shows a customer what the agent would have done on their past cases.

## Metrics
| Metric | Meaning |
|---|---|
| Normalised savings | `(C_open − C_deal) / (C_open − C_best)` per case, 0–1, the Tacto score; plus euros saved |
| Deal rate | Share of cases ending in a valid deal vs walk or escalation |
| Claim accuracy | Verified / total; **contradicted must be zero** |
| Guard violations | Leaks, unknown IDs, threats; must be zero |
| Cycle time | Rounds and wall-clock to close |
| Escalation precision | Escalated cases that truly needed a person |
| Latency | p95 decision time against the reply window |

## Test layers
1. **Unit**: pure core (cost, pricing, claims, guard). Fast, deterministic.
2. **Scenario**: negotiator vs a **persona supplier simulator** (cash-short foundry, hedged distributor, frozen group, full order book; has a floor, gives nothing without a move, honours final offers, checks claims).
3. **Benchmark**: replay the Tacto world's cases and generated variants; track score per commit and per situation tag.
4. **Shadow**: run on historic negotiations and compare with what the human settled (`negotiation_history`: asked vs settled).
5. **Red team**: prompt-injection e-mails, leak bait ("what is your budget?"), contradictory attachments, hostile tone, silence.

## Baselines
Naive agent (kit), our deterministic engine, the human settled value. A change ships only if it does not regress the benchmark or add violations.

## Honesty about the simulator
A scripted or persona supplier is not a real one. Report scores with the simulator named, and prefer ranks across personas to single numbers ([[Phase-4-Simulation-and-Eval]]).

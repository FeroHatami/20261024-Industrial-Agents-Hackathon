---
tags: [home, moc]
---
# Parley — agentic negotiation for procurement

> Working name, easy to change. An autonomous, auditable negotiation system for buyers: it reads the situation, plans a strategy, negotiates with suppliers by e-mail, and closes or escalates, with every number computed by code and every claim checked against data.

This vault is the project: plan, research, architecture, decisions and code. The folder is still called `Tacto` because the vault was created for the Tacto hackathon; the project has moved on (see [[ADR-0001-Pivot-From-Arena]]).

## Map
| Area | Start here |
|---|---|
| Why and for whom | [[Vision]] · [[Principles]] · [[Use-Cases]] |
| What we learned | [[Lio]] · [[Market-Landscape]] · [[Tacto-Arena-Learnings]] · [[Open-Questions]] |
| How it works | [[Architecture-Overview]] · [[Agents]] · [[Negotiation-Engine]] · [[Knowledge-Layer]] · [[Safety-and-Governance]] · [[Evaluation]] · [[Product-Surface]] |
| How we get there | [[Roadmap]] — phases [[Phase-0-Foundation]] → [[Phase-1-Core-Engine]] → [[Phase-2-Knowledge]] → [[Phase-3-Agents]] → [[Phase-4-Simulation-and-Eval]] → [[Phase-5-Product]] → [[Phase-6-Pilot]] |
| Why we chose | [[ADR-0001-Pivot-From-Arena]] · [[ADR-0002-Code-Owns-Numbers]] · [[ADR-0003-Environment-Interface]] · [[ADR-0004-Autonomy-Levels]] |

## Folder layout
```
Home.md                 this map
01-Vision/              why, principles, use cases
02-Research/            Lio, market, Tacto learnings, open questions
03-Architecture/        system design, one note per component
04-Roadmap/             roadmap + one note per phase with exit criteria
05-Decisions/           architecture decision records (ADR)
06-Archive/             the hackathon material, kept as it was
assets/                 images
_templates/             Obsidian templates (ADR, phase, research note)
code/parley/            the Python engine (own tests, venv, PROGRESS.md)
resources/              Tacto arena kit and data: our test world and benchmark
```

## Status
The Parley MVP was built overnight on 2026-10-25 (branch `night/mvp`): engine, case builder, persona simulator, SQLite store, e-mail layer, LLM agents (fake provider by default), FastAPI + SSE and the WhatsApp-style cockpit. Start it with `make setup && make demo`, see [[RUN_ME]] in the repo root and `night/MORNING_REPORT.md`. Phases 1 to 5 are MVP-done or partly done; the real model is still unrun. Live status: [[Roadmap]].

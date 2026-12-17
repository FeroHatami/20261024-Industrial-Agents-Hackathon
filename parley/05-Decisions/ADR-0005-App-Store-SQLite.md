---
tags: [adr]
status: accepted
date: 2026-10-25
---
# ADR-0005: The app store is SQLite via SQLAlchemy

## Context
The cockpit needs durable state: cases, threads, messages, events, approvals, policies, supplier memory and LLM usage. The runner must survive a restart, the API and the runner's worker threads share the data, and a demo must start with one command and no database server.

## Decision
One SQLite file, `code/parley/var/parley.db`, accessed through SQLAlchemy 2.0 (`runtime/store.py`). Every store method opens its own short session. Every event is also written to a JSONL file per run (`var/runs/<run_id>/<case>.jsonl`) which feeds the replay view. `parley db reset|seed|info` and `parley seed` manage it.

## Why
- Zero setup, a single file to copy or delete, good enough for one buyer.
- SQLAlchemy keeps the door open for Postgres later without changing the runner.
- The JSONL log is an append-only audit trail independent of the DB schema.
- A restart resumes open cases by replaying what we already sent into a fresh deterministic environment, so no in-memory state is needed.

## Consequences
- No multi-tenant isolation and no concurrent writers beyond one server process; both belong to the pilot phase ([[Phase-6-Pilot]]).
- Schema changes need a migration story (today: `parley db reset`).
- The world data stays in the arena kit's read-only `world.sqlite`; the app DB never writes to it.

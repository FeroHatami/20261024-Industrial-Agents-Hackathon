---
tags: [architecture]
---
# Architecture overview

```
 ┌────────────────────────── Product surface ([[Product-Surface]]) ──────────────────────────┐
 │  Cockpit web (chats, approvals, replay)      API (REST + SSE)      Copilot chat            │
 └───────────────────────────────────────┬───────────────────────────────────────────────────┘
                                         │ events + commands
 ┌───────────────────────────────────────▼───────────────────────────────────────────────────┐
 │ Runtime: case runner · concurrency · deadlines · resume · event log (JSONL) · event bus   │
 └───────┬──────────────────────────┬──────────────────────────┬─────────────────────────────┘
         │                          │                          │
 ┌───────▼────────┐        ┌────────▼─────────┐       ┌────────▼──────────┐
 │ Agents         │        │ Core (pure code) │       │ Knowledge layer   │
 │ [[Agents]]     │◄──────►│ [[Negotiation-   │◄─────►│ [[Knowledge-Layer]]│
 │ researcher     │ typed  │  Engine]]        │       │ dossier · claims  │
 │ analyst        │ decis. │ cost · pricing · │       │ supplier memory   │
 │ strategist     │        │ strategy · accept│       │ market intel      │
 │ writer · closer│        │ guard · policy   │       └────────┬──────────┘
 └───────┬────────┘        └────────┬─────────┘                │
         │ LLM provider interface   │                          │
 ┌───────▼──────────────────────────▼──────────────────────────▼─────────────────────────────┐
 │ Environment interface ([[ADR-0003-Environment-Interface]])                                │
 │  MailEnv (IMAP/SMTP/Graph) · ErpConnector (SAP/Coupa/CSV) · SimEnv (personas) · ArenaEnv   │
 └────────────────────────────────────────────────────────────────────────────────────────────┘
```

## Layers and rules
| Layer | Does | Must not |
|---|---|---|
| Core | Cost, pricing, strategy, accept/walk, claim checks, outgoing guard, policy envelope. Pure functions, typed inputs and outputs | Do I/O, call a model, know which environment it is in |
| Agents | Read text, produce structured analysis, write text. Return typed decisions | Set a number, send anything directly, hold secrets |
| Knowledge | Build dossiers, hold the claim library and supplier memory | Decide strategy |
| Environments | Move messages and data in and out; hide channel details | Contain negotiation logic |
| Runtime | Run cases in parallel, enforce deadlines, persist, emit events | Decide business rules |
| Surface | Show, approve, command | Bypass the runtime to send |

## The negotiation loop (one case)
1. `open` the case from the environment (trigger e-mail or letter, attachments).
2. Knowledge builds the **dossier** and tags the supplier's situation.
3. Core sets the **envelope** (walk-away, alternative, must-haves) and a first **strategy** (levers, anchor, concession path).
4. On each supplier reply: analyst reads it → core updates the supplier model → strategist picks the next move → core prices term sheets → writer drafts → guard checks → policy decides *send / ask a human / hold*.
5. Close: accept the best valid sheet, walk away, or escalate.
6. Write the outcome to supplier memory.
Every arrow above emits an event with a one-line reason.

## Technology (defaults)
Python 3.12 core and agents; FastAPI + SSE; React + Vite + TypeScript + Tailwind for the cockpit; SQLite → Postgres; LLM behind a provider interface (Anthropic first). See [[Open-Questions]].

## Where the existing code fits
`code/parley/engine/` already holds: guard, events, claims, pricing, dossier, writer, negotiator, runner. [[Phase-1-Core-Engine]] reshapes it to this layering.

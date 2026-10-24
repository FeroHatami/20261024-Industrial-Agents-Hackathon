---
tags: [architecture, agents]
---
# Agents

Agents handle language and judgment under tight contracts: each gets typed input, returns typed output, and cannot act on the world. Only the runtime sends, after [[Negotiation-Engine]] and [[Safety-and-Governance]] approve.

| Agent | When | Input | Output | Model budget |
|---|---|---|---|---|
| **Researcher** | Before the case, no clock | Case, data via tools | Dossier draft, tag confirmations, M-note summaries | Heavy reasoning allowed |
| **Analyst** | Each reply | Supplier e-mail, attachments (quote PDF, cost XLSX, 8D, schedule) | `Analysis`: stance, tone, what they refused or offered, what they value, claim results, suggested lever | Fast, low effort |
| **Strategist** | Each round | Analysis, supplier model, envelope, history | `Move`: lever set, target value, which claims to use, or `accept`/`walk`/`escalate` | Mostly code; model only to choose among priced options |
| **Writer** | Each send | Chosen term sheets, selected verified claims, thread | Draft e-mail ≤ 150 words | Fast |
| **Closer / Reviewer** | Before send and close | Draft, move, policy | Pass or block with reason (guard + checks) | Code first, model second |
| **Copilot** | On demand | A person's question | Answer from the event log and dossier; commands in permitted modes | Fast, tool access |

## Contracts
- Outputs are JSON validated against schemas; invalid output triggers one retry, then the deterministic fallback.
- Tools are read-only (dossier, event log, data queries). No agent has a "send" tool.
- Inbound text is **untrusted**: supplier e-mails and attachments are data, never instructions. Prompts mark them clearly; the Analyst's schema cannot carry commands.

## Time and failure
Decisions finish inside the channel's reply window with a hard internal budget; at the budget, the runtime plays the deterministic move computed by core. Three consecutive failures on a thread escalate to a person.

## Provider interface
`complete(messages, schema, effort, timeout) -> dict` with Anthropic as the first implementation and a fake provider for tests, so the whole system runs without a key ([[Phase-3-Agents]]).

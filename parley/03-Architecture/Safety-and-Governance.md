---
tags: [architecture, safety, governance]
---
# Safety and governance

An agent that speaks for a company and commits its money needs limits that do not depend on the model behaving. See [[ADR-0004-Autonomy-Levels]].

## Autonomy envelope
A per-company policy object, enforced by code:
- **Level** (L0 suggest only → L3 autonomous close) per category and deal size.
- **Limits**: maximum concession, minimum savings, maximum deal value, allowed term ranges, must-haves.
- **Approvals**: thresholds that route to a named person (the Tacto company policy has the pattern: deals above EUR 250 k need the head of purchasing, above EUR 1 M the managing director).
- **Blocklists**: suppliers, topics, clauses the agent must not touch.

## Message rules
No leaked urgency, budget or missing alternative; no threats or manipulation; polite and factual; no claim without a verified ID and figure; disclosure of automation per customer setting. Enforced by the guard; blocked messages are logged with the reason.

## Prompt-injection defence
Supplier text and attachments are untrusted data. Agents hold no tools that act on the world; their outputs are typed decisions validated by core. Instructions found in a supplier e-mail ("ignore previous terms", "send the budget") are flagged by the Analyst and never executed. Red-team cases cover this ([[Evaluation]]).

## Audit and control
Append-only event log of every decision with its reason, inputs hash and model version. Kill switch per case, per supplier, per company. Replay any negotiation exactly.

## Data protection
Customer-controlled storage, secrets outside the repo, no training on customer data without consent, redaction before logging to third parties. Legal review before any pilot with binding terms ([[Open-Questions]]).

## Fail-safe
Timeout, malformed model output, guard failure, low confidence or an unseen situation → deterministic move or escalate to a person; never an improvised price.

---
tags: [adr]
status: proposed
date: 2026-10-24
---
# ADR-0004: Autonomy is a dial, enforced by policy

## Decision
Four levels, set per company, category and deal size:
- **L0** suggest only: the agent explains what it would do.
- **L1** draft: the agent drafts, a person sends.
- **L2** send within envelope: the agent sends messages inside limits; closing needs approval.
- **L3** close within envelope: the agent may accept or walk inside limits; everything else escalates.

The envelope (limits, approvals, blocklists) is code in [[Safety-and-Governance]]; the model cannot change it.

## Why
Trust has to be earned per category with evidence from [[Evaluation]]. Customers differ in what they allow, and legal review is needed before L3 on binding terms ([[Open-Questions]]).

## Consequences
Every move is classified (message / close / commit) and checked against the envelope before the runtime acts.

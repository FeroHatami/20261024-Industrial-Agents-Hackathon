---
tags: [vision]
---
# Vision

## The problem
Buyers in manufacturing and other direct-spend companies negotiate with dozens of suppliers a year, each over e-mail, each with its own history, contract clauses, price indexes and politics. The work is slow and uneven: most spend never gets a real negotiation because there is no time, and the negotiations that do happen depend on one person's memory of the file. Meanwhile suppliers negotiate every day and know their own floor.

Existing suites (see [[Market-Landscape]]) record and route procurement work. A newer group, led by [[Lio]], sells agents that carry the workflow out. What is still thin in public material is *how* the negotiation itself is decided, bounded and explained.

## The product
An agent team that takes a purchasing situation (a price-increase letter, a renewal, an RFQ, a quality escalation) and runs it to a closed deal or a clean escalation:

1. **Understand**: build a dossier from ERP data, contracts, correspondence, indexes and news ([[Knowledge-Layer]]).
2. **Plan**: set the buyer's walk-away point and alternative, estimate the supplier's floor and situation, and choose levers ([[Negotiation-Engine]]).
3. **Negotiate**: write and send e-mails with verified arguments and priced term sheets, read the replies, adapt ([[Agents]]).
4. **Close**: accept the best valid offer, walk away, or hand over to a person ([[Safety-and-Governance]]).
5. **Learn**: store what each supplier did and feed it into the next dossier.

## What makes it better
- **Numbers are code, words are model.** Prices, costs and concessions come from deterministic functions; the language model reads and writes ([[ADR-0002-Code-Owns-Numbers]]).
- **Every claim is checked** against data before it is sent, so the agent never cites a figure it cannot back.
- **Every decision is explained** with a one-line reason in an event log, which feeds the UI, audits and tests.
- **Simulation before sending**: strategies are rehearsed against persona suppliers built from real situation patterns ([[Evaluation]]).
- **Autonomy is a dial**, set per company, category and deal size ([[ADR-0004-Autonomy-Levels]]).

## Who it is for
Mid-market and enterprise industrial buyers first ([[Use-Cases]]). Lio targets large enterprises on SAP, Coupa and Ariba; we can start where the data is messy and the team is small.

## What success looks like
- Savings against the buyer's own baseline, measured per deal with the same cost function the buyer uses.
- Share of negotiations handled without a human, at a stable quality bar.
- Zero contradicted claims, zero leaked urgency or budget.
- A buyer can open any negotiation and see why each move was made.

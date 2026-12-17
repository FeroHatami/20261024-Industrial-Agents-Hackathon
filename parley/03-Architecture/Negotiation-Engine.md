---
tags: [architecture, core, pricing]
---
# Negotiation engine (core)

Pure code. Everything that moves money lives here ([[ADR-0002-Code-Owns-Numbers]]). The first version exists in `code/parley/engine/pricing.py` and `negotiator.py`.

## Objective
A buyer-side cost function `C(sheet)` in euros over the case horizon, with the buyer's own rates: price before and after the effective date, uncovered need at the fallback price (+risk), payment-term interest against the reference days, freight by incoterm, late delivery, expected defects less chargeback, tooling, index clause and risk, and a relationship term for strategic categories. Same function for opening offer, counter, alternative and result. Pattern taken from the Tacto kit ([[Tacto-Arena-Learnings]]); in a customer deployment the rates come from the customer's policy.

## Supplier model
`SupplierModel(full_cost, standard_terms, cost_of_money, min_margin)`. Full cost from the best source: the supplier's own should-cost, else another plant adjusted by country factor, else a flagged fallback. Cost of money is higher for a cash-squeezed supplier. The **value** of a sheet to the supplier (cash per unit at its own standard terms) is linear in price, so the price that gives any target value is solved exactly.

## Strategy
1. **Envelope**: must-haves, alternative (BATNA) cost, maximum acceptable `C`.
2. **Levers** per situation tag: what is cheap for us to give, what the supplier values (faster payment, longer commitment, volume, flexibility).
3. **Anchor**: first counter half-way from the supplier's value to its estimated floor, never a value-neutral swap.
4. **Concession path**: steps toward the floor (0.5 → 0.75 → 0.9 → 1.0). At each step, price 2–3 packages of **equal value to the supplier** and keep those that cost us less than its standing offer, keep the must-haves and beat the alternative.
5. **Accept rule**: take the cheapest valid standing sheet when the supplier gives a final offer, agrees twice, rounds run low, or no package remains above its floor. Never accept a sheet whose `C` exceeds the alternative. Check coverage: a short contract on a long need can cost more than the opening offer.
6. **Walk or escalate** when nothing valid remains.

## Claims
A library of arguments, each a sentence with its figure and IDs, verified locally against the data by the same rules the counterpart (or an auditor) would apply. One argument per sentence, at most three per message, each ID cited once per case ([[Knowledge-Layer]]).

## Guard
Runs on every outgoing message: unknown IDs, figures that do not match data, leaked urgency or budget, threats, length. A failure blocks the send and falls back to a plain message without claims ([[Safety-and-Governance]]).

## Known gaps
Supplier floor is an estimate; no learning across suppliers yet; no multi-part bundles; no voice. Tracked in [[Roadmap]].

---
tags: [architecture, knowledge, data]
---
# Knowledge layer

Everything the agent knows before and during a case. Built without a clock, queried read-only.

## Data model (buyer side)
Supplier · Part · Contract (+ clauses: price basis, notice days, index clause) · Quote (including quotes with no RFQ and their remarks) · PO line · Goods receipt · Invoice (payment behaviour) · Scorecard (both OTD figures, ppm) · Quality notification · Should-cost row · Cost driver · Index series and values · Sourcing (alternatives, quota) · Negotiation history (asked vs settled) · News (excluding noise) · Document (letters and notes) · Forecast.

The Tacto world already has these as 24 tables ([[Tacto-Arena-Learnings]]). In a customer deployment a connector fills the same shape from SAP, Coupa, Ariba or CSV exports.

## Dossier
For a case and a supplier: profile, contract and notice check, scorecard trend, quality, our own late payments, history, current quotes, should-cost (own plant first, else adjusted), **index-justified change** (cost drivers × latest index values), alternatives, news, notes. Output is a typed `Dossier` plus **situation tags**: `cash_squeeze`, `hedged_inputs`, `price_freeze`, `refocus`, `naive_costing`, `full_capacity`, `free_capacity`, `open_book`, `we_pay_late`, `below_cost_already`. Rules and phrases classify first; a model may confirm.

## Claim library
Pre-verified arguments (index change across two IDs ≤ 12 months apart ending in the last 12 months; rival quote; scorecard mean; notice-period breach; should-cost for the supplier's own plant). Ranked by relevance to the tags. A cost fact is cited only when it is the supplier's own plant ([[Tacto-Arena-Learnings]]).

## Supplier memory
After each case: what was asked and settled, which levers moved the supplier, tone, response time. Feeds the next dossier and, with consent, an anonymised cross-customer layer (the kind of intelligence [[Lio]] advertises).

## Data hygiene
Per-100/1000 price units, duplicate vendors, index series that end in different months, OTD by reference date. Normalised on load, with tests.

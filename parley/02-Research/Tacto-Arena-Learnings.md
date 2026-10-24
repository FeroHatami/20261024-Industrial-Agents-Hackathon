---
tags: [research, tacto, learnings]
---
# What we keep from the Tacto Negotiation Arena

The hackathon is no longer the target ([[ADR-0001-Pivot-From-Arena]]). Its data, rules and our first engine are the best starting material we have. Originals: [[Foundation-and-Plan]], `resources/tacto-arena-kit/`.

## The world (our test bed)
A fictional pump maker, **Hollerau Pumpenwerke**: 46 suppliers, 60 parts, three years of history in 24 tables (`world.sqlite`), 10,356 citable fact IDs (`facts.json`), 46 contracts, 208 letters and notes. It is shaped like a real ERP extract, quirks included (per-100/1000 price units, OTD that differs 10–30 points by reference date, a duplicate vendor record, index series that end in different months).

## The cost model
`C` = spend + uncovered need (+risk) + payment-term interest + freight + late cost + defects − chargeback + tooling + index clause + index risk + a relationship charge for strategic parts. It is a good template for a buyer-side objective: it makes trade-offs (price vs payment days vs contract length) comparable in euros.

## Situation patterns (the levers)
Cash squeeze → trade fast payment for price. Hedged inputs → refuse or delay index pass-through. Head-office freeze → move payment days, call-offs, lead time. Refocus → little leverage, shift volume. Owner not tracking costs → correct index data wins. Full book → trade commitment for capacity. Free capacity → push on price. Open book → ask for the cost breakdown. Detail in [[Use-Cases]] and [[Negotiation-Engine]].

## Design lessons from the winners of the previous edition
- Code owns every number; the model reads the supplier and writes the words.
- Per-supplier dossier first, rehearsal against a simulated supplier, then negotiate, then learn.
- Branch on what the data says, never on case or supplier IDs.
- Answer the oldest pending reply first; never miss the clock.

## What our first engine proved (see `code/parley/PROGRESS.md`)
- A linear solve gives exact equal-value packages for any payment-days or contract-length trade.
- A value-neutral first move is a mistake: the supplier takes it and we leave money behind. Anchor halfway to the estimated floor, then concede.
- A supplier's `agreed` is not its last word; one more round often lands lower.
- Claims must be tied to the right plant: a cost fact for another supplier's plant must not be cited. Tests caught this.
- Results on the local scripted simulator (indicative only): 0.87 / 0.86 / 0.53 against 0.52 / 0.51 / 0.68 for the naive kit agent.

## What we leave behind
Leaderboards, wave timing, the 60-second clock, case IDs, practice quotas. The product has real clocks (supplier reply time, deadlines) but not these.

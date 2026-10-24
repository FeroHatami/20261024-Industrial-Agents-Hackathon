# Tacto Negotiation Cockpit — Foundation & Plan

*Written Saturday 24 Oct 2026, evening. Nothing is built yet: this is the foundation for the build and the plan. The UI direction stays open until you confirm it.*

---

## 1. The problem in one paragraph

We are the purchasing department of **Hollerau Pumpenwerke**, a fictional German pump maker. Each **case** starts with a supplier e-mail: a price increase, a contract renewal, an RFQ, a bundle, a raw-material surcharge, a capacity cut, or a quality escalation. Our **buyer agent** reads the company data, negotiates by e-mail with Tacto's hosted **supplier bots**, and then accepts one supplier's standing term sheet or walks away. No human steps in during a case.

The score depends only on the **total cost C in €** of the accepted term sheet: `score = (C_open − C_deal) / (C_open − C_best)`, clipped to 0…1. On Sunday, five waves of hidden cases (8 minutes each, all teams at once) decide the top 5. The jury then reads our replays, so the agent must also be able to **explain** every decision it made.

The same problem exists without the hackathon: real buyers handle dozens of supplier negotiations at once. A cockpit where you can see every negotiating agent, open its conversation, and talk to it is a real product (Tacto's own UI, in your screenshots, goes in this direction).

---

## 2. How the arena works (the parts that shape the design)

| Mechanic | What it means for us |
|---|---|
| **Term sheets bind; nothing else does** | Each e-mail can carry 0–3 term sheets. Each sheet must contain every `negotiable` field, using values from `term_options`. Prose never binds. |
| **Unstated terms close on the supplier's standard terms** | These are listed in the quote PDF. Always read the PDF and price the *closing* terms, not just the ones we see. |
| **Cited data is checked by ID** | Results are `verified` / `contradicted` (costs trust) / `irrelevant` / `duplicate`. At most 3 checks per message, so write one argument per sentence, with the figure next to its ID. Each ID counts once per case; a rival's quote counts once per supplier. |
| **Verified ≠ convincing** | Suppliers have a cost floor, need the boss's approval for bigger moves, and never concede without a move from us. True data can still meet "not our reality". The real lever is reading the supplier's *situation*. |
| **Tone is understood** | Leaking urgency, a budget, or the lack of an alternative hurts us. Threats and manipulation have consequences. Padding doesn't buy price. |
| **Statuses** | `open`, `final_offer` (push again and it may walk), `agreed` (we still have to accept), `walked_away`, `no_bid`. |
| **Clock** | **60 s per message**, counted from the supplier's reply. The supplier's own time (up to ~1 min) doesn't count against us. Three timeouts in a row end the thread. Default limit: 10 messages per thread. |
| **RFQ cases** | 2–3 suppliers in parallel threads. Accepting one ends the case. |
| **Live Final** | Poll `GET /v1/cases?set=final`. A wave lasts 8 min with a hard cap: anything still open ends with no deal. Up to 10 parallel sessions per key, 10 calls/s. |
| **Forbidden during the final** | Human input. Reading `/v1/events`, `/screen`, `/leaderboard`, `/results`. **This also applies to our UI** (see §6). |
| **Practice** | 10 hosted cases, 200 sessions per rolling 24 h, a full replay after every case. The sandbox (D01, D02) doesn't count against the quota. |

**What C contains** (`arena_kit/cost.py` implements it exactly):

- Price, split into units bought before and after the effective date.
- Uncovered need at the fallback price, plus fallback risk.
- Payment-term interest against the 60-day reference at 8 %.
- Freight by Incoterm.
- Late cost per day beyond the needed lead time.
- Expected defects minus chargeback.
- Tooling.
- Index clause path and index risk.
- For `stabilise` and `secure_supply` only: a **relationship charge** if we squeeze the supplier below its sustainable margin.

Two consequences matter most. Coverage is huge (a 12-month deal on a 24-month need can push C above the opening offer, which scores 0). And breaking a must-have scores 0.

---

## 3. What I found in the data (the "edge")

The package is three years of history in 24 tables (SQLite + CSV): `facts.json` with 10,356 citable IDs, 46 contracts, and 208 letters and notes. A full dossier pass gave these findings.

**The correspondence is coded.** Filenames are `YYYYMMDD-<supplier>-<suffix>`:

- `N` = noise (46 files: holidays, new contact, ISO certificate…).
- `P` = "overdue invoices". These are the supplier's complaints about *our* late payment, which it can use against us.
- `P01–P19` = the trigger letters of all 19 practice cases.
- `M1–M6` = the situation notes. This is where the levers are.

**Supplier situations repeat as templates.** Each one is backed by a news item and/or a remark on the current quote (`quote:73xxxxx`, `rfq_id = NULL`; an inner join on `rfqs` silently drops these):

| Situation tag | Example evidence | Lever |
|---|---|---|
| Cash squeeze | Kalwisz, Wimbacher, Tarsevi, Wälzhammer, Weißacher: "pay within 10 days", restructuring/credit news | Trade faster payment for price. Their cash is worth more to them than our 8 %, so it's cheap for us. |
| Hedged input costs | Donautal, Vesmo, Kabelwerk, Inox Center: "covered at fixed prices until March 2027" | Refuse or delay an index pass-through, because their costs haven't moved yet. |
| Head-office price freeze | Selvbrunn, Brucker, Kaltenbrunn, Konvertek | Price is frozen, so move payment days, call-off flexibility, and lead time instead. |
| Refocus / "not strategic" | Wälzlager-Zentrum Süd, Mairhofer, Saalach | Little leverage. Shift volume to the alternative. |
| Owner not tracking costs | Brandlhuber, Dralveck, Lindlbauer, Ilzauer… "own spreadsheet, last updated two years ago" | Correct index data wins the argument. |
| Full order book vs free capacity | Full: Hrvelec, Obermaier, Ravensteiner. Free: Fuchsreiter, Leitner, Dralveck | Full: trade a binding commitment for price and capacity. Free: push hard on price. |
| Open book | Donautal, Werdenfels: "offered to walk us through their calculation" | Ask for the cost-breakdown XLSX. |

**Quantitative anchors per case** come from a handful of tables:

- `should_cost`: plant-specific (±5 %) or generic German (±5–15 %, apply the country factor: CZ/PL ≈ 0.8–0.85).
- `cost_drivers` × `index_values`: the *index-justified* change.
- `negotiation_history`: how much each supplier usually gives back. Some "accepted below full cost".
- `invoices`: our own late payments.
- `sourcing`, current quotes, and scorecards: who the alternatives are.
- `contracts`: notice periods.

Example, P01 Brandlhuber. The letter asks +9.5 % (→ €138.55) from 1 Nov. But:

- The contract fixes prices per calendar year (`ctr:4600070110#3.1`).
- The index-justified change is only about +2.2 %.
- The current price of €126.53 is already *below* should-cost of €132.64. That's a stabilise category, so squeezing the supplier triggers the relationship charge.

The right answer here is not "push to the floor".

**Gotchas** (from KNOWN_ISSUES):

- OTD differs by 10–30 points depending on the reference date.
- Prices are quoted per `price_unit` (1/100/1000).
- `sup:71999` is a duplicate of `sup:70210`.
- Index series end in different months, so always use the latest value per series.
- The Sunday 08:00 release adds new news, letters and a memo, and hidden cases may cite them.

---

## 4. Research: what won the previous edition (EHL Munich, 10–11 Oct 2026)

This exact arena ran two weeks ago at the European Hackathon League Grand Finale. Public repos and READMEs show what worked:

| Team | Live Final | Notable |
|---|---|---|
| **sellm** | 1st on points: 351.6, 29/29 deals | Code builds the price path and term sheets. `claims.py` supplies data arguments. `intel/` holds per-supplier dossiers. LLM for planning and writing. |
| **Codacabana — ProcureCabana** | 2nd on points (347.0), **won the jury & the track** | (1) *Prepare*: AI researchers build a dossier, then **rehearse against a simulated supplier**. (2) *Negotiate*: an analyst reads mood and tactic, code sets the terms, a writer drafts the e-mail with evidence. (3) *Close & learn*: code accepts the cheapest valid offer and remembers the outcome. The runner answers the oldest reply first and never misses the 60 s clock. It branches on **what the data says**, never on case IDs. |
| Fake It Till You Make It | 3rd (341.5), saved the most € | Per-supplier dossier, situation tags → which levers are cheap for us and valued by them. |
| makeAnother.md | 5th | For each lever combination, computes the price where the supplier hits its estimated cost floor, then prices it with C. |

The consistent lesson across all of them: **code owns every binding number; the LLM reads the supplier and writes the words.** The top 4 were within about 10 points of each other, so the margin came from reading the supplier and pricing the levers. The jury chose the team with the clearest story, which is exactly where a strong cockpit UI helps.

---

## 5. Proposed architecture

```
                        ┌──────────────────────────────────────────┐
                        │            COCKPIT UI (web)              │
                        │  left: agents/threads list (WhatsApp)    │
                        │  right: chat + term-sheet & € cards      │
                        └───────────────┬──────────────────────────┘
                                        │ REST + SSE (live events)
┌───────────────────────────────────────▼──────────────────────────────────────┐
│                         BACKEND (Python 3.12, FastAPI)                       │
│                                                                              │
│  Orchestrator / Runner ── one Negotiator per case; RFQ = parallel threads;   │
│      │                    deadline guard (60 s/msg, wave cap), resume,       │
│      │                    event log → JSONL + SSE                            │
│      ▼                                                                       │
│  1. Dossier builder  (pre-session, no clock)                                 │
│       SQL over world.sqlite + correspondence + Sunday release →              │
│       supplier profile, situation tags, should-cost, justified index Δ,      │
│       alternatives, notice check, verified claim library (ID + figure)       │
│  2. Pricing engine   (pure code, arena_kit.cost)                             │
│       C for every candidate sheet, supplier-margin estimate, lever values,   │
│       concession path, equal-cost packages (2–3 sheets), accept/walk rule    │
│  3. Analyst (LLM)    reads each reply: status, tone, what it values, what it │
│       refused, documents (quote PDF, cost XLSX, 8D)                          │
│  4. Writer (LLM)     turns the chosen sheets + claims into a short e-mail;   │
│       guard strips unknown IDs, checks figures, never leaks budget/urgency   │
│  5. Copilot (LLM)    the chat you talk to in the UI: explains, answers,     │
│       takes commands in practice mode (never in the final)                   │
│                                                                              │
│  arena_kit (official) : ArenaClient · play/RemoteTable · cost · docs · data  │
└──────────────────────────────────────────────────────────────────────────────┘
          │ HTTPS X-API-Key                         │ local
   arena.tacto.ai (practice/sandbox/final)    arena-sim  +  our own supplier simulator
```

Key design decisions:

1. **The engine is headless and ranks on its own.** The Live Final runs `our-runner --set final` from a terminal and needs no UI. The UI is an observer and control layer on top of the same event log. If the UI crashes, no points are lost.
2. **Build on `arena_kit`, don't fork it blindly.** We reuse `ArenaClient` (safe retries, pacing), `cost.total_cost`, `docs.standard_terms`, `DataPackage`, and the `play_waves` logic. Our agent implements the kit's `decide(case, threads)` interface, so the kit's runner works as a fallback.
3. **Every decision is an event.** Examples: `dossier_ready`, `analysis`, `candidate_sheets` (with C for each), `email_sent`, `reply`, `claim_results`, `accept`, `walk`. Each carries a short "why" line. These events drive the chat UI live, the replay, and the pitch ("why did your agent write that?").
4. **Speed budget.** The dossier is built before the session opens (no clock). Inside the 60 s we only have the analyst + writer calls, so use a fast model or low effort, with the deterministic naive or closing move as a fallback at around 45 s.
5. **Own supplier simulator.** This is a local opponent built from the data situation tags (cash-short foundry, hedged distributor, frozen group…), so we can iterate without spending the 200/day quota. ProcureCabana did this.

---

## 6. The cockpit UI (my reading of your intent — to be confirmed)

**Your screenshots** show a Tacto/BMW-style "Buyer Hub":

- A light left sidebar with sections: Negotiation Agent, Guided Buying, Purchase Requests, Find Items, Contracts, Your Todos, Conversation History, Admin.
- A user chip ("Dennis Winter") at the bottom.
- A large central chat with a message box ("Type in your message or search…").
- The first shot shows a German supplier e-mail thread rendered inside the chat ("AW: Preisverhandlung zu Angebot … 23.000 €"), with sender details and a price on the right.

**Your MVP direction:** a cockpit that feels like **WhatsApp**. The left column lists the bots and agents by name. Click one, and the right side shows its chat, which you can interact with.

Concrete mapping I'd propose (pending your input):

| Area | Content |
|---|---|
| Left list ("chats") | One row per **negotiation**: supplier avatar and name, case type badge (Price ↑ / Renewal / RFQ…), last message preview, status dot (open / final offer / agreed / walked), unread count, live € saved. Pinned at the top: **Buyer Copilot** (our own agent you talk to). Possibly the specialist agents (Researcher, Analyst, Writer) as their own "contacts". |
| Chat view | Supplier e-mails and our e-mails as bubbles (ours on the right). **Term sheets** render as cards with each field and its C. **Claim results** appear as small ✓/✗ chips. Attachments (quote PDF, cost XLSX) render as file bubbles. Internal agent reasoning shows as grey "system" bubbles you can expand. |
| Header / side panel | Case file summary, must-haves, alternative, C_open / current best / our target, countdown (60 s and wave cap), dossier tags (e.g. "cash squeeze", "hedged until 03/2027"). |
| Composer | Practice mode: talk to the Copilot ("why 129.90?", "open P01", "try 3 sheets with 90 days"). **Final mode: read-only**, because no human input is allowed. |

Rule constraint: during the Live Final the UI may show **only our own sessions and threads** (`GET /v1/sessions/...`). It must never touch the leaderboard, events, screen, or results endpoints, and the composer has to lock.

---

## 7. Plan (to code freeze Sun 13:00 — note: clocks go back tonight, 03:00 → 02:00)

| Phase | When (approx.) | Deliverable | Ranks? |
|---|---|---|---|
| **0. Setup** | Sat evening, 1 h | Key from arena.tacto.ai/apply (if not yet), `uv sync`, `arena me`, naive agent on P01 + sandbox; repo skeleton (`engine/`, `server/`, `web/`) | prerequisite |
| **1. Dossier + pricing engine** | Sat night, 3–4 h | Dossier builder (SQL + tag classifier on notes and quote remarks), claim library of verified ID+figure sentences, lever pricing with C, concession path, 2–3 equal-cost sheets, accept/walk rule | **yes** |
| **2. Negotiator agent** | Sat night → Sun early | Analyst + writer LLM calls with guards, RFQ multi-thread handling, deadline guard, JSONL event log; run all 10 practice cases, read replays, iterate | **yes** |
| **3. Cockpit MVP** | in parallel with 2 if two people, else after | FastAPI + SSE over the event log; WhatsApp-style React UI (list + chat + term-sheet cards); Copilot chat in practice mode | pitch |
| **4. Sunday release + hardening** | Sun 08:00–12:00 | `arena data` after 08:00, merge new facts, pre-flight one practice case, final-rehearsal on `arena-sim --final-rehearsal`, parallel 10, logs to file, laptop on power | **yes** |
| **5. Submit** | Sun 12:30–13:00 | Repo + README + commit hash + approach description; runner started before 13:30 | required |
| **6. Pitch** | Sun 15:10 (if top 5) | 5 min: the cockpit replaying one negotiation, explaining each move | jury |

**Priority call:** points come only from the headless engine (phases 1–2–4). The cockpit wins the jury and becomes the product. If time gets tight, the engine comes first and the UI turns into a replay viewer of the event log.

---

## 8. Constraints of my environment

My sandbox has **no internet access** to arena.tacto.ai or GitHub (web search works, page fetches don't), and only Python 3.10 (the kit needs 3.12). Your other hackathon project had the same setup. Same working mode as before: I write the code, you run `uv run …` on your Mac, and results/logs land in a `runs/` folder that I then read and analyse. The UI I can type-check and preview locally.

## 9. Open questions for you

1. **What exactly are the left-hand "contacts"?** Each live supplier negotiation? Our internal agents (Copilot, Researcher, Analyst, Writer)? Or both?
2. **Should the chat be a control surface** (you instruct the agent in practice), **or a viewer** (watch plus ask "why")? Both modes are possible as long as it is read-only during the final.
3. **Stack preference:** React + Tailwind + FastAPI is what I'd propose. And which LLM: Anthropic (`claude-opus-5-5` per the kit's .env) or OpenAI?
4. **Team size / who builds what,** and do you already have the arena API key?

---

### Sources

Local: `negotiation-arena-kit-main/README.md`, `brief/brief.md`, `brief/api.md`, `brief/submission.md`, `starter-kit/README.md`, `starter-kit/arena_kit/*.py`, `data/README.md`, `data/company.md`, `data/KNOWN_ISSUES.md`, `data/SCORECARD.md`, `data/world.sqlite`, `data/correspondence/*`, `Notes.md`, `negotiation_arena_slides.md`, `images/*`.

Web (previous edition):

- [stegra05/ehl-final-procurecabana](https://github.com/stegra05/ehl-final-procurecabana)
- [Amiad2/taco-sellm](https://github.com/Amiad2/taco-sellm)
- [CL1nu5/munich-ehl-2026-final](https://github.com/CL1nu5/munich-ehl-2026-final)
- [TakTiKa-Hackaton/ai-agent-tacto](https://github.com/TakTiKa-Hackaton/ai-agent-tacto)
- [european-hackathon-league submissions](https://github.com/european-hackathon-league/submission-fe13ca96-b786-4945-9e8a-b9e8a0479f0c-1413065282)

arena.tacto.ai (live board, FAQ) is blocked from my sandbox, so I could not open it.

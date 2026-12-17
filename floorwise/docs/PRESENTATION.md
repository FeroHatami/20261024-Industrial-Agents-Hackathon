# Floorwise: presentation plan

Built from every doc in the repo, the challenge text and a code graph (`docs/presentation/code-graph.html`, built with graphify: 964 nodes, 2,723 edges, 54 communities). Every number below is either re-run on 2026-10-24 (marked ✔ re-run) or copied from `docs/STATUS.md` / `docs/JUDGING.md` (marked ◦ docs). Re-run `uv run fw check` on the pitch laptop before quoting any ◦ number.

## 1. What the judges decide, and what that means for us

| Stage | Format | What wins it |
|---|---|---|
| Online review | demo video + short technical explanation + repo | The video picks the **four finalists**. The first 15 seconds must show something no other team shows. |
| Final pitch (Tacto) | **3 min + 1 min Q&A** | One story, one live moment, one proof, one honest limit. |
| Scoring | 55 correctness · 25 interaction · 10 creativity · 10 demo | We are strongest on the 55. The pitch must make the 25 and 10 feel just as strong. |

Judges are people from industry (UVC Partners, Anthropic, Synera) who will ask "is this useful, and is it real?". So the pitch has two jobs: **technically impressive** (proof, not adjectives) and **a business that makes sense** (who pays, for what).

## 2. The one-sentence story

> **"Floor plans are drawings. Floorwise turns them into a building you can talk to, and tells you what a change will break before you make it. Claude handles the language; deterministic code owns every number."**

The spine is the neurosymbolic split: it is the technical story (exact answers), the cost story (known questions use zero tokens) and the trust story (no hallucinated distances) in one idea.

## 3. Thirteen proof points, ranked by impact on a judge

Each has a claim, evidence and the line to say.

1. **The LLM never touches a fact.** ✔ re-run: `floorwise/core` has zero imports of `llm`, `agent`, `anthropic` or `openai` (graph and grep agree). *Say:* "Models hallucinate geometry. Ours is not allowed to compute it." *Show:* the code graph with `core` as an island.
2. **Exact to the centimetre.** Route model 2,130/2,130 vs the dataset. ✔ re-run (all sources 100 %).
3. **Checked against someone else's implementation.** 7,200/7,200 route and closure comparisons vs the kit's independent router, over 240 buildings. ✔ re-run. It was mutation-tested: sabotaging the door rule made 116 rows fail. ◦ docs. *Say:* "We tested the test."
4. **Benchmark.** Kit evaluator 138/138 on dev; 653/655 train+dev; 145/145 test questions parsed by rules with no fallback, at $0 API cost. ◦ docs. The 2 misses are a 9-way duplicate room name ("Büro"), which we ask back about in chat.
5. **Zero tokens for known questions.** Chat answers counts, rankings and areas locally ("Computed locally · no model tokens"); unfamiliar wording goes to Haiku at 39/40 for under a cent; the whole benchmark runs offline. *Say:* "It costs nothing to ask where the toilets are."
6. **The shock moment: what breaks if this lift closes?** Factory Office lift: general access loses 0 rooms, step-free access loses 29 of 56. ◦ docs (unit-tested in `tests/test_insights.py`, which passed, ✔ 57/57). *Say:* "To most people nothing changes. For a wheelchair user, half the building disappears."
7. **Every single point of failure, ranked in seconds.** The fast resilience pass equals the slow "rebuild the graph per closed element" definition. On the 1,623-space OSM building: about 3 s vs 102 s (34×). ◦ docs.
8. **A verified fix, not a suggestion.** "Can a 1.1 m trolley reach the print room?" → widen door O0015 from 0.9 to 1.1 m. Preview does not mutate; the before and after reachable-room counts match an independent recomputation. Apply changes the model, not the building. ◦ docs.
9. **Honesty as a feature.** Human routes never teleport through free "outside" hops or walk through furniture. Of 160 sampled pairs: 134 validated, 26 guidance withheld, **0 invalid** emitted. Limits are written down. ◦ docs. *Say:* "It says 'I can't guide you safely here' instead of walking you through a desk."
10. **A dataset-scale finding.** 280 buildings, 16,223 rooms: 100 % / 69 % / 12 % of rooms reachable for anyone / step-free / a 1.1 m trolley; one building in four has a single lift whose closure strands at least a quarter of the step-free building. ◦ docs, `eval atlas`. Caveat: generated and inferred data, so it tests the tool, not the real world.
11. **Directions a person can follow.** Decision points only, one landmark per turn, floor changes as their own step, "assume the main entrance" for newcomers, needs remembered as chips, at most one clarification, a spoken overview of 4 parts or fewer. This is the 25-point rubric word for word.
12. **It looks like a product.** Dark 3D stage, first-person preview with a seekable timeline, linked plan, floor scopes, a 280-building compile survey in 11 s, voice in and out, phone layout. 64 desktop + phone Playwright checks. ◦ docs.
13. **Engineering you can trust.** 57 unit tests ✔ passed in 7 s, 8 eval layers (L0–L7), a Benchmark Lab UI with run ledger and clustered CIs, provider-neutral LLM layer (Claude and Groq), a 400k-token spend cap and per-turn usage reporting.

If time runs short, keep **1, 3, 6, 8, 9**. They are the five that no competitor will have.

## 4. The graph visual (what to show)

Use the graphify output in `docs/presentation/code-graph.html` (open in a browser) for one slide. The facts it supports:

- **God nodes:** `Building` (153 edges), `Session` (65), `Constraints` (56), `RouteGraph` (40), `plan_route` (35). The whole product is a small, central scene graph with everything else attached to it.
- **No import cycles** in the codebase.
- **Language and geometry are separate layers:** `core` never imports `llm` or `agent` (the dependency only points one way). `agent` calls `core` through `Session`, `solve` and the typed tools in `tools.py`. Say this visually: highlight `core` as the hub that everything points at, with the LLM layer on the outside. (I checked the one-way import rule with grep; I did not measure "only through Session", so do not say that.)
- **88 % of edges extracted from code, 12 % inferred** (avg confidence 0.91). This is a real graph of our real code, not a diagram we drew.

Suggested architecture slide (redraw cleanly in the deck):

```
 voice / text ──► Claude: parse · link · ask back · explain      (words only)
                        │ typed tools
                        ▼
                    Session ──► core: scene graph (Building → Floor → Space → Item)
                                  ├─ route graph = the dataset's exact model + constraints
                                  ├─ geometry: areas, walls, stacking, 3D
                                  ├─ resilience: every single point of failure
                                  └─ fixes: verified what-if edits
 floor-plan PNG ──► CV regions + doors ──► optional vision labels ──► draft ──► human confirms ──► building.json
```

## 5. Business case (our proposal, not evidence)

Nothing in the repo is a business plan. These are hypotheses to state as such and to be ready to defend. Do not quote market sizes we have not sourced.

**Problem.** Floor plans are PDFs. The person who knows where things are leaves. Nobody can answer "what breaks if lift 2 is down?" without walking the site.

**Who pays (in order of pull):**

1. **Facility and operations managers** (factories, campuses, airports, hospitals). Pain: changes happen weekly and impact is unknown. Product: closure and door what-ifs with a verified result.
2. **Accessibility and compliance leads.** Pain: step-free access is checked once and drifts. Product: step-free and width-profile reach per building, with weak points ranked. We **support** audits; we do not certify.
3. **Logistics and production.** Pain: blocked aisles and wide loads. Product: min-door-width routing and delivery reach.
4. **Visitors and new staff** are the users, not the buyers. They are the proof it works.

**Wedge.** A one-off **"Building Resilience Report"** generated from plans the customer already owns: share of rooms still reachable after the worst single closure (we compute this today: 0.482 step-free on the demo factory), the ranked weak doors and lifts, and the cheapest verified fixes. It needs no beacons and no survey. That is the deployment advantage over positioning-based indoor maps.

**Model.** Per-building annual subscription for the live conversational map and what-if tool; pilot report as the paid entry; later an API into facility-management and CAFM systems. Per-turn cost is near zero for known questions, so margins are good (all numbers in `docs/STATUS.md`: known questions make zero model calls). Pricing: to be validated with pilot customers.

**Why us / defensibility.** Exactness (we can show proof), plan-first onboarding (minutes, not a survey), and the eval harness, which lets a customer trust each new building.

**Competitive framing.** Indoor-map vendors (MazeMap, Mapsted, Pointr, Google indoor maps) typically depend on surveys or beacons for positioning. We do not do live positioning; we start from the plan. Verify their current offerings before naming them on stage.

**Roadmap the judges will like:** QR at doors for exact position (deep links `?at=` already work), WebXR AR on Android, multi-building walkways (a graph-only change), live updates from barcode or RFID through `move_item`, an IFC import. Source: `docs/BACKLOG.md`.

## 6. The 3-minute final pitch

Timing is tight, so one live moment only; keep the recorded fallback playing if anything stalls.

| Time | Beat | What the audience sees and hears |
|---|---|---|
| 0:00–0:15 | Hook | Wheelchair user, campus, one question. "Floor plans are drawings. We made the building answer." |
| 0:15–0:50 | Route | Ask by voice: "I use a wheelchair. Lab 2.17 to Lab 4.26?" The understanding card, then one decision at a time with a landmark; start the first-person preview. 49.7 m, step-free. |
| 0:50–1:20 | Shock | "Lift 2 is closed." Previous route as a ghost, new route 96.1 m. Cut to the factory: 29 of 56 rooms cut off. "Nothing changes for most people. For this one, half the building vanishes." |
| 1:20–1:50 | Fix | "Can a 1.1 m trolley reach the print room?" Verified widening 0.9 to 1.1 m; before and after counts; Apply. "A work order, not a guess." |
| 1:50–2:20 | Why it is right | Code graph slide: LLM island, bridge, exact core. "7,200 of 7,200 against the organizers' own router. 138 of 138 on dev. $0 per known question." |
| 2:20–2:45 | Business | Resilience Report wedge, who pays, plan-first onboarding. |
| 2:45–3:00 | Honest close | "Reconstructed plans are drafts you confirm. We withhold guidance we cannot verify." Then the ask. |

Existing script and numbers: `docs/DEMO.md`. It covers 3 minutes but spends 40 s on PNG ingest; for the final, move ingest to the video and use the time for the business beat.

**Video (10 pts, and the finalist gate).** Same arc, 2 to 3 minutes, but add: the PNG-to-building draft (ingest and review), the chair ranking showing "no model tokens", the Benchmark Lab front page (inspection sheet) for two seconds, and the code graph. Record with live Claude if it works; the scripted capture (`runs/demo/fallback.webm`, opt-in via `FLOORWISE_CAPTURE_DEMO=1`) is labelled in its own docs as scripted at the chat transport, so say "recorded" not "live" if you use it.

## 7. Q&A prep (1 minute, so rehearse short answers)

| Likely question | Answer, drawn from the repo |
|---|---|
| Is this just a benchmark solver? | Benchmark answers use the same core as the app. Known wording is rule-parsed, unknown wording goes to the LLM; the Lab runs perturbed wording (630/630) and metamorphic invariance (898/898). |
| What happens on an unseen building? | No building-specific code (rule 2 in `AGENTS.md`); Sunday command `run_benchmark` is one line, offline-capable. The Sunday file format is not yet announced; the adapter reads JSON, JSONL and CSV. |
| Where does the LLM fail? | Wording outside the 15 question families: fallback to the tool-using agent, live-tested but not fully evaluated. Ambiguous names: asks back once. |
| Does it work with real, scanned plans? | Procedural plans: rooms 1.00, doors 1.00. OSM doors 0.72, Swiss 0.67. We call output a draft and require confirmation. |
| Voice? | Browser speech in and out; not yet verified on physical hardware. Say so. |
| Several buildings? | **Not built.** The data is single buildings. Answer: a graph change (walkway edges between entrances), next step in the roadmap. |
| Live positioning, AR? | Not built. Plan: QR at doors, then WebXR on Android; BLE and WiFi need a native app and site survey (see `BACKLOG.md`). |
| Can you certify accessibility? | No. We compute reach from the supplied model; certification requires a physical survey. |
| Cost? | Known questions: zero model calls. Unfamiliar wording: Haiku, under a cent. The chat agent: Opus with caching, capped at 400k tokens per process. |
| How do you know the routes are right? | Three independent checks: the dataset's 2,130 answers, 7,200 comparisons against the kit's router (mutation-tested), and a walk-validity check on emitted routes. |

## 8. Gaps to close before the pitch (honest list)

None of these are claimed as done anywhere in the repo.

1. **There is no slide deck.** `docs/STATUS.md` says so. Build 6 slides from §4 and §6.
2. **Interaction suite on Claude was only partial** (4 of 8 conversations). Re-run `uv run --env-file .env python -m eval interaction` after the fixes, because interaction is 25 points.
3. **Voice on real hardware, projector contrast, FPS on the pitch laptop** and **three uncoached users** are unchecked (`docs/UX_AUDIT.md` has the script). Do the voice and projector checks on site.
4. **Level 3 "several buildings" is missing.** It is the only challenge level with no implementation. A walkway-edge join is described as graph-only; if there is spare time it is the cheapest creativity and scale win.
5. **Sunday building:** be ready to run `fw bench` as soon as the format is released.
6. **Business slide needs one real data point.** Even one conversation with a facility manager changes "hypothesis" into "evidence".
7. **Environment:** `uv` is not installed on this machine, although `.venv` works (I ran tests and gates with `.venv/bin/python`). Install it or the documented `uv run fw ...` commands will fail on the pitch laptop.

## 9. Things not to say

- "Live positioning", "AR", "certified accessible", "as-built". None exist.
- "100 % on the benchmark." It is 653/655 on train+dev; the two misses are the 9-way duplicate name.
- "Walking distance" for exit-rooted impact numbers; those include graph penalties (ADR 002).
- "Live" for the scripted fallback recording.

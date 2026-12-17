# Industrial Agents Hackathon 2026: Floorwise and Parley

Two AI-agent projects built at the Industrial Agents Hackathon, for people who work with buildings and with suppliers:

- **Floorwise** lets anyone ask a building the way: *"I use a wheelchair, take me to the nearest toilet"*, *"lift 1 is closed, what changes?"*, *"fire in the canteen, how fast is everyone out?"*. It is for visitors, technicians and facility managers.
- **Parley** negotiates with suppliers by e-mail for a procurement buyer and keeps a person in control: every number comes from code, every claim is checked, and big deals wait for approval.

Both follow one rule: **the language model talks, deterministic code owns every number.**

## At a glance

| | |
|---|---|
| Event | Industrial Agents Hackathon 2026 (Munich, 24 to 25 October 2026) |
| Tracks | Floorwise: Synera Track 01, *Talk to your building*. Parley: Tacto procurement negotiation arena |
| Stack | Python 3.12+ (FastAPI, shapely, networkx, SQLAlchemy), React + TypeScript + Vite, three.js and MapLibre (Floorwise), Anthropic Claude models |
| Status | Archived. Both apps run locally and offline; no live deployment is online |
| Live link | none |
| The two challenges | Briefs, submission files and run commands for each: [`docs/CHALLENGES.md`](docs/CHALLENGES.md) |

## Demo

![Floorwise demo: 3D building, step-free route, floor change, exit-access what-if](demo/floorwise-demo.gif)

The GIF is a 60-second cut of the narrated Floorwise product tour, recorded from the real interface. Full-quality videos (Floorwise overview, product tour, architecture) are on the [**demo-videos release**](https://github.com/FeroHatami/20261024-Industrial-Agents-Hackathon/releases/tag/demo-videos-v1). Parley screenshots are further down; its 3-minute click-through is in [`parley/RUN_ME.md`](parley/RUN_ME.md).

## The problem

- **Buildings.** Floor plans exist, but nobody can *ask* them. Signs do not know that a lift is closed, that you need a step-free route, or that one narrow door will queue 358 people in a fire. Chatbots that guess distances and routes are worse than no answer.
- **Procurement.** Buyers negotiate hundreds of supplier price increases and renewals by e-mail. It is slow, and an unsupervised agent that invents numbers or accepts a bad offer is a liability.

## The solution

| Part | Problem | How it is solved | Code | Tests |
|---|---|---|---|---|
| Floorwise: spatial core | Exact routes, reachability, what-if edits | Scene graph (building, floor, space, item) plus the organisers' door-graph route model; closures, step-free profiles and walking layer around furniture | [`floorwise/floorwise/core`](floorwise/floorwise/core) | [`floorwise/tests`](floorwise/tests) |
| Floorwise: language agent | Free-form questions, voice, asking back | Claude parses and explains; rules parse known wording for free; every answer shows its interpretation | [`floorwise/floorwise/agent`](floorwise/floorwise/agent) | `floorwise/eval` gates L0 to L7 |
| Floorwise: build from plans | Buildings only exist as images | CV finds rooms and doors, Claude vision labels them, floors are stacked into one `building.json` | [`floorwise/floorwise/build`](floorwise/floorwise/build) | gate L7 |
| Floorwise: fire and evacuation | "Which door should we widen?" | Exact evacuation as flows over time, responder routes, door synthesis, each fix re-solved | [`floorwise/floorwise/evacuation`](floorwise/floorwise/evacuation) | `eval/` |
| Floorwise: navigator UI | Answers must be followable | 3D floor stack, floor plan, first-person route preview, map, voice | [`floorwise/web`](floorwise/web) | `floorwise/web/tests` |
| Parley: engine | Negotiate without inventing numbers | Dossier, then strategy, then e-mail rounds; code prices term sheets, a guard checks numbers, IDs and leaks | [`parley/code/parley/parley`](parley/code/parley/parley) | [`parley/code/parley/tests`](parley/code/parley/tests) |
| Parley: autonomy | Keep a human in charge | Levels L0 to L3 enforced server-side; deals above EUR 250k or 1M always need a person | `parley/.../runtime` | pytest |
| Parley: cockpit UI | Watch and steer the agents | Chat-style cockpit with term-sheet cards, claim chips, approvals, benchmark view | [`parley/code/web`](parley/code/web) | vitest, Playwright smoke |

## Architecture

```mermaid
flowchart LR
  subgraph FW[Floorwise]
    U1[Voice or text] --> A1[Claude: parse, link, ask back, explain]
    A1 --> S1[Session]
    S1 --> C1[Spatial core: scene graph, door graph, constraints, what-if]
    P1[Floor plan images] --> B1[CV regions and doors, Claude vision labels] --> C1
    C1 --> V1[3D and plan UI with route and impact]
  end
  subgraph PL[Parley]
    E1[Supplier e-mail] --> AN[Analyst reads it]
    AN --> ST[Strategist in code: prices and claims]
    ST --> G[Guard: numbers, IDs, leaks]
    G --> AP{Autonomy L0 to L3}
    AP -->|inside envelope| W[Writer sends e-mail]
    AP -->|above limit| H[Person approves]
    H --> W
    W --> E1
  end
```

The key decision in both: the model never produces a number. In Floorwise it hands a structured query to the spatial core and only phrases the result. In Parley the strategist is plain code (see [ADR-0002](parley/05-Decisions/ADR-0002-Code-Owns-Numbers.md)), and the writer's rewrite is discarded in favour of a template if the guard finds any change in numbers.

## Screenshots

Floorwise (current app, taken 17 December 2026 against the built web app):

| | |
|---|---|
| ![3D building](docs/screenshots/floorwise-01-building-3d.png) | ![Quick answer](docs/screenshots/floorwise-02-quick-answer.png) |
| The whole building as a 3D floor stack | "Toilets": nearest one, 16 m, step by step |
| ![Floor plan](docs/screenshots/floorwise-03-floor-plan.png) | ![Fire test](docs/screenshots/floorwise-04-fire-test.png) |
| The same floor as a labelled plan | Fire test: 358 people out in 155 s, with the door to widen |

Parley (the files in `parley/night/screens`, written by its Playwright smoke test):

| | |
|---|---|
| ![Negotiation](parley/night/screens/03-first-bubbles.png) | ![Approval](parley/night/screens/04-approval.png) |
| A supplier's price increase and our counter, with savings and dossier | A deal above the limit waits for the managing director |
| ![Term sheet](parley/night/screens/05-term-sheet-sheet.png) | ![Benchmark](parley/night/screens/09-bench.png) |
| A parsed term sheet and where the total cost comes from | Benchmark against simulated suppliers, 22 cases |
| ![RFQ](parley/night/screens/11-rfq-three-bidders.png) | |
| An RFQ with three bidders in parallel | |

## Results

Measured on 17 December 2026 on an Apple-silicon Mac. Nothing here used a live model.

| What | Result | Reproduce |
|---|---|---|
| Floorwise unit and integration tests | 563 passed, **4 failed** (see below); same result in a fresh clone | build the web app first (see Run), then `cd floorwise && uv run pytest` |
| Floorwise offline route gate (`eval gates`, L0) | **917 of 2,130** against the dataset copy in this repo | `cd floorwise && uv run python -m eval gates` |
| Floorwise evacuation demo, Canteen 0.28, 358 people | planned flow 155 s, classic heuristic 165 s, everyone to the nearest exit 260 s | UI: *Building tools, Fire test, Quick fire test* |
| Parley checks | 141 pytest, 8 vitest, lint, web build and 2 Playwright end-to-end tests pass, also in a fresh clone | `cd parley && make setup && make check` |
| Parley benchmark vs simulated suppliers | 22 cases, 22 deals, average score 0.923 against 0.0 for "accept the first offer" | `cd parley && make bench` |

Two things you should know:

- The Floorwise README in [`floorwise/README.md`](floorwise/README.md) reports 2130/2130 on this gate (and 138/138 on the dev benchmark), measured with route model v1.1.0 after the organisers recomputed their expected answers. Re-running the gate here on 17 December 2026 gave 917/2130, and 4 unit tests that compare against independent reference implementations fail (route lengths differ, for example 20.481 m against 20.224 m). The likeliest cause is that the dataset copy in this repo holds older expected answers than the ones the team scored against, but I did not confirm that. Treat the team's numbers as **recorded, not reproduced**.
- Parley's benchmark runs against **our own simulator** (hidden floor = should-cost plus noise plus persona margin). Scores are indicative; they say nothing about real suppliers.

## Run

Prerequisites: [uv](https://docs.astral.sh/uv/), Python 3.12 (Floorwise accepts 3.12+; Parley needs exactly 3.12), Node 20+ (Floorwise's Dockerfile builds with Node 22), GNU make. Environment variable **names** are listed in [`.env.example`](.env.example).

**Floorwise** (works without an API key; chat and vision need `ANTHROPIC_API_KEY`):

```bash
cd floorwise
uv sync
cd web && npm install && npm run build && cd ..
uv run uvicorn server.app:app --port 8000        # open http://localhost:8000
# with a key: cp .env.example .env, then add --env-file .env
```

**Parley** (no key needed; it uses a deterministic fake LLM and simulated suppliers):

```bash
cd parley
make setup      # venv, Python and web dependencies, Playwright Chromium
make demo       # seeds three finished negotiations, serves http://localhost:8000
```

## Deploy

No deployment is online. Floorwise ships a single `Dockerfile` (FastAPI plus the built React app, port 7860 or `$PORT`) and a `render.yaml`; [`floorwise/docs/DEPLOY.md`](floorwise/docs/DEPLOY.md) ranks free hosts, with Hugging Face Spaces (Docker) first and Render second. To deploy again: build the image from `floorwise/`, set `ANTHROPIC_API_KEY` (and optionally the voice keys) on the host, and make sure the dataset in `floorwise/docs/industrial-agents-hackathon-2026` is in the build context. Parley is a local demo and has no deployment config.

## Repository map

| Path | Content |
|---|---|
| `floorwise/` | The Floorwise project: `floorwise/` core, `server/` API, `web/` UI, `eval/` gates, `tests/`, `SUBMISSION/` |
| `floorwise/docs/` | Floorwise docs, pitch decks (`presentation/`), and the organisers' kit and dataset (`industrial-agents-hackathon-2026/`) |
| `floorwise/demo-video/` | Scripts that record and narrate the demo videos |
| `parley/` | The Parley project and its Obsidian vault: vision, research, architecture, roadmap, decisions |
| `parley/code/parley/` | Python engine, API and tests; `parley/code/web/` is the React cockpit |
| `parley/resources/tacto-arena-kit/` | The organisers' arena kit and test world (own licence files) |
| `docs/` | `CHALLENGES.md` (both challenges: briefs, submission files, run commands) and the Floorwise screenshots used here |
| `demo/` | The demo GIF; the full videos are release assets |
| `.env.example` | All environment variable names, no values |

Each project keeps the layout its tooling expects (the dataset path is wired into the Floorwise code and tests), so there is no separate top-level `data/` folder. The sample data lives in `floorwise/docs/industrial-agents-hackathon-2026/data` and `parley/resources/tacto-arena-kit/data`.

## What is real and what is not

**Floorwise**
- Computed: routes, reachability, closures, evacuation flows and door fixes come from deterministic code. A "re-solved" fix means the engine re-ran its own model; it is not validated against Pathfinder, PyroSim or a real drill.
- There is no fire or smoke model, no live occupancy (people counts are estimates from seats or numbers you give), and it is not a compliance check.
- The demo is schematic and manually anchored. Guidance is withheld where no safe passage exists: 26 of 160 sampled walking routes.
- The live-LLM checks (`rehearse`, `interaction`, parser comparisons) were last run before the route-model change, so they are stale. Chat and vision need a key and were not re-run for this archive.

**Parley**
- The real LLM was **never called** in the recorded runs; everything uses the fake provider. `LLM_ENABLED=1` with a key switches on the analyst and writer (guarded, with template fallback), but that path is untested here.
- Suppliers are simulated; no real mailbox was touched. SMTP/IMAP exists but is off and localhost only.
- Case files were built by us from the trigger documents; the assumptions are listed in `knowledge/cases.py`. Attachments are markdown or JSON only, and the policy editor only sets the autonomy level.
- Not solved: the kit's scripted arena simulator scores 0.12 to 0.53 on case S03 because it floors at 90 percent of its opening price regardless of cost; we decided not to tune for it.

## What I would do next

1. Bring the dataset's expected answers to route model v1.1.0, fix the four failing tests, and re-run the gates so the headline numbers are reproducible again.
2. Re-run the live Claude suites for Floorwise and publish the numbers.
3. Parley: run it against a real LLM and a real mailbox with a reply-waiting loop, add PDF and spreadsheet quotes, and stream the copilot.
4. Floorwise: positioning indoors and an AR view (both in [`floorwise/docs/BACKLOG.md`](floorwise/docs/BACKLOG.md)).

## Licence

No licence has been chosen for the code in this repository. The data under `floorwise/docs/industrial-agents-hackathon-2026` and `parley/resources/tacto-arena-kit` belongs to the organisers and keeps its own licences (CC BY 4.0, CC0 and ODbL for the Floorwise kit; see its `ATTRIBUTION.md`, and `LICENSE` and `LICENSE-data` in the Parley kit).

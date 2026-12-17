# The two challenges

The repository answers two separate challenges of the Industrial Agents Hackathon 2026. Each lives in its own top-level folder with its own setup and run commands. Nothing is shared between them.

| | Floorwise | Parley |
|---|---|---|
| Challenge | Synera Track 01, *Talk to your building* | Tacto Negotiation Arena, *an AI buyer that negotiates with industrial suppliers* |
| Folder | [`floorwise/`](../floorwise) | [`parley/`](../parley) |
| Organisers' brief | [`Hackathon Challenge - Talk to Your Building.pdf`](../floorwise/docs/Hackathon%20Challenge%20-%20Talk%20to%20Your%20Building.pdf) and [`industrial-agents-hackathon-2026/README.md`](../floorwise/docs/industrial-agents-hackathon-2026/README.md) | [`brief.md`](../parley/resources/tacto-arena-kit/brief/brief.md), [`api.md`](../parley/resources/tacto-arena-kit/brief/api.md), [`submission.md`](../parley/resources/tacto-arena-kit/brief/submission.md) |
| Organisers' data | [`floorwise/docs/industrial-agents-hackathon-2026/data`](../floorwise/docs/industrial-agents-hackathon-2026/data) (buildings, questions, scorer) | [`parley/resources/tacto-arena-kit`](../parley/resources/tacto-arena-kit) (world data, starter kit, simulator) |
| Our project README | [`floorwise/README.md`](../floorwise/README.md) | [`parley/README.md`](../parley/README.md), [`parley/RUN_ME.md`](../parley/RUN_ME.md) |
| Environment variables | [`floorwise/.env.example`](../floorwise/.env.example) | [`parley/code/parley/.env.example`](../parley/code/parley/.env.example) |

The root [`.env.example`](../.env.example) lists the names for both.

## Floorwise: Synera Track 01

**What the challenge asked for.** An agent that answers questions about a building and routes people through it (rooms, areas, step-free routes, closures, tours), and that can build a building from floor-plan images. Judging: correctness on the Sunday benchmark (55 points), plus the demo video and technical explanation. Four finalists pitch for 3 minutes plus 1 minute of questions.

**What the organisers required as the submission.** A `SUBMISSION` folder containing exactly `BENCHMARK.md` (one command to reproduce) and `answers.json`; earlier in the event a CSV with columns `question_id,answer`.

**Where ours is.**

| Item | Path |
|---|---|
| Submission package | [`floorwise/SUBMISSION/`](../floorwise/SUBMISSION) (`BENCHMARK.md`, `answers.json`) |
| Public-test CSV (145 answers) | [`floorwise/submissions/team_floorwise_test.csv`](../floorwise/submissions/team_floorwise_test.csv) |
| Technical explanation and demo notes | [`floorwise/docs/SUBMISSION.md`](../floorwise/docs/SUBMISSION.md), [`floorwise/docs/DEMO.md`](../floorwise/docs/DEMO.md), [`floorwise/docs/JUDGING.md`](../floorwise/docs/JUDGING.md) |
| Pitch decks | [`floorwise/docs/presentation/`](../floorwise/docs/presentation) |
| Demo videos | [release `demo-videos-v1`](https://github.com/FeroHatami/20261024-Industrial-Agents-Hackathon/releases/tag/demo-videos-v1) |

**How to run it.**

```bash
cd floorwise
uv sync
cd web && npm ci && npm run build && cd ..        # the web app; some tests need it
uv run uvicorn server.app:app --port 8000          # the app on http://localhost:8000
uv run fw submit                                   # rebuild SUBMISSION/ from the public test questions
uv run pytest                                      # tests: 563 pass, 4 known failures (see the root README)
uv run python -m eval gates                        # offline accuracy gates
```

Chat and floor-plan vision need `ANTHROPIC_API_KEY` in `floorwise/.env`; everything above runs without it.

## Parley: Tacto Negotiation Arena

**What the challenge asked for.** A buyer agent for the fictional pump maker Hollerau Pumpenwerke: read the case file and the data package, negotiate by e-mail with simulated supplier bots using term sheets, then accept an offer or walk away. Scored on the total deal, with an explanation of how the agent got there. The organisers' submission was a repo with a README (setup, variable names, command), a short description of the approach, and slides for the top five.

**What we built.** Not only an agent but a cockpit around it: a deterministic strategy engine (code owns every number, a guard checks every message), a supervised autonomy ladder, and a web UI. It runs against our own simulator built from the kit's world data.

**Where ours is.**

| Item | Path |
|---|---|
| Engine, API and tests | [`parley/code/parley/`](../parley/code/parley) |
| Cockpit UI | [`parley/code/web/`](../parley/code/web) |
| Description of the approach | [`parley/README.md`](../parley/README.md), [`parley/01-Vision`](../parley/01-Vision), [`parley/03-Architecture`](../parley/03-Architecture), [`parley/05-Decisions`](../parley/05-Decisions) |
| Results of the overnight build | [`parley/night/MORNING_REPORT.md`](../parley/night/MORNING_REPORT.md) |
| Earlier engine | branch `parley/legacy-engine` |

**How to run it.**

```bash
cd parley
make setup      # venv, bundled arena-kit, web dependencies, Playwright browser
make check      # lint, tests, web build, end-to-end smoke
make demo       # seeded demo on http://localhost:8000, no API key needed
make bench      # score against the simulated suppliers
```

**What is not covered.** The repository holds no record of a run against the organisers' hosted arena or its final waves; the benchmark above uses our own simulator. The organisers' command for that run (`uv run arena run --set final --agent llm`) is in [`brief/submission.md`](../parley/resources/tacto-arena-kit/brief/submission.md). No arena or LLM key is stored here.

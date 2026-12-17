# parley (engine)

The Python engine of the project: guard, events, claims, pricing, dossier, writer, negotiator, runner.
Design lives in the vault notes `03-Architecture/` at the repo root; the plan is `04-Roadmap/Roadmap.md`.
The next step (Phase 1, core engine) reshapes `engine/` into `core/`, `agents/`, `knowledge/`, `envs/`, `runtime/`.

## Setup
```bash
cd code/parley
/opt/homebrew/bin/python3.12 -m venv .venv
.venv/bin/pip install -e "../../resources/tacto-arena-kit/starter-kit[anthropic,sim,mcp]" -e . pytest ruff
.venv/bin/python -m pytest -q        # 54 tests
.venv/bin/ruff check engine tests
```

## Run against the local simulator
```bash
cd code/parley
.venv/bin/arena-sim serve --no-clock --data ../../resources/tacto-arena-kit/data --port 8765 &
ARENA_URL=http://127.0.0.1:8765 .venv/bin/arena register "Me" sim        # prints an api_key
ARENA_URL=http://127.0.0.1:8765 ARENA_API_KEY=<key> .venv/bin/python -m engine.runner play case:S01
.venv/bin/python -m engine.runner report
```
Environment names are in `.env.example`; real values never go in git.

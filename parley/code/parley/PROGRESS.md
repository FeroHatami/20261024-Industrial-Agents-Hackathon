> Project direction changed on 2026-10-24: see `04-Roadmap/Roadmap.md` and ADR-0001. This file records the engine's state as of the move.

# Progress

## Done
- Setup: Python 3.12 venv at `code/parley/.venv` (kit from `resources/tacto-arena-kit` installed editable). Kit tests: 34 pass.
- Engine (`engine/`): guard (final-mode forbidden paths raise before any HTTP call), events (JSONL + bus),
  claims (local check mirrors api.md "What counts"), pricing (C via arena_kit, linear solve for equal-value
  packages, concession path), dossier (situation tags, cost tiers: own plant / adjusted / fallback,
  index-justified change), writer (template e-mail, guard for unknown IDs, leaks, length), negotiator
  (kit `decide` interface), runner (play, practice, sandbox, final, report).
- Tests: 54 pass (`pytest`), `ruff check` clean.

## Bugs found and fixed along the way
- Cost fact of another supplier's plant was used for a CZ supplier. Now the cost fact is cited only when its
  figure equals the supplier's own should-cost row.
- First counter was value-neutral; the engine accepted the supplier's first `agreed`. Now the first move is
  half-way to the estimated floor and one more round is played after the first `agreed`.

## Scores on arena-sim (scripted supplier, not the arena's; indicative only)
| case | naive | engine |
|---|---|---|
| S01 | 0.52 | 0.87 |
| S02 | 0.51 | 0.86 |
| S03 | 0.68 | 0.53 |

## Not done
- Hosted practice and sandbox runs: no team key yet (`ARENA_API_KEY` is blank).
- LLM analyst and writer (the writer is deterministic for now).
- Sim supplier with personas; cockpit server (FastAPI) and web UI; Replay mode.
- Sunday data release merge; README for submission.

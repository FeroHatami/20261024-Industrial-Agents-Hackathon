# Run Parley

Parley is a procurement negotiation cockpit: you open a supplier situation, the agents build a dossier and negotiate by e-mail with code-priced term sheets and verified claims, and you watch (or approve) everything in a WhatsApp-style chat UI. Code fixes every price and term; the LLM never does (ADR-0002).

## Prerequisites
- macOS or Linux, **Python 3.12**, **Node 20+** with npm, GNU make.
- No API key is needed. The demo uses a deterministic fake LLM and simulated suppliers built from the arena world data (`resources/tacto-arena-kit`).

## Commands (from this folder)
| command | what it does |
|---|---|
| `make setup` | creates `code/parley/.venv`, installs the Python and web dependencies and Playwright's Chromium |
| `make seed` | **resets** the app DB and pre-runs three negotiations (P01 price increase, P05 RFQ with 3 bidders, P11 quality), leaves P02 waiting for your approval and 18 cases ready to start |
| `make demo` | seeds if the DB is empty, builds the web app if needed, serves UI + API on **http://localhost:8000** and opens it |
| `make dev` | hot reload: API on :8000, Vite on http://localhost:5173 |
| `make check` | pytest + ruff + web lint/vitest/build + Playwright smoke (writes `night/screens/*.png`) |
| `make smoke` | one small negotiation with the real LLM (needs a key, ≤ 10 calls) |
| `make bench` | negotiator vs. simulator on all 22 cases (`code/parley/var/bench/*.json`, shown at `/bench`) |

Runtime data (DB, `.eml` files, run logs) lives in `code/parley/var/` (git-ignored). Set `PARLEY_VAR=/some/dir` to use another folder.

## 3-minute demo
1. `make setup && make demo`. The left list shows four negotiations with status dots, saved € and unread counts.
2. Click **Gießerei Brandlhuber** (P01, price increase +9.5 %). Read the thread: their letter, our counter-offers with **term-sheet cards** (big *Total cost C*, expand *Cost breakdown*), **claim chips** under our e-mails (green = verified against the data, red would be contradicted) and grey **reasoning bubbles** ("Analyst: …", "Strategist: …").
3. Click a term-sheet card, then an attachment bubble to open the parsed view in the side sheet. Open **Details** (top right): savings card, cost-bar of the standing offer, **dossier tags** (hover for the evidence line and its ID, e.g. `ctr:4600070110#3.1`).
4. Open **Pump shaft (P05)**: three suppliers compete in parallel; the losers end greyed out.
5. Go to **Approvals** (sidebar). P02 is held because deal value needs approval (L2). Approve it: the case closes, the chat shows the order confirmation.
6. Click **+ New negotiation**, pick a ready case (e.g. P03) or **paste a supplier e-mail**, start it, and watch bubbles stream in live (≈1.5 s per supplier reply). At L2 an approval card appears inline; press *Approve*.
7. Click the **Buyer Copilot**, ask **"Why did you offer that?"**: the answer is read from the event log, with the numbers code chose. Also try "Show dossier" and "Start P04".
8. Switch the autonomy chip (top left, L0–L3): L0 only suggests, L1 asks before every send, L2 asks before accept/walk, L3 closes inside the envelope (above €250k / €1M a person always signs).

E-mails of the live runs are real RFC 5322 files: `ls code/parley/var/mail/outbox` (the simulated suppliers answer by `.eml` file too, so the whole demo runs through real e-mail objects).

## Real LLM (optional)
```
cp code/parley/.env.example code/parley/.env      # then edit
LLM_ENABLED=1
ANTHROPIC_API_KEY=sk-ant-...
LLM_MODEL=claude-haiku-5-5        # default; any Claude model id
LLM_BUDGET_USD=5                  # hard cap; the real provider switches off when reached
```
With the LLM on, the Analyst reads supplier e-mails and the Writer rewrites our e-mails. Every rewrite passes the guard (numbers, IDs, leaks); on any failure the deterministic template is sent. The Settings page shows usage. Check it with `code/parley/.venv/bin/python -m parley.cli smoke-llm` (≤ 10 calls).

## Troubleshooting
- **Blank page / 404 at /**: the web build is missing; run `cd code/web && npm run build` (or `make demo`, which does it).
- **Port in use**: `make demo PORT=8010`.
- **Empty list or odd state**: `make seed` resets the DB (this deletes your runs).
- **`make setup` fails on Playwright**: only the smoke test needs it; run `cd code/web && npx playwright install chromium` manually, or skip `make e2e`.
- **Python is not 3.12**: edit the interpreter path in the `setup` target of the `Makefile`.
- **UI says the API is down**: the server must run; in `make dev` check the :8000 terminal output.

## Where things are
`code/parley/parley/` engine, agents, runtime, API · `code/web/` cockpit · `Home.md` and `03-Architecture/` design · `night/` overnight build log, state and screenshots.

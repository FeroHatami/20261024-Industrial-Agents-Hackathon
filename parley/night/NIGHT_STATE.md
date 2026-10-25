STATUS: IN PROGRESS
# Night state — Parley MVP

## Next iteration starts here
- Iteration 1 (setup) is done. Start **M1, first unchecked task**.
- Branch: `night/mvp`. Repo root = folder with `Home.md`. Engine: `code/parley/` (package `engine/`, 54 tests).
- Commands: `cd code/parley && .venv/bin/python -m pytest -q` ; `.venv/bin/ruff check . && .venv/bin/ruff format --check .`
  (`ruff format --check` is not yet clean on old code: run `ruff format engine tests` once in M1 and commit.)
- `pyproject.toml` currently packages only `engine`; add `parley` to `[tool.hatch.build.targets.wheel] packages`,
  add deps (sqlalchemy, fastapi, uvicorn, sse-starlette optional, aiosmtpd, pydantic) and re-run `.venv/bin/pip install -e .`.
  Already in venv: anthropic 2.3.0, fastapi 0.162, uvicorn 0.54, pydantic 2.14, httpx 0.28, pytest, ruff. Missing: sqlalchemy, aiosmtpd.
- Arena kit is installed editable in the venv (`import arena_kit` works); `arena_kit.cost.total_cost` is the exact C.
- World data: `resources/tacto-arena-kit/data/world.sqlite` (read-only, open with `?mode=ro` URI), `facts.json`.
- **TIME IS TIGHT** (≈6 h for M1–M9). Priority rule: a thin, working end-to-end demo (cases → sim negotiation → DB → API → UI)
  beats depth. Keep M1 to ≈30 min (shims + domain + env protocol, no big rewrites). If a milestone overruns its target by
  > 20 min, cut its remaining depth items into "Known issues" and move on. Hard rule from the loop: < 75 min left → M9 only.

## Toolchain
- Python 3.12.13 (`/opt/homebrew/bin/python3.12`), venv `code/parley/.venv`
- node v26.7.0, npm 11.19.0, GNU Make 3.81 (make available → use a root `Makefile`)
- ruff 0.17.2, pytest 9.1.1

## Milestones

### M1 Core restructure — target 03:30
- [ ] Create `code/parley/parley/` with `core/ knowledge/ agents/ envs/ runtime/ api/` + `cli.py`; move engine code (claims, pricing, guard→core; dossier→knowledge; writer→agents; events→runtime; arena client/guarded client/runner arena bits→envs/arena.py). `engine/*.py` become re-export shims; 54 old tests green unchanged.
- [ ] `core/domain.py` (pydantic v2): Case (+`.to_kit()`/`from_kit()`, compatible with sim_cases schema), Party, Part, TermSheet, Message, Thread, Analysis, Move, Policy, Result.
- [ ] `envs/base.py` Environment protocol (open/send/attachment/close/threads); `core/strategy.py` StrategyConfig dataclass (anchor step, concessions 0.5→0.75→0.9→1.0, one-more-round, max rounds).
- [ ] Architecture tests: no `arena_kit.client`/`arena_kit.play` import outside `parley/envs/arena.py`; `parley/core` imports no I/O/LLM modules (no sqlite3, httpx, anthropic, requests, socket, smtplib).
- [ ] `ruff format` + pyproject update (package `parley`, deps), root `Makefile` skeleton (setup, test, lint, check).
(Done when: old+new tests green, ruff clean, `python -m parley.cli --help` works.)

### M2 Knowledge — target 04:15
- [ ] `knowledge/world.py` read-only world.sqlite + facts (price_unit, sup:71999≡sup:70210, latest index value, both OTD figures).
- [ ] `knowledge/cases.py` case builder from the 19 `-P01..-P19` trigger documents (+ S01–S03 from kit) → `var/cases/*.json`; tests for P01, P02, P05 (RFQ), P11 (quality).
- [ ] `knowledge/dossier.py` v2 typed Dossier (profile, contract+notice check, scorecard, quality, our late payments, asked-vs-settled, quotes incl. rfq_id NULL + remarks, should-cost, index-justified change, alternatives, news w/o noise, M-notes) + evidence lines with IDs.
- [ ] `knowledge/tags.py` phrase-rule classifier, labelled practice set ≥ 90 % agreement test.
- [ ] CLI: `parley cases list`, `parley dossier case:P01`.
(Done when: `parley cases list` ≥ 22 cases; `parley dossier case:P01` shows naive_costing, below_cost_already, ctr:4600070110#3.1 notice argument, justified index ≈ +2 % vs asked +9.5 %; tests green.)

### M3 SimEnv — target 05:00
- [ ] `envs/sim.py` persona supplier (hidden floor = should-cost × seeded ±4 % noise + persona margin; cost of money 8 % / 15–20 % if cash_squeeze); 7 personas from tags; claim checks; final_offer ≥ round 5, walked_away beyond; seeded.
- [ ] Template supplier e-mails (German-flavoured English, signature) + quote attachment (markdown); optional LLM voice flag `SIM_LLM_VOICE=0`.
- [ ] Negotiator plays every built case vs SimEnv; naive baseline.
- [ ] `parley bench --env sim` table + `var/bench/<stamp>.json`.
(Done when: all cases play to end; 0 guard violations, 0 contradicted; engine beats naive on average.)

### M4 App DB + runtime — target 05:30
- [ ] `runtime/store.py` SQLAlchemy 2.0 SQLite `var/parley.db`: cases, parties, threads, messages, attachments, events, approvals, policies, supplier_memory, llm_usage; `parley db reset|seed`.
- [ ] `runtime/runner.py` asyncio case runner over an Environment; persists to DB + JSONL; bus publish; resume; kill switch.
- [ ] `core/policy.py` + `runtime/approvals.py`: L0–L3 envelope enforced before env calls; €250k/€1M thresholds; demo default L2.
(Done when: pytest drives a full case via runner+SimEnv+DB at L2 (auto-approve) and L3; DB holds all messages/events; restart resumes.)

### M5 E-mail layer — target 06:00
- [ ] `envs/mail.py` MailEnv: RFC 5322 EmailMessage, Message-ID/In-Reply-To/References, Re: chain, term sheet table + JSON attachment.
- [ ] LocalMailbox transport (default, `var/mail/outbox|inbox` .eml; SimEnv replies delivered as .eml).
- [ ] SmtpImapTransport (only `MAIL_TRANSPORT=smtp`, localhost only unless `MAIL_ALLOW_EXTERNAL=1`), tested vs aiosmtpd.
- [ ] Inbound parsing (JSON attachment → else table); untrusted text; "paste an e-mail" intake → case builder.
(Done when: e2e test via MailEnv+LocalMailbox with SimEnv .eml replies; threading headers correct; SMTP test passes.)

### M6 LLM agents — target 06:30
- [ ] `agents/llm.py` provider iface; AnthropicProvider (LLM_MODEL default Haiku-class, 30 s timeout, 1 retry, schema-validated, fallback); FakeProvider; LLM_ENABLED=0 default; llm_usage logging; LLM_BUDGET_USD cap (5).
- [ ] `analyst.py` (Analysis JSON, lever enum, injection flags), `writer.py` (≤150 words, guard: IDs, numbers ⊆ code set, leaks, threats, length; fallback template).
- [ ] `copilot.py` read-only tools + commands via API permission path; fake intent rules offline. Prompts in `agents/prompts/*.md`, `<untrusted_supplier_email>` wrapping.
- [ ] Red-team tests (injection, leak bait, contradictory attachments).
- [ ] `parley smoke-llm` (≤ 10 real calls), record cost below.
(Done when: all tests pass with FakeProvider, no key; one real smoke run OK.)

### M7 API — target 07:00
- [ ] FastAPI `api/app.py` + routes: health, cases (list/create/get/start/pause/resume/kill), chats, chat messages timeline, instruction, stream (SSE + heartbeat), copilot, approvals, runs, bench/latest, settings, attachments.
- [ ] Server owns runner; server-side policy enforcement; serves `code/web/dist` at `/`.
(Done when: TestClient covers every route; SSE test receives events during a sim case; `make demo` serves UI+API on :8000.)

### M8 Cockpit web UI — target 08:15
- [ ] Scaffold `code/web` (Vite+React+TS+Tailwind, TanStack Query, lucide-react), proxy /api → :8000.
- [ ] Left sidebar (header + autonomy chip, search, pinned Copilot, negotiations grouped by case w/ avatar/badge/preview/status dot/unread/€ saved, Agents, Approvals badge, + New negotiation modal).
- [ ] Chat pane (header + controls, bubbles, term-sheet cards with C total + breakdown, claim chips, attachments side sheet, reasoning bubbles, approval cards, composer modes, SSE live + typing indicator).
- [ ] Details pane (case file, dossier tags w/ tooltips, savings card, cost bar, supplier memory, replay link); views /approvals, /replay/:runId, /bench, /settings.
- [ ] Polish (empty states, skeletons, error toast, ↑/↓ nav, 1280–1440 px, € formatting, no console errors); vitest (TermSheetCard, ClaimChips, ChatList); Playwright smoke → `night/screens/*.png`; look at screenshots and fix.
(Done when: npm build + lint + vitest pass; Playwright smoke passes; screenshots reviewed.)

### M9 Seed, demo, docs — target 08:45
- [ ] `make seed`: reset DB, pre-run P01, P05 (RFQ, 3 bidders), P11; 1 case waiting for approval; 1 ready to start.
- [ ] `RUN_ME.md` (prereqs, make setup/demo/dev, real LLM enablement, 3-min demo script, troubleshooting).
- [ ] Vault updates: Roadmap + phase notes, `code/parley/PROGRESS.md`, Home.md status line, ADR-0005 (SQLite store), ADR-0006 (LocalMailbox first) via `_templates/ADR.md`.
- [ ] §7 final acceptance; `night/MORNING_REPORT.md`; `STATUS: DONE`.
(Done when: fresh shell `make setup && make seed && make demo` works; Playwright smoke passes.)

## Decisions
- 02:50 Added `code/parley/var/`, `node_modules/`, `code/web/dist/`, `night/STOP` to root `.gitignore` — runtime data and build output stay out of git (night/logs already ignored via night/.gitignore).
- 02:50 Use the root `Makefile` (GNU make 3.81 present) — no scripts/*.sh fallback needed.

## Known issues
- S03 arena-sim score 0.53 (floor estimate too high) — stretch item.

## Real LLM calls made by the app
0 calls / $0.00

## Log
- 02:50 Iteration 1: toolchain checked, baseline 54 passed, ruff ok; state file + plan written.

STATUS: IN PROGRESS
# Night state — Parley MVP

## Next iteration starts here
- M1 and M2 are DONE. Start **M3 (SimEnv persona supplier)**, first task: `code/parley/parley/envs/sim.py`.
- Branch `night/mvp`. From repo root: `make check` (pytest + ruff + web build when code/web exists); `make format` fixes ruff. Python: `code/parley/.venv/bin/python`.
- Layout: `code/parley/parley/{core,knowledge,agents,envs,runtime,api}` + `cli.py` + `config.py` (paths: VAR, CASES_DIR, DB_PATH, MAIL_DIR, load_env, env_flag). `engine/*.py` = `sys.modules` alias shims (old tests).
- Knowledge API (M2): `knowledge.world.World()` (ro sqlite, `.facts`, supplier/part/quotes/contract/scorecards/news/notes...),
  `knowledge.cases` (`all_cases(world)`, `build_case(world,'P01')`, `get_case('P01', world, cases_dir)`, `write_cases`), `knowledge.tags` (`classify_text`, `numeric_tags`),
  `knowledge.dossier.build_world_dossier(world, case, sid, offer_price, facts)` → `Dossier` (tags, tag_evidence, full_cost, cost_source, interest_rate,
  contract/notice check, scorecard, late_payments, quotes, index, alternatives, news, notes, evidence lines; `.to_dict()`); old `build_dossier(case,sid,price,facts,db_path)` still works (the Negotiator uses it).
- CLI works: `python -m parley.cli cases list|build|show P01`, `dossier case:P01 [--json]`. `cases build` writes `var/cases/*.json` (var/ is gitignored).
- `agents/negotiator.py` Negotiator.decide(case, threads) is the strategist (code-priced packages via core/pricing.py first_packages; claims from core/claims.py). It works on arena-shaped threads: `{sid: [msg,...]}`, msg dict keys from, subject, body, term_sheets [{term_sheet_id, terms}], status, claim_results, attachments, message_id.
  Standing sheet = `core.threads.standing(events)`. Supplier statuses: open, final_offer, agreed, walked_away, no_bid.
- For M3 the sim supplier must speak the arena message shape + use kit rules: claim check (verified/contradicted/irrelevant/duplicate per brief/api.md "What counts"; `core/claims.py` already mirrors the checks, reuse it), `arena_kit.cost.supplier_value` for its value of a sheet,
  hidden floor = `dossier.full_cost` × seeded ±4 % × (1+persona margin). Case term fields: see built cases in var/cases (e.g. P01 negotiable unit_price/payment_days/effective_date).
  Existing scripted sim for reference: `resources/tacto-arena-kit/starter-kit/arena_kit/sim.py` (read-only).
- Key numbers from M2: P01 index-justified +2.3 % vs asked +9.5 %, short notice 51 vs 90 days (ctr:4600070110#3.1), we pay late 122/145 invoices, below_cost_already.
- **TIME**: thin end-to-end demo beats depth. If a milestone overruns by >20 min, cut depth into Known issues. < 75 min left → M9 only. Tests in `code/parley/tests/` (conftest: `make_case`, `KIT`, `facts` fixture).

## Toolchain
- Python 3.12.13 (`/opt/homebrew/bin/python3.12`), venv `code/parley/.venv`
- node v26.7.0, npm 11.19.0, GNU Make 3.81 (make available → use a root `Makefile`)
- ruff 0.17.2, pytest 9.1.1

## Milestones

### M1 Core restructure — target 03:30
- [x] Create `code/parley/parley/` with `core/ knowledge/ agents/ envs/ runtime/ api/` + `cli.py`; move engine code (claims, pricing, guard→core; dossier→knowledge; writer→agents; events→runtime; arena client/guarded client/runner arena bits→envs/arena.py). `engine/*.py` become re-export shims; 54 old tests green unchanged.
- [x] `core/domain.py` (pydantic v2): Case (+`.to_kit()`/`from_kit()`, compatible with sim_cases schema), Party, Part, TermSheet, Message, Thread, Analysis, Move, Policy, Result.
- [x] `envs/base.py` Environment protocol (open/send/attachment/close/threads); `core/strategy.py` StrategyConfig dataclass (anchor step, concessions 0.5→0.75→0.9→1.0, one-more-round, max rounds).
- [x] Architecture tests: no `arena_kit.client`/`arena_kit.play` import outside `parley/envs/arena.py`; `parley/core` imports no I/O/LLM modules (no sqlite3, httpx, anthropic, requests, socket, smtplib).
- [x] `ruff format` + pyproject update (package `parley`, deps), root `Makefile` skeleton (setup, test, lint, check).
(Done when: old+new tests green, ruff clean, `python -m parley.cli --help` works.)

### M2 Knowledge — target 04:15
- [x] `knowledge/world.py` read-only world.sqlite + facts (price_unit, sup:71999≡sup:70210, latest index value, both OTD figures).
- [x] `knowledge/cases.py` case builder from the 19 `-P01..-P19` trigger documents (+ S01–S03 from kit) → `var/cases/*.json`; tests for P01, P02, P05 (RFQ), P11 (quality).
- [x] `knowledge/dossier.py` v2 typed Dossier (profile, contract+notice check, scorecard, quality, our late payments, asked-vs-settled, quotes incl. rfq_id NULL + remarks, should-cost, index-justified change, alternatives, news w/o noise, M-notes) + evidence lines with IDs.
- [x] `knowledge/tags.py` phrase-rule classifier, labelled practice set ≥ 90 % agreement test.
- [x] CLI: `parley cases list`, `parley dossier case:P01`.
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

- 03:05 negotiator lives in `parley/agents/negotiator.py` (not core): it needs dossier (sqlite) and events. engine.guard shim → envs.arena (it holds GuardedClient); engine.writer shim → agents.writer which re-exports guard from core.guard.
- 03:05 pyproject package renamed `parley` (script `parley = parley.cli:main`, kept `cockpit-engine`); deps added: pydantic, sqlalchemy, fastapi, uvicorn, anthropic, httpx; dev: aiosmtpd, pytest-asyncio.

- 03:00 New case builder assumptions (documented in knowledge/cases.py): fallback = current×1.15 (kit sim pattern; the prompt's 1.12 only for... not used), freight EXW 3 %/FCA 2 %, rates by goal (leverage 3/1, routine 5/2, quality_first 4/1, secure_supply 8/2, stabilise 6/2), relationship charge 0.4 % of yearly spend per margin point, sustainable margin 8 %; RFQ reference price = standard_price → mean quote → should-cost×1.12; bundles priced as one kit (sum of parts, median need).
- 03:00 index-justified change = Σ weight × 12-month change (weights are shares of price, not normalised) → P01 +2.3 %. Old `justified_index_change` changed accordingly.
- 03:00 Tags: strong phrase / news topic = tag; two weak signals = tag ("pay our invoices within 10 days" alone is weak: 17 suppliers say it). we_pay_late if ≥30 % of invoices late; below_cost_already if current price < full cost.

## Known issues
- S03 arena-sim score 0.53 (floor estimate too high) — stretch item.

## Real LLM calls made by the app
0 calls / $0.00

## Log
- 02:50 Iteration 1: toolchain checked, baseline 54 passed, ruff ok; state file + plan written.
- 03:05 M1 done: parley/ package + shims, domain, Environment protocol, StrategyConfig, architecture tests, Makefile — tests: 62 passed, ruff ok, web build: n/a
- 03:00 M2 done: World, case builder (22 cases), tags, Dossier v2, CLI cases/dossier — tests: 78 passed, ruff ok, web build: n/a

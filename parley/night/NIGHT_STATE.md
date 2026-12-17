STATUS: DONE
# Night state — Parley MVP

## Next iteration starts here
- **STATUS: DONE (iteration 8, make check green: 141 py tests, e2e 2 passed).** Only optional stretch remains (Copilot streaming, dark mode, PDF quote, ArenaEnv bench); nothing required is open. Reply `ALL DONE` if re-invoked.
- **M1–M9 are DONE and §7 acceptance passed at 03:50** (make check green: 140 py tests, ruff, web lint/vitest/build, Playwright 2 tests; `make seed`/`make demo` verified; RUN_ME.md, vault statuses, ADR-0005/0006, `night/MORNING_REPORT.md` written). STATUS is kept IN PROGRESS only so the loop continues with the **Stretch list**; when stretch is done (or <75 min remain, or two stretch items fail) set `STATUS: DONE` on line 1, refresh `night/MORNING_REPORT.md` (bench table, new items, test counts) and commit.
- Stretch DONE: (1) supplier memory → dossier evidence + `memory` field (`AppService.dossier`), (2) S03 = won't fix (see Decisions), (3) `/bench` chart (`components/ScoreChart.tsx`), (4) seeded finished chats marked read. Remaining optional (one commit each, `make check` first): Copilot token streaming, dark mode, PDF quote (fpdf2), ArenaEnv regression bench (`parley.envs.arena` + `arena-sim`, see README), look at fresh screenshots in `night/screens/` for polish, refresh `night/MORNING_REPORT.md` (mention memory, bench chart, 141 tests). When done or <75 min left: set `STATUS: DONE` on line 1, refresh the report, commit.
- Seed facts: `parley seed [--if-empty] [--no-bench]` (`runtime/seed.py`; P01/P05/P11 at L3 auto-approved, P02 at L2 held, env_kind=mail, wipes `var/mail`); `make demo` runs `seed --if-empty`. UI/API default env_kind is now `mail` (LocalMailbox + SimBridge).
- Web: `code/web` (Vite 8 + React 19 + TS strict + Tailwind 4 + TanStack Query + react-router + lucide). `npm run build|lint|test`; `make e2e` = build + `npx playwright test` (starts its own server on :8011 with PARLEY_VAR=/tmp/parley-e2e, writes `night/screens/*.png`). `make check` = pytest + ruff + web lint/vitest/build + e2e. Files: `src/App.tsx` (routes /, /chat/:id, /approvals, /bench, /settings, /replay/:runId), `components/{Sidebar,ChatList,ChatPane,AgentPane,CopilotPane,DetailsPane,NewNegotiation,Bubbles,TermSheetCard,ClaimChips,SideSheet,Toast,ErrorBoundary,ui}.tsx`, `hooks/useStream.ts` (single SSE → invalidates queries), `api.ts`, `types.ts`, `lib/format.ts`.
- **API contract for the UI** (all under /api; implemented in `parley/api/app.py`, tested in `tests/test_api.py`):
  - `GET /health`; `GET /cases` (rows: case_id,title,type,status(ready|running|waiting_approval|paused|suggest_only|done|killed|error),result,policy,pending_approvals…); `POST /cases` {case_ref|email, level?, env_kind='sim'|'mail', seed?} → {case_id} (starts it; 422 for unmatched pasted e-mail); `GET /cases/{id}` (id may be `P01` or `case:P01`: row + case_file + threads + approvals + `figures` {c_open,c_now,c_alt,c_best,saved_eur,saved_pct,score,deal,breakdown} + `dossier` {tags,evidence,profile,contract,scorecard,quality,late_payments,history,…}); `GET /cases/{id}/dossier?supplier=`; `GET /cases/{id}/events`; `POST /cases/{id}/start|pause|resume|kill`; `GET /suppliers/{id}/memory`.
  - `GET /chats` → {copilot:{chat_id:'copilot'}, threads:[{chat_id:'thread--P01--70110', case_id, case_title, case_type, type_label, case_status, supplier_id, supplier_name, category, status(open|final_offer|agreed|walked_away|no_bid|waiting_approval|lost|paused|killed…), preview, last_ts, unread, saved_eur, category_goal}], agents:[{chat_id:'agent--researcher'|'agent--analyst'|'agent--writer',name,blurb}], approvals:int}. Only started cases appear; not-started cases come from `GET /cases` (status ready).
  - `GET /chats/{chat_id}/messages?case_id=&mark_read=true` → ordered timeline items by `type`: `email` {direction in|out, from, subject, body, ts, status, term_sheets:[{term_sheet_id,terms,c,breakdown,standing?}], claims:[{sentence,refs,result verified|contradicted|irrelevant|duplicate|null}], attachments:[{id,name,type}], unread}, `reasoning` {agent Researcher|Analyst|Strategist, kind, text, data}, `approval` {approval_id, kind send|accept|walk, status, reason, approver, summary:{terms,subject,body}}, `system` {text,kind}, `note` {text}. Copilot chat (`chat_id=copilot`) returns [{type:'user'|'assistant', text, intent, actions, ts}]. Agent chats need `?case_id=`.
  - `POST /chats/{id}/read`; `POST /chats/{id}/instruction` {text}; `POST /copilot` {text, case_id?, thread_id?} → {reply,intent,actions,data,suggestions}; `GET /stream` SSE (event name = kind, data = {kind,case_id,thread_id,why,data,t}; heartbeat comments); `GET /approvals?status=pending|all`; `POST /approvals/{id}` {decision:'approve'|'reject', note}; `GET /runs`, `GET /runs/{run_id}` ({case: [events]}); `GET /bench/latest`; `POST /bench/run`; `GET/PUT /settings` ({autonomy, llm:{enabled,model,budget_usd,used_usd,calls}, mail:{transport,…}, read_only, demo_delay_s}); `GET /attachments/{id}[?raw=true]`.
  - Errors: 403 read-only/policy, 404 unknown, 409 invalid state (e.g. already decided), 422 bad input.
- M7 summary: `runtime/service.py` AppService (chats(), chat_messages(), figures(), mark_read, run_bench…), `runtime/timeline.py` (thread/agent timelines), `api/sse.py` Broadcaster, `api/app.py` `create_app(store, runner, world, read_only, serve_web, seed_cases)`; `parley serve [--port --reload]`; store table `reads` (unread). Runner-touching routes are `async def` (asyncio objects are loop-bound).
- M6 summary: `agents/llm.py` (FakeProvider(script), AnthropicProvider(store, budget, 1 retry, usage logged), get_provider, llm_status), `agents/analyst.py` (`analyze(provider, msg)`: code-owned offered/flags; injection regex + contradictory-price check), `agents/writer.py` `llm_rewrite` (guard + invented_numbers + price/ID survival, falls back to template), Negotiator(provider=) emits `writer` source in email_sent events; runner runs the Analyst on every new supplier e-mail (event kind `analysis`, data.analysis) and ESCALATES the next move to approval when flagged (even at L3); `core/guard.py` `numbers_in/invented_numbers`; tests `test_agents.py`, `test_redteam.py`; `parley smoke-llm`. `runtime/service.py` is the shared permission path (read_only → ReadOnlyError) used by API + Copilot.
- M5 summary: `envs/mailcodec.py` (build_email/build_reply_email/parse_email/parse_table; deterministic Message-IDs; untrusted inbound text cleaned), `envs/mail.py` (`LocalMailbox`, `SmtpImapTransport` (localhost-only guard `check_host`, MAIL_ALLOW_EXTERNAL), `SimBridge` (SimEnv answering by .eml), `MailEnv(case_loader, transport, bridge)`, `transport_from_env()`, `transport_status()`); runner `env_kind="mail"` in `runtime/factory.py` (mail files under `MAIL_DIR/outbox|inbox`, names prefixed `P01.`); `knowledge/intake.py` `case_from_email(raw, world)` (paste-an-email → case; known trigger letters map to their case; raises `IntakeError`). aiosmtpd hangs on this Python (readiness probe), so the SMTP test uses a tiny in-process socketserver SMTP server.
- Branch `night/mvp`. From repo root: `make check` (pytest + ruff + web build when code/web exists); `make format` fixes ruff. Python: `code/parley/.venv/bin/python`.
- Layout: `code/parley/parley/{core,knowledge,agents,envs,runtime,api}` + `cli.py` + `config.py`. `engine/*.py` = alias shims (old tests).
- Environment protocol (`envs/base.py`): `open(case_ref)->(case, threads)`, `send(sid, msg)->reply`, `close(sid, action)->result`, `attachment(id)->bytes`, `threads()`; thread id == supplier id; messages are arena-shaped dicts (from, subject, body, term_sheets [{term_sheet_id, terms}], status, claim_results, attachments [{attachment_id,name,type,text}], message_id, in_reply_to, thread_id).
- **SimEnv** `envs/sim.py`: `SimEnv(world, facts=None, seed=0, personas={sid: name}, voice=None)`; deterministic (resume = replay our sent messages into a fresh env). `.result` kit-shaped (`deal` bool, `supplier_id`, c_open, c_deal, c_alt, c_best, score...).
- **M4 (done)**: `runtime/store.py` `Store(path|':memory:')` (cases, parties, threads, messages(raw), attachments, events, approvals(pending/approved/rejected/suggested), policies('*' default = L2), supplier_memory, llm_usage; helper methods e.g. `add_message/messages/add_event/events/add_approval/approvals/decide_approval/get_policy/set_policy/memory/add_usage/usage_total`). `core/policy.py` `check(policy, kind counter|accept|walk_away, case, terms, rounds)->Verdict(mode auto|approve|suggest, reason, approver)`; L0 suggest, L1 approve every send+accept/walk, L2 accept/walk approve, L3 auto except deal value >€250k (head of purchasing) / >€1M (MD) always approve. `runtime/runner.py` `CaseRunner(store, env_factory, facts, bus=, run_root=, step_delay=, world=)`: `create(case, level=, env_kind=, env_config=)`, `start/pause/resume/kill(case_id)`, `decide(approval_id, approve, note, by)`, `add_note`, `resume_open()`, `await wait(case_id)`. Case statuses: ready, running, waiting_approval, paused, suggest_only, done, killed, error. All events persist to DB (bus subscriber) + JSONL `run_root/<run_id>/<case>.jsonl` (run_id on case row). New event kinds: status, approval_requested, approval_decided (data key `action` = send|accept|walk). `runtime/factory.py` `make_runner(store, world, bus)`, `register_cases(runner)`; CLI `parley db reset|seed|info`.
- Note: most real cases are >€250k so even L3 needs approval on accept (policy by design); P19/P04/S01 are small. Demo seed must auto-approve via `runner.decide`.
- `runtime/bench.py` + `parley bench --env sim`: 22 cases, avg 0.92 vs naive 0.00, 0 violations/contradicted.
- Knowledge API: `knowledge.world.World()`, `knowledge.cases` (`all_cases`, `get_case`), `knowledge.dossier.build_world_dossier(world, case, sid, price, facts)`.
- **TIME**: thin end-to-end demo beats depth. If a milestone overruns by >20 min, cut depth into Known issues. < 75 min left → M9 only. Tests in `code/parley/tests/`.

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
- [x] `envs/sim.py` persona supplier (hidden floor = should-cost × seeded ±4 % noise + persona margin; cost of money 8 % / 15–20 % if cash_squeeze); 7 personas from tags; claim checks; final_offer ≥ round 5, walked_away beyond; seeded.
- [x] Template supplier e-mails (LLM voice = hook only, M6; PDF quote = stretch) (German-flavoured English, signature) + quote attachment (markdown); optional LLM voice flag `SIM_LLM_VOICE=0`.
- [x] Negotiator plays every built case vs SimEnv; naive baseline.
- [x] `parley bench --env sim` table + `var/bench/<stamp>.json`.
(Done when: all cases play to end; 0 guard violations, 0 contradicted; engine beats naive on average.)

### M4 App DB + runtime — target 05:30
- [x] `runtime/store.py` SQLAlchemy 2.0 SQLite `var/parley.db`: cases, parties, threads, messages, attachments, events, approvals, policies, supplier_memory, llm_usage; `parley db reset|seed`.
- [x] `runtime/runner.py` asyncio case runner over an Environment; persists to DB + JSONL; bus publish; resume; kill switch.
- [x] `core/policy.py` (approvals live in runner/store; no separate approvals.py): L0–L3 envelope enforced before env calls; €250k/€1M thresholds; demo default L2.
(Done when: pytest drives a full case via runner+SimEnv+DB at L2 (auto-approve) and L3; DB holds all messages/events; restart resumes.)

### M5 E-mail layer — target 06:00
- [x] `envs/mail.py` MailEnv: RFC 5322 EmailMessage, Message-ID/In-Reply-To/References, Re: chain, term sheet table + JSON attachment.
- [x] LocalMailbox transport (default, `var/mail/outbox|inbox` .eml; SimEnv replies delivered as .eml).
- [x] SmtpImapTransport (only `MAIL_TRANSPORT=smtp`, localhost only unless `MAIL_ALLOW_EXTERNAL=1`), tested vs aiosmtpd.
- [x] Inbound parsing (JSON attachment → else table); untrusted text; "paste an e-mail" intake → case builder.
(Done when: e2e test via MailEnv+LocalMailbox with SimEnv .eml replies; threading headers correct; SMTP test passes.)

### M6 LLM agents — target 06:30
- [x] `agents/llm.py` provider iface; AnthropicProvider (LLM_MODEL default Haiku-class, 30 s timeout, 1 retry, schema-validated, fallback); FakeProvider; LLM_ENABLED=0 default; llm_usage logging; LLM_BUDGET_USD cap (5).
- [x] `analyst.py` (Analysis JSON, lever enum, injection flags), `writer.py` (≤150 words, guard: IDs, numbers ⊆ code set, leaks, threats, length; fallback template).
- [x] `copilot.py` read-only tools + commands via API permission path; fake intent rules offline. Prompts in `agents/prompts/*.md`, `<untrusted_supplier_email>` wrapping.
- [x] Red-team tests (injection, leak bait, contradictory attachments).
- [x] `parley smoke-llm` (≤ 10 real calls), record cost below.
(Done when: all tests pass with FakeProvider, no key; one real smoke run OK.)

### M7 API — target 07:00
- [x] FastAPI `api/app.py` + routes: health, cases (list/create/get/start/pause/resume/kill), chats, chat messages timeline, instruction, stream (SSE + heartbeat), copilot, approvals, runs, bench/latest, settings, attachments.
- [x] Server owns runner; server-side policy enforcement; serves `code/web/dist` at `/`.
(Done when: TestClient covers every route; SSE test receives events during a sim case; `make demo` serves UI+API on :8000.)

### M8 Cockpit web UI — target 08:15 (DONE)
- [x] Scaffold `code/web` (Vite+React+TS+Tailwind, TanStack Query, lucide-react), proxy /api → :8000.
- [x] Left sidebar (header + autonomy chip, search, pinned Copilot, negotiations grouped by case w/ avatar/badge/preview/status dot/unread/€ saved, Agents, Approvals badge, + New negotiation modal).
- [x] Chat pane (header + controls, bubbles, term-sheet cards with C total + breakdown, claim chips, attachments side sheet, reasoning bubbles, approval cards, composer modes, SSE live + typing indicator).
- [x] Details pane (case file, dossier tags w/ tooltips, savings card, cost bar, supplier memory, replay link); views /approvals, /replay/:runId, /bench, /settings.
- [x] Polish (empty states, skeletons, error toast, ↑/↓ nav, 1280–1440 px, € formatting, no console errors); vitest (TermSheetCard, ClaimChips, ChatList); Playwright smoke → `night/screens/*.png`; look at screenshots and fix.
(Done when: npm build + lint + vitest pass; Playwright smoke passes; screenshots reviewed.)

### M9 Seed, demo, docs — target 08:45
- [ ] `make seed`: reset DB, pre-run P01, P05 (RFQ, 3 bidders), P11; 1 case waiting for approval; 1 ready to start.
- [ ] `RUN_ME.md` (prereqs, make setup/demo/dev, real LLM enablement, 3-min demo script, troubleshooting).
- [ ] Vault updates: Roadmap + phase notes, `code/parley/PROGRESS.md`, Home.md status line, ADR-0005 (SQLite store), ADR-0006 (LocalMailbox first) via `_templates/ADR.md`.
- [ ] §7 final acceptance; `night/MORNING_REPORT.md`; `STATUS: DONE`.
(Done when: fresh shell `make setup && make seed && make demo` works; Playwright smoke passes.)

## Decisions
- 03:40 UI: ready-but-not-started cases live in a collapsed "Ready to start (N)" sidebar group + the New-negotiation modal; thread chats exist only once a case started. Details pane starts closed below 1400 px width. Copilot context case = last opened thread's case. Tailwind 4 via `@tailwindcss/vite`; no storage APIs.
- 03:40 Backend fixes found by the UI: naive-datetime timeline ordering (UTC), `GET /runs/{id}` JSON-safe (inf→null via `AppService.dump`), chat preview skips greetings/signatures, `figures.breakdown` falls back to the standing offer's breakdown.
- 03:50 Default env for UI/API/seed is `mail` (so `var/mail/outbox` holds threaded .eml for demo runs, acceptance §7.5). `make demo` seeds only when no case has been started (never silently wipes a used DB); `make seed` resets.
- 02:50 Added `code/parley/var/`, `node_modules/`, `code/web/dist/`, `night/STOP` to root `.gitignore` — runtime data and build output stay out of git (night/logs already ignored via night/.gitignore).
- 02:50 Use the root `Makefile` (GNU make 3.81 present) — no scripts/*.sh fallback needed.

- 03:05 negotiator lives in `parley/agents/negotiator.py` (not core): it needs dossier (sqlite) and events. engine.guard shim → envs.arena (it holds GuardedClient); engine.writer shim → agents.writer which re-exports guard from core.guard.
- 03:05 pyproject package renamed `parley` (script `parley = parley.cli:main`, kept `cockpit-engine`); deps added: pydantic, sqlalchemy, fastapi, uvicorn, anthropic, httpx; dev: aiosmtpd, pytest-asyncio.

- 03:00 New case builder assumptions (documented in knowledge/cases.py): fallback = current×1.15 (kit sim pattern; the prompt's 1.12 only for... not used), freight EXW 3 %/FCA 2 %, rates by goal (leverage 3/1, routine 5/2, quality_first 4/1, secure_supply 8/2, stabilise 6/2), relationship charge 0.4 % of yearly spend per margin point, sustainable margin 8 %; RFQ reference price = standard_price → mean quote → should-cost×1.12; bundles priced as one kit (sum of parts, median need).
- 03:00 index-justified change = Σ weight × 12-month change (weights are shares of price, not normalised) → P01 +2.3 %. Old `justified_index_change` changed accordingly.
- 03:00 Tags: strong phrase / news topic = tag; two weak signals = tag ("pay our invoices within 10 days" alone is weak: 17 suppliers say it). we_pay_late if ≥30 % of invoices late; below_cost_already if current price < full cost.

- 03:25 Sim design: floor = dossier full cost × seeded ±4 % × (1+persona margin); standard terms from supplier master data (payment, Incoterm, lead time); it agrees when our sheet value ≥ floor + hold×room (hold fades to 0 by round 5); final_offer from our 5th message, walks away if pushed after; concession = persona.rate×room×(0.4+0.6×offer quality) + verified-claim bonuses; hedged persona ignores index claims. c_best = best C over all option combos × 25 prices from the floor up (relationship term uses the true supplier).
- 03:25 core/pricing: packages now also ask for the tightest ppm, a chargeback ≥ cost_per_defect and the shortest lead time, and try every Incoterm option (fixes quality cases P11/P12 walking away).
- 03:25 Case builder fixes: bundle alternative = sum of per-part quotes (or none); case refs use real `sc:70110@2026Q3` ids.

- 04:00 S03 won't fix: arena-sim's script floors at 90 % of its opening price, unrelated to real cost; our engine accepts after two `agreed` replies (one-more-round rule) because probing further risks losing the standing offer (a new counter replaces it). Tuning to the toy script would overfit; Parley's own SimEnv is the benchmark.

## Known issues
- Real-LLM smoke run not done: no ANTHROPIC_API_KEY available in the sandbox shell (`parley smoke-llm` implemented, exits with hint). With a key: `LLM_ENABLED=1 ANTHROPIC_API_KEY=... python -m parley.cli smoke-llm`.
- MailEnv without a SimBridge (real mail) cannot resume after a restart and `send` returns None until the reply is polled (no waiting loop in the runner yet).
- aiosmtpd 1.4 hangs on Python 3.12.13 here; SMTP tested against an in-process socketserver SMTP server instead.
- S03 arena-sim score 0.12–0.53 (toy script floor, won't fix; see Decisions).

## Real LLM calls made by the app
0 calls / $0.00

## Log
- 02:50 Iteration 1: toolchain checked, baseline 54 passed, ruff ok; state file + plan written.
- 03:05 M1 done: parley/ package + shims, domain, Environment protocol, StrategyConfig, architecture tests, Makefile — tests: 62 passed, ruff ok, web build: n/a
- 03:00 M2 done: World, case builder (22 cases), tags, Dossier v2, CLI cases/dossier — tests: 78 passed, ruff ok, web build: n/a
- 03:30 M3 done: SimEnv (7 personas), runtime/play.py, runtime/bench.py, `parley bench`; case-builder fixes — tests: 92 passed, ruff ok, web build: n/a; bench: 22/22 deals, avg 0.92 vs naive 0.00, 0 violations, 0 contradicted
- 03:35 M4 done: store, policy, async runner (L0–L3, approvals, pause/kill, resume by replay), factory, `parley db` — tests: 103 passed, ruff ok, web build: n/a
- 03:12 M5 done: mailcodec, MailEnv/LocalMailbox/SmtpImapTransport/SimBridge, mail env in runner, paste-email intake — tests: 111 passed, ruff ok, web build: n/a
- 03:16 M6 done: llm providers, analyst, LLM writer w/ guard+fallback, copilot, AppService, red-team tests, smoke-llm cmd — tests: 132 passed, ruff ok, web build: n/a
- 03:25 M7 done: AppService, timeline, SSE, FastAPI routes (all covered), `parley serve`, Makefile demo/dev — tests: 136 passed, ruff ok, web build: n/a (M8 next); live smoke on :8765 OK
- 03:41 M8 done: web cockpit (sidebar, chat, bubbles, term-sheet cards, claim chips, approvals, details, copilot, bench, settings, replay) + vitest 8 + Playwright 2 tests, screenshots in night/screens/ — tests: 139 py passed, ruff ok, web lint/vitest/build ok, e2e ok
- 03:52 M9 done: `parley seed`, make seed/demo/bench/smoke, RUN_ME.md, ADR-0005/0006, vault statuses, morning report draft — tests: 140 py passed, ruff ok, web lint/vitest/build ok, e2e 2 passed; bench 22/22 avg 0.923 vs naive 0.0
- 04:05 Stretch 1/3/4: supplier memory in dossier, /bench score chart, seeded chats marked read — tests: 141 py passed, ruff ok, web lint/vitest/build ok, e2e 2 passed
- 04:00 Iteration 8: verified baseline (make check green), reviewed fresh screenshots (polished), refreshed MORNING_REPORT, STATUS: DONE — tests: 141 py passed, e2e 2 passed

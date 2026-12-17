# Morning report — Parley MVP

Branch `night/mvp`, everything committed, nothing pushed. Start here: `RUN_ME.md`.

## What works
```
make setup      # venv, python + web deps, playwright chromium
make demo       # seeds the DB if empty, serves cockpit + API on http://localhost:8000
make seed       # reset + pre-run P01, P05 (3 bidders), P11; P02 held for approval; 18 cases ready
make check      # pytest + ruff + web lint/vitest/build + Playwright smoke
make bench      # negotiator vs simulator on 22 cases
```
- **Cockpit** (WhatsApp-style, three panes): negotiations grouped by case, status dots, saved €, unread; chat with supplier e-mails, term-sheet cards (C total + cost breakdown), claim chips, reasoning bubbles, inline approval cards, attachments side sheet; details pane with dossier tags (evidence + IDs), savings card, cost bar, supplier memory; Approvals, Replay, Bench, Settings views; Buyer Copilot ("why did you offer that?" is answered from the event log).
- **Autonomy L0–L3** enforced server-side before any move (L2 default; deals above €250k / €1M always need a person). A flagged supplier e-mail escalates to approval even at L3.
- **E-mail layer**: every move is an RFC 5322 message with threading headers; the simulated suppliers answer by `.eml` file (`code/parley/var/mail/outbox|inbox`). SMTP/IMAP adapter exists, localhost only, off by default.
- **Paste an e-mail** starts a case (known trigger letters map to their case).
- **Bench view** has a score chart per case (`/bench`).
- **Screenshots**: `night/screens/*.png` (written by the Playwright smoke test).

## Benchmark (`make bench`, simulator personas, seed 0)
22 cases, 22 deals, average score **0.923** vs naive **0.0** (naive = accept the first offer), guard violations **0**, contradicted claims **0**. Saved to `code/parley/var/bench/`.

| case | persona | C open | C deal | C best est. | score | rounds |
|---|---|---:|---:|---:|---:|---:|
| P01 | naive | 1,235,353 | 1,159,992 | 1,159,906 | 1.00 | 5 |
| P02 | standard | 2,634,667 | 2,461,597 | 2,461,482 | 1.00 | 5 |
| P03 | frozen | 4,206,374 | 3,933,780 | 3,933,780 | 1.00 | 5 |
| P04 | frozen | 187,427 | 160,584 | 160,292 | 0.99 | 5 |
| P05 | free_capacity, full_book, naive | 391,021 | 287,616 | 287,604 | 1.00 | 13 |
| P06 | cash_short, standard | 2,016,109 | 1,386,591 | 1,318,407 | 0.90 | 3 |
| P07 | free_capacity | 27,980,679 | 24,284,176 | 23,649,282 | 0.85 | 2 |
| P08 | hedged | 1,145,184 | 911,211 | 910,421 | 1.00 | 5 |
| P09 | full_book | 385,823 | 352,453 | 352,453 | 1.00 | 5 |
| P10 | full_book | 1,384,945 | 1,096,769 | 1,096,627 | 1.00 | 5 |
| P11 | cash_short | 797,855 | 664,971 | 632,984 | 0.81 | 2 |
| P12 | standard | 975,322 | 808,978 | 761,054 | 0.78 | 2 |
| P13 | naive | 323,209 | 271,126 | 258,391 | 0.80 | 2 |
| P14 | hedged | 233,146,416 | 109,268,587 | 98,601,760 | 0.92 | 5 |
| P15 | standard | 382,586 | 320,772 | 320,526 | 1.00 | 5 |
| P16 | standard | 1,009,505 | 829,255 | 793,440 | 0.83 | 2 |
| P17 | standard | 802,854 | 766,234 | 750,381 | 0.70 | 2 |
| P18 | refocus | 298,225 | 251,940 | 251,582 | 0.99 | 5 |
| P19 | free_capacity | 78,426 | 64,779 | 61,982 | 0.83 | 2 |
| S01 | naive | 117,623 | 96,985 | 95,038 | 0.91 | 2 |
| S02 | naive | 644,632 | 533,396 | 533,017 | 1.00 | 9 |
| S03 | hedged | 4,246,467 | 3,937,155 | 3,937,155 | 1.00 | 5 |

Caveat: the simulator is our own (hidden floor = should-cost ± noise + persona margin), so scores are indicative, not a claim about real suppliers.

## Mocked or simplified, not done
- **The real LLM was never called** (no `ANTHROPIC_API_KEY` in the sandbox). Fake provider everywhere; `LLM_ENABLED=1` + key switches on the Analyst and Writer rewrite (guarded, falls back to templates). `make smoke` is ready but unrun, so real-model output quality is untested.
- Suppliers are simulated; no real mailbox was touched. A real mailbox would need a reply-waiting loop and restart support.
- Strategy/closing is deterministic code by design (ADR-0002); no LLM strategist.
- Attachments: markdown/JSON only (no PDF/XLSX in the Analyst, no PDF quote).
- Supplier memory feeds the next dossier as evidence lines (stretch, done); the memory itself is simple (past outcomes per supplier).
- Policy editor in the UI only sets the autonomy level.
- Case files are built by us from the trigger documents (the data package has none); assumptions are listed in `knowledge/cases.py`.
- S03 on the kit's scripted arena sim scores 0.12–0.53: that script floors at 90 % of its opening price regardless of cost, so tuning would overfit. Decided as won't-fix; the arena env is not part of the benchmark.
- Not done (optional stretch): Copilot token streaming, dark mode, PDF quote attachment, ArenaEnv regression bench.

## Known issues
See `night/NIGHT_STATE.md` ("Known issues"). aiosmtpd hangs on this Python build, so the SMTP adapter is tested against a small in-process SMTP server.

## Suggested next steps
1. Run `make smoke` with a key and read the real e-mails; tune the writer prompt.
2. Stretch leftovers: Copilot streaming, dark mode, PDF quotes, ArenaEnv regression bench.
3. Connect a real mailbox in a sandbox account (reply loop, allow-list).
4. Shadow mode on historic negotiations; CI regression gate on the benchmark.

## Money
App LLM calls: 0 calls, $0.00 (`llm_usage` table empty). The overnight loop's own spend is reported by the outer script (about $10 after iteration 8).

## Decisions taken overnight
Details in `night/NIGHT_STATE.md` → Decisions. ADRs: [[ADR-0005-App-Store-SQLite]], [[ADR-0006-Mail-LocalMailbox-First]]. Other: new case builder assumptions, `mail` is the default environment for UI-started cases and the seed, Tailwind 4 / Vite 8 stack, seed never wipes a DB that already has started cases when run through `make demo`.

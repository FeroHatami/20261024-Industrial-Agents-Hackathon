---
tags: [roadmap, phase]
status: mvp-done
---
# Phase 5 Product

**Goal:** A buyer can use it ([[Product-Surface]]).

## Work
- [x] FastAPI + SSE over the event bus
- [x] Cockpit web: chats, term-sheet cards, claim chips, reasoning bubbles, details panel
- [x] Copilot chat with tool access to dossier and event log
- [x] Approvals inbox and policy envelope editor
- [x] Mail connector: read, draft, send
- [x] Replay mode; audit export

## Exit criteria
- End-to-end demo: price-increase e-mail in an inbox → dossier → drafts → approval → deal
- UI crash does not stop running cases
- Read-only and approval modes enforced server-side

## Notes
MVP built overnight: `parley/api`, `code/web`, `make demo`. Mail: RFC 5322 over a local mailbox (default) and an SMTP/IMAP adapter restricted to localhost (not used against any real server). Open: policy envelope editor (only the autonomy level is editable), audit export, mail connector against a real mailbox, real-mail reply waiting loop.

Back to [[Roadmap]].

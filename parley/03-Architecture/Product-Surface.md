---
tags: [architecture, ui, product]
---
# Product surface

How a buyer sees and steers the system. Visual reference: `assets/tacto-ui-reference/` (clean, light "Buyer Hub", WhatsApp-like chat list).

## Cockpit (web)
- **Left**: search; pinned **Copilot**; one chat per negotiation thread (supplier avatar, case badge, last message, status dot, unread, euros saved); RFQ threads grouped under their case; collapsible **Agents** (Researcher, Analyst, Writer) showing their logs as messages.
- **Chat**: supplier e-mails left, ours right (subject in bold); **term-sheet cards** with computed `C` and breakdown; **claim chips** (verified / contradicted / irrelevant / duplicate); attachments as file bubbles with a parsed view; grey **reasoning bubbles** ("Analyst: supplier is cash-squeezed, offering 14 days for −3 %").
- **Details panel**: case file, dossier tags and top claims, `C_open` / current best / target, savings, cost-breakdown bar, replay link.
- **Composer**: Copilot questions and commands ("why did you offer 129.90?"); an optional instruction box per thread; disabled where policy says so.
- **Approvals inbox**: drafts and closes waiting for a person, with the reason they were held.
- **Replay**: load any event log and play the negotiation back.

## API
`GET /api/chats`, `GET /api/chats/{id}/messages`, `GET /api/stream` (SSE), `POST /api/copilot`, `POST /api/cases`, `POST /api/approvals/{id}`, `GET /api/runs`, `GET /api/runs/{id}`.

## Integrations
Mail (IMAP/SMTP or Microsoft Graph) first; Teams intake next; ERP/P2P read connectors later ([[Phase-5-Product]], [[Phase-6-Pilot]]). The UI is an observer and control layer over the event log: if it crashes, running cases continue.

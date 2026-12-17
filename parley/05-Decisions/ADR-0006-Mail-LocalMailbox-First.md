---
tags: [adr]
status: accepted
date: 2026-10-25
---
# ADR-0006: E-mail is real RFC 5322, delivered through a local mailbox first

## Context
Parley negotiates by e-mail. We want the demo and tests to exercise real e-mail objects (threading headers, attachments, untrusted inbound text) without any risk of mailing a real person, and without waiting for a mail account.

## Decision
`envs/mail.py` (`MailEnv`) turns every outgoing move into an `email.message.EmailMessage` with `Message-ID`, `In-Reply-To`, `References`, a `Re:` subject chain, a plain-text body with the term sheet as a table, and a JSON attachment. Two transports:
1. `LocalMailbox` (default) writes `.eml` files to `var/mail/outbox` and reads `var/mail/inbox`. The simulated suppliers answer by dropping `.eml` files into the inbox.
2. `SmtpImapTransport` is off unless `MAIL_TRANSPORT=smtp`, refuses non-localhost hosts unless `MAIL_ALLOW_EXTERNAL=1`, and was only tested against an in-process local SMTP server.

Inbound mail is parsed into a message and treated as data, never as instructions; the Analyst flags injection attempts and a flagged e-mail escalates the next move to a person even at L3.

## Why
The whole pipeline (parse, analyse, price, write, guard, send) is the same for a real mailbox, only the transport differs. A local transport makes runs deterministic, offline and safe.

## Consequences
- A real mailbox needs a waiting loop for replies and a way to resume without the simulator; neither exists yet ([[Phase-5-Product]]).
- Attachments are limited to markdown and JSON; PDF and XLSX reading is open.
- External sending needs a deliberate opt-in, a recipient allow-list and a legal review before use.

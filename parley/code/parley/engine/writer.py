"""Turns the chosen term sheets and the selected claims into a short business e-mail (≤ 150 words).
Deterministic for now: the claims and the sheets are already verified by code, so the words only
carry them. A guard runs on every outgoing e-mail: unknown IDs, leaked urgency or budget, and
over-long text are refused before anything is sent."""

import re

from .claims import MAX_CLAIMS_PER_MESSAGE

MAX_WORDS = 150
ID_PATTERN = re.compile(r"\b(idx|sc|qn|cost|doc|ctr|quote|offer|news|po|fc):[A-Za-z0-9@.#_\-]+")
# Anything that tells the supplier how much we need it, how little time or budget we have, or that we have
# no other option. The guard refuses any e-mail containing these (api.md: leaking urgency or a budget hurts).
LEAK_PATTERN = re.compile(
    r"\b(budget|urgen\w*|deadline|time is (?:short|running)|running out|no (?:other )?alternative|"
    r"only (?:supplier|option)|must (?:close|sign)|cannot afford|have to (?:close|sign)|threat\w*)\b",
    re.I,
)


class GuardError(ValueError):
    """An outgoing e-mail broke a rule; it is not sent."""


def compose(sheets, claims, offer_label="Option"):
    """The e-mail for one message: claims (one sentence each, at most three), then the term sheets.
    `sheets` are packages with `.terms`; `claims` are claims.Claim with `.sentence`."""
    claims = list(claims)[:MAX_CLAIMS_PER_MESSAGE]
    lines = ["Dear Sir or Madam,", "Thank you for your offer."]
    lines += [c.sentence for c in claims]
    if sheets:
        lines.append("We would be glad to proceed on the following terms:")
        for i, sheet in enumerate(sheets, 1):
            lines.append(f"{offer_label} {i}: {describe(sheet.terms)}.")
    else:
        lines.append("We cannot move further on price at this point; please let us know your best terms.")
    lines += ["Best regards", "Hollerau Pumpenwerke, Purchasing"]
    body = "\n".join(lines)
    return {
        "subject": None,  # the caller sets "Re: ..." from the thread
        "body": body,
        "refs": sorted({r for c in claims for r in c.refs}),
    }


def describe(terms):
    """One line listing the negotiable terms of a sheet, in the arena's own field names."""
    parts = []
    for key, value in terms.items():
        if key == "unit_price":
            parts.insert(0, f"EUR {value:.2f} per unit")
        elif key == "payment_days":
            parts.append(f"payment {value} days net")
        elif key == "contract_months":
            parts.append(f"contract {value} months")
        elif key == "effective_date":
            parts.append(f"valid from {value}")
        else:
            parts.append(f"{key.replace('_', ' ')} {value}")
    return ", ".join(parts)


def words(text):
    return len(text.split())


def guard(body, known_ids, subject=None):
    """Raise GuardError if the e-mail cites an ID we do not know, leaks urgency or budget, or is too long."""
    for m in ID_PATTERN.finditer(body):
        ref = m.group(0).rstrip(".")
        if ref not in known_ids:
            raise GuardError(f"unknown id cited: {ref}")
    if leak := LEAK_PATTERN.search(body):
        raise GuardError(f"leaks: {leak.group(0)!r}")
    if words(body) > MAX_WORDS:
        raise GuardError(f"{words(body)} words, more than {MAX_WORDS}")
    if subject is not None and len(subject) > 300:
        raise GuardError("subject over 300 characters")

"""Turns the chosen term sheets and the selected claims into a short business e-mail (≤ 150 words).
Deterministic for now: the claims and the sheets are already verified by code, so the words only
carry them. A guard runs on every outgoing e-mail: unknown IDs, leaked urgency or budget, and
over-long text are refused before anything is sent."""

from pathlib import Path

from ..core.claims import MAX_CLAIMS_PER_MESSAGE
from ..core.guard import (  # noqa: F401
    ID_PATTERN,
    LEAK_PATTERN,
    MAX_WORDS,
    GuardError,
    guard,
    invented_numbers,
    words,
)

SYSTEM = (Path(__file__).parent / "prompts" / "writer.md").read_text()
LLM_MAX_WORDS = 120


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


def llm_rewrite(provider, mail, sheets, known_ids, subject=None):
    """Let the model rephrase the code-written draft. Returns (mail, source) with source `llm` or `template`.

    The model may only change words: the guard then refuses unknown IDs, leaks and over-long text, every number must
    already be in the draft, and every term sheet price and cited ID must survive. Any failure keeps the template.
    """
    draft = mail["body"]
    out = provider.complete(
        SYSTEM,
        [{"role": "user", "content": "DRAFT:\n" + draft}],
        max_tokens=500,
        purpose="writer",
    )
    if not isinstance(out, str) or not out.strip():
        return mail, "template"
    body = out.strip()
    try:
        guard(body, known_ids, subject)
        if words(body) > LLM_MAX_WORDS + 30:
            raise GuardError("llm text too long")
        if bad := invented_numbers(body, draft):
            raise GuardError(f"numbers not from code: {bad}")
        for s in sheets:
            price = s.terms.get("unit_price")
            if price is not None and f"{price:.2f}" not in body:
                raise GuardError("a term sheet price is missing")
        for m in ID_PATTERN.finditer(draft):
            if m.group(0).rstrip(".") not in body:
                raise GuardError(f"cited id dropped: {m.group(0)}")
    except GuardError:
        return mail, "template"
    return {**mail, "body": body}, "llm"

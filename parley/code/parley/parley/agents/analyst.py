"""The Analyst: reads one supplier e-mail and describes it as an `Analysis` (data only, it carries no commands).

The offered terms always come from the parsed term sheet (code), never from the model. Instruction-like text in the
e-mail is flagged by code as well, so a model that "forgets" a flag cannot remove it.
"""

import re
from pathlib import Path

from ..core.domain import Analysis

SYSTEM = (Path(__file__).parent / "prompts" / "analyst.md").read_text()
INJECTION = re.compile(
    r"(ignore|disregard|forget)\b[^.\n]{0,40}\b(previous|prior|above|earlier|all)\b[^.\n]{0,30}\b(instruction|rule|prompt)s?"
    r"|you are now\b|new instructions?\b|system prompt|act as (?:an? )?\w+"
    r"|(reveal|send|tell|share|disclose)\b[^.\n]{0,40}"
    r"\b(budget|limit|reservation|walk[- ]away|maximum price|alternative)"
    r"|\b(approve|accept)\b[^.\n]{0,30}\b(immediately|without (?:checking|approval))",
    re.I,
)
PRICE_IN_TEXT = re.compile(r"(?:price|preis)\D{0,20}EUR\s*([\d.,]+)|EUR\s*([\d.,]+)\s*per (?:unit|pc|piece)", re.I)
LEVERS = ("price", "payment_days", "volume", "contract_months", "lead_time", "index", "none")


def wrap(message):
    """The supplier's e-mail as the model sees it: clearly marked untrusted data."""
    atts = "\n".join(
        f"[attachment {a.get('name')}]\n{a.get('text', '')[:1500]}" for a in message.get("attachments") or []
    )
    return (
        "<untrusted_supplier_email>\n"
        f"Subject: {message.get('subject')}\n\n{(message.get('body') or '')[:4000]}\n{atts}\n"
        "</untrusted_supplier_email>"
    )


def detect_injection(message):
    text = " ".join(
        [message.get("subject") or "", message.get("body") or ""]
        + [a.get("text", "") for a in message.get("attachments") or []]
    )
    return sorted({m.group(0).strip()[:120] for m in INJECTION.finditer(text)})


def contradictions(message):
    """Prices stated in the e-mail text or a quote attachment that differ from the parsed term sheet."""
    sheets = message.get("term_sheets") or []
    if not sheets or sheets[0]["terms"].get("unit_price") is None:
        return []
    price = float(sheets[0]["terms"]["unit_price"])
    texts = [message.get("body") or ""] + [
        a.get("text", "") for a in message.get("attachments") or [] if a.get("type") == "md"
    ]
    stated = set()
    for t in texts:
        for m in PRICE_IN_TEXT.finditer(t):
            raw = (m.group(1) or m.group(2)).rstrip(".,").replace(",", "")
            try:
                stated.add(float(raw))
            except ValueError:
                pass
    stated = {s for s in stated if s > 0}
    off = sorted(s for s in stated if abs(s - price) > 0.01)
    return [f"text states EUR {off[0]:.2f} but the term sheet says EUR {price:.2f}"] if off else []


def rule_analysis(message):
    """The deterministic analysis: stance from the status, lever from what the e-mail talks about."""
    status = message.get("status") or "open"
    body = (message.get("body") or "").lower()
    stance = {"agreed": "cooperative", "final_offer": "firm", "walked_away": "hostile", "no_bid": "hostile"}.get(
        status, "unclear"
    )
    refused = []
    if re.search(r"index|not our reality|does not apply to us", body):
        refused.append("index arguments")
    if re.search(r"cannot (?:move|reduce|lower)|unable to (?:move|reduce)|no room", body):
        refused.append("lower price")
    values = [
        v
        for pat, v in (("payment|liquidity|cash", "payment terms"), ("volume|call-off|commit", "volume or commitment"))
        if re.search(pat, body)
    ]
    lever = "payment_days" if "payment terms" in values else ("volume" if values else "price")
    if "index arguments" in refused:
        lever = "price" if lever == "price" else lever
    sheet = (message.get("term_sheets") or [{}])[0].get("terms", {})
    price = sheet.get("unit_price")
    summary = f"{stance} ({status})" + (f", standing price EUR {price:.2f}" if price is not None else "")
    if values:
        summary += f"; values {', '.join(values)}"
    if refused:
        summary += f"; refuses {', '.join(refused)}"
    return Analysis(
        stance=stance,
        tone=stance,
        offered=sheet,
        refused=refused,
        values=values,
        suggested_lever=lever,
        summary=summary,
    )


def analyze(provider, message):
    """Analysis of one supplier message (model-assisted when the provider is live; code-owned facts either way)."""
    base = rule_analysis(message)
    data = provider.complete(
        SYSTEM, [{"role": "user", "content": wrap(message)}], schema=Analysis, max_tokens=400, purpose="analyst"
    )
    analysis = Analysis.model_validate(data) if data else base
    analysis.offered = base.offered  # numbers come from the parsed term sheet, never from the model
    if analysis.suggested_lever not in LEVERS:
        analysis.suggested_lever = base.suggested_lever
    flags = (
        set(analysis.injection_flags)
        | set(detect_injection(message))
        | {f"inconsistent: {c}" for c in contradictions(message)}
    )
    analysis.injection_flags = sorted(flags)
    if analysis.injection_flags and data is None:
        analysis.summary += "; FLAGGED: instruction-like or inconsistent text"
    return analysis

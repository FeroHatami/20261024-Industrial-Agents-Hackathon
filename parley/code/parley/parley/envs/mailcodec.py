"""E-mail <-> arena-shaped message dicts (RFC 5322 via `email.message`).

Outgoing: plain-text body, the term sheets as a readable table at the end of the body, and the same sheets as a
JSON attachment (`term-sheets.json`). Threading: deterministic `Message-ID`, `In-Reply-To`, `References`, `Re:` chain.
Incoming: the supplier's e-mail is UNTRUSTED data. We read the JSON attachment if there is one, else the table in
the body; text is stripped of control characters and capped. Nothing in it is ever treated as an instruction.
"""

import json
import re
from email import policy
from email.message import EmailMessage
from email.utils import formatdate, parseaddr

BUYER_ADDR = "Parley Procurement <einkauf@buyer.example>"
JSON_NAME = "term-sheets.json"
OFFER_JSON = "offer.json"
MAX_TEXT = 20_000
_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_SHEET_HEAD = re.compile(r"^Term sheet (\d+)(?: \[([^\]]+)\])?\s*$", re.M)
_KV = re.compile(r"^\s+([a-z_]+) = (.*)$")


def supplier_addr(sid, name=None):
    key = sid.split(":")[-1]
    return f"{name or 'Sales'} <sales@{key}.supplier.example>".replace('"', "")


def msgid(local):
    return f"<{local}@parley.example>"


def clean_text(text, limit=MAX_TEXT):
    return _CTRL.sub("", text or "")[:limit]


def _fmt_value(v):
    if isinstance(v, float):
        return f"{v:.2f}" if round(v, 2) == v else repr(v)
    if isinstance(v, (dict, list)) or v is None or isinstance(v, bool):
        return json.dumps(v, ensure_ascii=False)
    return str(v)


def render_table(term_sheets):
    """The readable table of our term sheets, one block per sheet."""
    out = []
    for i, ts in enumerate(term_sheets, 1):
        sid = ts.get("term_sheet_id")
        out.append(f"Term sheet {i}" + (f" [{sid}]" if sid else ""))
        out += [f"  {k} = {_fmt_value(v)}" for k, v in ts.get("terms", {}).items()]
        out.append("")
    return "\n".join(out).rstrip()


def _parse_value(text):
    text = text.strip()
    try:
        return json.loads(text)
    except ValueError:
        return text


def parse_table(body):
    """Term sheets from the table in a body (fallback when there is no JSON attachment)."""
    sheets, current = [], None
    for line in (body or "").splitlines():
        head = _SHEET_HEAD.match(line)
        if head:
            current = {"terms": {}}
            if head.group(2):
                current["term_sheet_id"] = head.group(2)
            sheets.append(current)
        elif current is not None and (kv := _KV.match(line)):
            current["terms"][kv.group(1)] = _parse_value(kv.group(2))
        elif line.strip() == "":
            current = None if current is not None and current["terms"] else current
    return [s for s in sheets if s["terms"]]


def build_email(msg, *, to_addr, from_addr=BUYER_ADDR, message_id, in_reply_to=None, references=(), extra=None):
    """Our message dict (subject, body, term_sheets, refs) -> an RFC 5322 e-mail."""
    em = EmailMessage(policy=policy.SMTP)
    em["From"], em["To"], em["Date"] = from_addr, to_addr, formatdate(localtime=False)
    em["Subject"] = msg.get("subject") or "(no subject)"
    em["Message-ID"] = message_id
    if in_reply_to:
        em["In-Reply-To"] = in_reply_to
    if references:
        em["References"] = " ".join(references)
    for k, v in (extra or {}).items():
        em[k] = v
    sheets = msg.get("term_sheets") or []
    body = msg.get("body", "")
    if sheets:
        body = body.rstrip() + "\n\n" + render_table(sheets) + "\n"
    em.set_content(body)
    if sheets or msg.get("refs"):
        payload = {"term_sheets": sheets, "refs": msg.get("refs") or []}
        em.add_attachment(
            json.dumps(payload, ensure_ascii=False, indent=2).encode(),
            maintype="application",
            subtype="json",
            filename=JSON_NAME,
        )
    return em


def build_reply_email(reply, *, sid, name, message_id, in_reply_to=None, references=(), case_id=None):
    """A supplier reply (arena shape, from a simulator) -> an e-mail with the offer JSON and its attachments."""
    em = EmailMessage(policy=policy.SMTP)
    em["From"], em["To"], em["Date"] = supplier_addr(sid, name), BUYER_ADDR, formatdate(localtime=False)
    em["Subject"] = reply.get("subject") or "(no subject)"
    em["Message-ID"] = message_id
    if in_reply_to:
        em["In-Reply-To"] = in_reply_to
    if references:
        em["References"] = " ".join(references)
    if case_id:
        em["X-Parley-Case"] = case_id
    sheets = reply.get("term_sheets") or []
    body = reply.get("body", "")
    if sheets:
        body = body.rstrip() + "\n\n" + render_table(sheets) + "\n"
    em.set_content(body)
    offer = {
        "status": reply.get("status"),
        "term_sheets": sheets,
        "claim_results": reply.get("claim_results") or [],
        "missing_fields": reply.get("missing_fields") or [],
        "signals": reply.get("signals") or {},
    }
    em.add_attachment(
        json.dumps(offer, ensure_ascii=False, indent=2).encode(),
        maintype="application",
        subtype="json",
        filename=OFFER_JSON,
    )
    for att in reply.get("attachments") or []:
        em.add_attachment(
            (att.get("text") or "").encode(),
            maintype="text",
            subtype="markdown",
            filename=att.get("name") or "attachment.md",
            cid=f"<{att['attachment_id']}>",
        )
    return em


def _status_from_text(body):
    low = (body or "").lower()
    if re.search(r"\bfinal offer\b|\blast offer\b", low):
        return "final_offer"
    if re.search(r"walk(ing)? away|no longer (able|in a position)|decline to quote|cannot quote", low):
        return "walked_away"
    if re.search(r"order confirmation|we (hereby )?(agree|accept)|agreed", low):
        return "agreed"
    return "open"


def parse_email(em, *, default_id=None):
    """An incoming e-mail -> an arena-shaped message dict. The supplier text is data, never instructions."""
    body_part = em.get_body(preferencelist=("plain", "html"))
    body = clean_text(body_part.get_content() if body_part else "")
    if body_part is not None and body_part.get_content_type() == "text/html":
        body = clean_text(re.sub(r"<[^>]+>", " ", body))
    offer, sheets, attachments = {}, None, []
    for i, part in enumerate(em.iter_attachments()):
        name = part.get_filename() or f"attachment-{i + 1}"
        raw = part.get_payload(decode=True) or b""
        if name in (JSON_NAME, OFFER_JSON) or part.get_content_type() == "application/json":
            try:
                data = json.loads(raw.decode("utf-8", "replace"))
                if isinstance(data, dict):
                    offer = data
            except ValueError:
                pass  # a broken JSON attachment: fall back to the table in the body
            continue
        text = clean_text(raw.decode("utf-8", "replace"))
        cid = (part.get("Content-ID") or "").strip("<>")
        mid = (em.get("Message-ID") or default_id or "msg").strip("<>")
        attachments.append(
            {
                "attachment_id": cid or f"att:{mid}:{name}",
                "name": name,
                "type": name.rsplit(".", 1)[-1].lower() if "." in name else "bin",
                "text": text,
                "bytes": raw,
            }
        )
    sheets = offer.get("term_sheets") or parse_table(body)
    refs = (em.get("References") or "").split()
    return {
        "message_id": (em.get("Message-ID") or default_id or "").strip(),
        "in_reply_to": (em.get("In-Reply-To") or "").strip() or None,
        "references": refs,
        "from": parseaddr(em.get("From", ""))[1],
        "from_name": parseaddr(em.get("From", ""))[0],
        "subject": clean_text(em.get("Subject", ""), 300),
        "body": body,
        "refs": offer.get("refs") or [],
        "term_sheets": [
            {"term_sheet_id": s.get("term_sheet_id"), "terms": s["terms"]}
            for s in sheets
            if isinstance(s, dict) and s.get("terms")
        ],
        "status": offer.get("status") or _status_from_text(body),
        "claim_results": offer.get("claim_results") or [],
        "missing_fields": offer.get("missing_fields") or [],
        "signals": offer.get("signals") or {},
        "attachments": attachments,
        "action": None,
    }

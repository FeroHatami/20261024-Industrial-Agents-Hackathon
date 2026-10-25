"""'Paste an e-mail' intake: a raw supplier e-mail starts a case through the case builder.

The pasted text is untrusted data: we only look for supplier and part names or IDs, a percentage, a price and a
date in it; no instruction in it is followed. If the e-mail is one of the known trigger letters (same supplier
and part), the trigger's case is used; otherwise a case is built from a document row made from the e-mail.
"""

import hashlib
import re
from datetime import datetime

from .cases import build_case, build_case_from_doc
from .world import World, canonical

MONTHS = {
    m: i
    for i, m in enumerate(
        [
            "january",
            "february",
            "march",
            "april",
            "may",
            "june",
            "july",
            "august",
            "september",
            "october",
            "november",
            "december",
        ],
        1,
    )
}


class IntakeError(ValueError):
    pass


def _find_supplier(world, text):
    low = text.lower()
    if m := re.search(r"sup:\d{5}", text):
        return canonical(m.group(0))
    best = None
    for r in world.q("select id, name from suppliers where blocked = 0 or blocked is null"):
        name = (r["name"] or "").lower()
        core = re.sub(r"\b(gmbh|co\.?|kg|ag|se|ltd|mbh|&|und)\b", "", name).strip(" ,.")
        for needle in (name, core):
            if needle and needle in low and (best is None or len(needle) > best[0]):
                best = (len(needle), canonical(r["id"]))
    return best[1] if best else None


def _find_part(world, text, sid):
    if m := re.search(r"part:\d{6}", text):
        return m.group(0)
    low = text.lower()
    rows = world.q("select id, description from parts")
    hits = [r["id"] for r in rows if r["description"] and r["description"].lower() in low]
    if len(hits) > 1:
        supplied = {q["part_id"] for q in world.q("select distinct part_id from sourcing where supplier_id = ?", sid)}
        hits = [h for h in hits if h in supplied] or hits
    return hits[0] if hits else None


def _date(text):
    if m := re.search(r"\b(\d{1,2})\.?\s+(" + "|".join(MONTHS) + r")\s+(\d{4})\b", text, re.I):
        return f"{m.group(3)}-{MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"
    if m := re.search(r"\b(20\d\d-\d\d-\d\d)\b", text):
        return m.group(1)
    return None


def case_from_email(raw, world=None):
    """A case file from a pasted supplier e-mail (subject line optional on the first line)."""
    world = world or World()
    text = (raw or "").strip()
    if len(text) < 20:
        raise IntakeError("the e-mail is too short to read")
    sid = _find_supplier(world, text)
    if sid is None:
        raise IntakeError("could not match a supplier: name it or give its ID (sup:70110)")
    pid = _find_part(world, text, sid)
    docs = world.trigger_documents()
    for d in docs:  # one of the known trigger letters
        if canonical(d["supplier_id"]) == sid and (pid is None or pid in (d["part_ids"] or "").split(";")):
            return build_case(world, d["id"])
    if pid is None:
        raise IntakeError("could not match a part: name it or give its ID (part:310010)")
    pct = re.search(r"(\d+(?:[.,]\d+)?)\s*%", text)
    price = re.search(r"(?:to|at|new price)\D{0,12}EUR\s*([\d.,]+)|EUR\s*([\d.,]+)\s*per", text, re.I)
    subject = text.splitlines()[0].lstrip("# ").strip()[:120]
    key = hashlib.sha1(text.encode()).hexdigest()[:4].upper()
    doc = {
        "id": f"doc:paste-{sid.split(':')[-1]}-X{key}",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "kind": "email",
        "supplier_id": sid,
        "part_ids": pid,
        "subject": subject,
        "author": sid,
        "file": None,
        "asked_pct": float(pct.group(1).replace(",", ".")) if pct else None,
        "asked_price": float((price.group(1) or price.group(2)).rstrip(".,").replace(",", ".")) if price else None,
        "effective_date": _date(text),
        "notice_days": None,
    }
    if doc["asked_pct"] is not None and doc["asked_price"] is None:
        cur = world.current_price(pid, sid)
        doc["asked_price"] = round(cur * (1 + doc["asked_pct"] / 100), 2) if cur else None
    return build_case_from_doc(world, doc, text=text)

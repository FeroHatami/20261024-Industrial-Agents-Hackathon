"""The chat timeline: stored e-mails, term-sheet cards, claim chips, reasoning bubbles and approval cards as one
ordered list (what the cockpit renders). Everything is derived from the app DB; nothing is invented here."""

import math
from datetime import UTC

from arena_kit.docs import standard_terms

from ..core.cost import cost_breakdown, total_cost
from ..core.pricing import default_standard

AGENTS = {
    "dossier_ready": "Researcher",
    "analysis": "Analyst",
    "email_sent": "Strategist",
    "accept": "Strategist",
    "walk_away": "Strategist",
}
AGENT_KEYS = {"researcher": "Researcher", "analyst": "Analyst", "writer": "Writer"}
SYSTEM_EVENTS = {"status", "case_opened", "result", "approval_decided"}


def _ts(dt):
    if hasattr(dt, "timestamp"):
        # SQLite hands back naive datetimes; the store writes UTC
        return (dt if dt.tzinfo else dt.replace(tzinfo=UTC)).timestamp()
    return float(dt or 0)


def _cost(case, terms, standard):
    try:
        c = total_cost(case, terms, standard)
        if math.isinf(c):
            return None, {}
        return c, {k: round(v, 2) for k, v in cost_breakdown(case, terms, standard).items()}
    except Exception:
        return None, {}


def _sheets(case, msg, standard):
    out = []
    for ts in msg["term_sheets"]:
        c, bd = _cost(case, ts["terms"], standard)
        out.append({"term_sheet_id": ts.get("term_sheet_id"), "terms": ts["terms"], "c": c, "breakdown": bd})
    return out


def thread_timeline(store, case_id, thread_id, last_read=0):
    case = store.get_case(case_id)["case_file"]
    msgs = store.messages(case_id, thread_id)
    events = [e for e in store.events(case_id) if e["thread_id"] in (thread_id, None)]
    first_thread = case["suppliers"][0] == thread_id
    sent_events = [e for e in events if e["kind"] == "email_sent" and e["thread_id"] == thread_id]
    items, seen, out_i = [], [], 0
    last_in = max((m["id"] for m in msgs if m["direction"] == "in" and m["term_sheets"]), default=None)
    for i, m in enumerate(msgs):
        inbound = m["direction"] == "in"
        standard = {**default_standard(case), **standard_terms(seen)}
        claims = []
        if not inbound:
            ev = sent_events[out_i] if out_i < len(sent_events) else None
            out_i += 1
            claims = [
                {"sentence": c["sentence"], "refs": c["refs"], "result": None}
                for c in (ev or {"data": {}})["data"].get("claims", [])
            ]
            nxt = next((n for n in msgs[i + 1 :] if n["direction"] == "in"), None)
            for r in (nxt or {}).get("claim_results") or []:
                if r.get("index") is not None and r["index"] < len(claims):
                    claims[r["index"]]["result"] = r["result"]
        sheets = _sheets(case, m, standard)
        if inbound and m["id"] == last_in:
            for s in sheets:
                s["standing"] = True
        items.append(
            {
                "type": "email",
                "key": f"m{m['id']}",
                "id": m["id"],
                "direction": m["direction"],
                "from": m["sender"],
                "subject": m["subject"],
                "body": m["body"],
                "ts": _ts(m["created_at"]),
                "status": m["status"],
                "message_id": m["message_id"],
                "in_reply_to": m["in_reply_to"],
                "refs": m["refs"],
                "term_sheets": sheets,
                "claims": claims,
                "attachments": [
                    {"id": a["attachment_id"], "name": a["name"], "type": a["type"]}
                    for a in (m["raw"].get("attachments") or [])
                ],
                "unread": inbound and m["id"] > last_read,
            }
        )
        seen.append({**m["raw"], "attachments": m["raw"].get("attachments") or []})
    for e in events:
        item = _event_item(e, first_thread)
        if item:
            items.append(item)
    for a in store.approvals(case_id=case_id):
        if a["thread_id"] == thread_id:
            items.append(_approval_item(a))
    items.sort(key=lambda x: (x["ts"], x["key"]))
    return items


def _event_item(e, first_thread):
    kind = e["kind"]
    if kind == "note":
        if e["data"].get("from_buyer"):
            return {"type": "note", "key": f"e{e['id']}", "text": e["why"], "ts": e["ts"]}
        return {"type": "system", "key": f"e{e['id']}", "text": e["why"], "ts": e["ts"], "kind": kind}
    if kind in AGENTS:
        return {
            "type": "reasoning",
            "key": f"e{e['id']}",
            "agent": AGENTS[kind],
            "kind": kind,
            "text": e["why"],
            "data": e["data"],
            "ts": e["ts"],
        }
    if kind in SYSTEM_EVENTS and (e["thread_id"] or first_thread):
        return {
            "type": "system",
            "key": f"e{e['id']}",
            "text": e["why"],
            "ts": e["ts"],
            "kind": kind,
            "data": e["data"],
        }
    return None


def _approval_item(a):
    payload = a["payload"] or {}
    msg = payload.get("message") or {}
    terms = payload.get("terms") or ((msg.get("term_sheets") or [{}])[0].get("terms")) or {}
    return {
        "type": "approval",
        "key": f"a{a['id']}",
        "approval_id": a["id"],
        "kind": a["kind"],
        "status": a["status"],
        "reason": a["reason"],
        "approver": a["approver"],
        "note": a["note"],
        "decided_by": a["decided_by"],
        "summary": {"terms": terms, "subject": msg.get("subject"), "body": msg.get("body")},
        "ts": a["ts"],
    }


def agent_timeline(store, case_id, agent_key):
    """One internal agent's log for a case as chat messages (Researcher / Analyst / Writer)."""
    name = AGENT_KEYS[agent_key]
    out = []
    for e in store.events(case_id):
        if agent_key == "writer" and e["kind"] == "email_sent":
            text = f"Wrote the e-mail to {e['thread_id']}: text by {e['data'].get('writer', 'template')}."
        elif AGENTS.get(e["kind"]) == name:
            text = e["why"]
        else:
            continue
        out.append(
            {
                "type": "reasoning",
                "key": f"e{e['id']}",
                "agent": name,
                "kind": e["kind"],
                "text": text,
                "data": e["data"],
                "ts": e["ts"],
            }
        )
    return out

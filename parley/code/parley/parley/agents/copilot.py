"""The Buyer Copilot: a chat for the buyer with read-only tools and a few commands.

Tool selection is deterministic (intent rules), so it works offline; a live model only rephrases the answer from
the data the tools returned (and code refuses an answer with numbers that are not in that data). Commands
(`start`, `approve`, `reject`, `pause`) go through `AppService`, the same permission path as the API.
"""

import re
from pathlib import Path

from ..core.guard import invented_numbers
from ..knowledge.cases import KIT_SIM_CASES  # noqa: F401  (documented dependency: case ids come from the builder)

SYSTEM = (Path(__file__).parent / "prompts" / "copilot.md").read_text()
CASE_REF = re.compile(r"\b(?:case:)?([PS]\d{2})\b", re.I)
PRICE = re.compile(r"\b(\d{1,4}[.,]\d{1,2})\b")
SUGGESTIONS = ["Why this offer?", "Show dossier", "Start P01", "Run all sims", "What needs my approval?"]


def _eur(v):
    return f"EUR {v:,.2f}" if v is not None else "n/a"


class Copilot:
    def __init__(self, service, provider=None):
        self.svc, self.provider = service, provider

    # -- the chat ---------------------------------------------------------------------------------

    async def chat(self, text, context=None):
        """One user turn -> {"reply", "intent", "actions", "data"}; `context` is the open chat's case and thread."""
        context = context or {}
        text = (text or "").strip()
        intent, reply, data, actions = await self._route(text, context)
        if self.provider is not None and data and intent not in ("help",):
            reply = self._rephrase(text, reply, data)
        return {"reply": reply, "intent": intent, "actions": actions, "data": data, "suggestions": SUGGESTIONS}

    def _rephrase(self, question, fallback, data):
        """A live model words the answer from the tool data; any number it adds that is not in the data -> fallback."""
        out = self.provider.complete(
            SYSTEM,
            [{"role": "user", "content": f"QUESTION: {question}\n\nDATA:\n{data}\n\nDRAFT ANSWER:\n{fallback}"}],
            max_tokens=300,
            purpose="copilot",
        )
        if isinstance(out, str) and out.strip() and not invented_numbers(out, f"{data} {fallback}"):
            return out.strip()
        return fallback

    async def _route(self, text, ctx):
        low = text.lower()
        case_id = self._case_in(text) or ctx.get("case_id")
        if re.search(r"\b(approve|reject|decline)\b", low):
            return self._decide(low, case_id)
        if re.search(r"\b(pause|stop)\b", low) and case_id:
            self.svc.pause(case_id)
            return "pause", f"Paused {case_id}.", f"case {case_id} paused", [{"type": "pause", "case_id": case_id}]
        if re.search(r"run (all |the )?(sims?|simulations?|bench\w*)", low):
            out = await self.svc.run_bench()
            data = (
                f"{out['cases']} cases, {out['deals']} deals, average score {out['avg_score']:.2f} vs naive "
                f"{out['avg_naive_score']:.2f}, guard violations {out['guard_violations']}, "
                f"contradicted {out['contradicted']}"
            )
            return "bench", f"Ran the simulator benchmark: {data}.", data, [{"type": "bench"}]
        if re.search(r"\b(start|run|open|negotiate|begin)\b", low) and (m := CASE_REF.search(text)):
            return await self._start(m.group(1).upper(), low)
        if re.search(r"\bwhy\b|explain|how did you|reason", low):
            return self._explain(text, case_id, ctx.get("thread_id"))
        if "dossier" in low or "tags" in low:
            return self._dossier(case_id)
        if re.search(r"approval|waiting|pending|needs? my", low):
            return self._approvals()
        if re.search(r"bench|sims?\b|score", low):
            return self._bench()
        if re.search(r"status|cases|list|overview|what('s| is) (running|going on)", low):
            return self._status()
        return (
            "help",
            'I can explain offers from the event log ("why did you offer 129.90?"), show a dossier, start a '
            'case ("start P01"), list what waits for approval, approve or reject, pause a case, or show the '
            "benchmark.",
            "",
            [],
        )

    # -- tools ------------------------------------------------------------------------------------

    def _case_in(self, text):
        m = CASE_REF.search(text)
        return f"case:{m.group(1).upper()}" if m else None

    async def _start(self, short, low):
        level = "L3" if re.search(r"\bl3\b|autonom", low) else None
        case_id = self.svc.start_case(short, level=level)
        return (
            "start",
            f"Started {case_id}. The negotiation runs in the background; open its chat to watch it.",
            f"case {case_id} started",
            [{"type": "start", "case_id": case_id}],
        )

    def _decide(self, low, case_id):
        rows = [a for a in self.svc.store.approvals("pending") if not case_id or a["case_id"] == case_id]
        if not rows:
            return "approvals", "Nothing is waiting for approval.", "", []
        a = rows[0]
        verb = "approve" if "approve" in low else "reject"
        (self.svc.approve if verb == "approve" else self.svc.reject)(a["id"], "via Copilot", "buyer (Copilot)")
        return (
            verb,
            f"Done: {verb}d the {a['kind']} for {a['case_id']} ({a['reason']}).",
            f"approval {a['id']} {verb}d",
            [{"type": verb, "approval_id": a["id"]}],
        )

    def _approvals(self):
        rows = self.svc.store.approvals("pending")
        if not rows:
            return "approvals", "Nothing is waiting for approval.", "", []
        lines = [f"{a['case_id']}: {a['kind']} ({a['reason']})" for a in rows]
        return "approvals", f"{len(rows)} waiting: " + "; ".join(lines), "\n".join(lines), []

    def _status(self):
        rows = self.svc.cases()
        active = [r for r in rows if r["status"] not in ("ready",)]
        if not active:
            return "status", 'No negotiation has started yet. Say "start P01" to begin one.', "", []
        lines = [f"{r['case_id']} {r['title']}: {r['status']}" for r in active]
        return "status", f"{len(active)} negotiations: " + "; ".join(lines[:6]), "\n".join(lines), []

    def _bench(self):
        b = self.svc.bench()
        if not b:
            return "bench", "No benchmark has been run yet (`parley bench --env sim`).", "", []
        s = b["summary"]
        data = (
            f"{s['cases']} cases, {s['deals']} deals, average score {s['avg_score']:.2f} vs naive "
            f"{s['avg_naive_score']:.2f}, guard violations {s['guard_violations']}, contradicted {s['contradicted']}"
        )
        return "bench", f"Latest simulator benchmark: {data}.", data, []

    def _dossier(self, case_id):
        if not case_id or not self.svc.store.get_case(case_id):
            return "dossier", 'Open a negotiation first (or name one, e.g. "dossier P01").', "", []
        d = self.svc.dossier(case_id)
        tags = ", ".join(d["tags"]) or "no special situation"
        ev = "; ".join(d["evidence"][:4])
        return "dossier", f"Dossier for {case_id}: tags {tags}. Evidence: {ev}.", f"tags {tags}. {ev}", []

    def _explain(self, text, case_id, thread_id):
        """Answer 'why did you offer X?' from the event log: the matching e-mail event, its reasoning and its claims."""
        store = self.svc.store
        if not case_id:
            running = [r for r in store.list_cases() if r["status"] != "ready"]
            case_id = running[-1]["case_id"] if running else None
        if not case_id:
            return "explain", "There is no negotiation yet, so there is nothing to explain.", "", []
        events = [e for e in store.events(case_id) if e["kind"] in ("email_sent", "accept", "walk_away", "candidates")]
        sent = [e for e in events if e["kind"] == "email_sent" and (not thread_id or e["thread_id"] == thread_id)]
        wanted = {float(p.replace(",", ".")) for p in PRICE.findall(text)}
        pick = next(
            (
                e
                for e in reversed(sent)
                if any(
                    abs(p["terms"].get("unit_price", -1) - w) < 0.006
                    for p in e["data"].get("packages", [])
                    for w in wanted
                )
            ),
            sent[-1] if sent else None,
        )
        if pick is None:
            last = events[-1] if events else None
            return "explain", (last["why"] if last else "We have not made an offer in this case yet."), "", []
        d = pick["data"]
        pk = d.get("packages", [])
        first = next(
            (p["terms"] for p in pk for w in wanted if abs(p["terms"].get("unit_price", -1) - w) < 0.006), None
        )
        first = first or (pk[0]["terms"] if pk else {})
        claims = "; ".join(c["sentence"] for c in d.get("claims", [])) or "no data claims this round"
        reasoning = [
            e["why"]
            for e in store.events(case_id)
            if e["kind"] in ("analysis", "dossier_ready") and e["id"] < pick["id"]
        ][-2:]
        data = f"{pick['why']}. Claims: {claims}. " + " ".join(reasoning)
        reply = (
            f"We offered {_eur(first.get('unit_price'))} because: {pick['why']}. "
            f"Every number was priced by code (equal value to the supplier, lower cost to us). Claims cited: {claims}."
        )
        return "explain", reply, data, [{"type": "explain", "event_id": pick["id"]}]

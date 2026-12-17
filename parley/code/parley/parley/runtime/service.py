"""The application service: the one permission path for everything that reads or changes state.

The API routes and the Copilot's commands both call these methods, so a rule enforced here (read-only mode, the
autonomy policy, one decision per approval) holds for the UI, the API and the chat alike.
"""

import json
import math

from ..core.domain import Policy
from ..knowledge.cases import get_case
from ..knowledge.dossier import build_world_dossier
from ..knowledge.intake import case_from_email
from . import timeline
from .bench import latest_bench
from .events import read_events

TYPE_LABEL = {
    "price_increase": "Price ↑",
    "renewal": "Renewal",
    "rfq": "RFQ",
    "bundling": "Bundle",
    "raw_material": "Raw material",
    "capacity": "Capacity",
    "quality": "Quality",
}
AGENT_ROWS = [
    {"chat_id": "agent--researcher", "name": "Researcher", "blurb": "Dossiers and evidence"},
    {"chat_id": "agent--analyst", "name": "Analyst", "blurb": "Reads supplier e-mails"},
    {"chat_id": "agent--writer", "name": "Writer", "blurb": "Drafts our e-mails"},
]


def _finite(x):
    if isinstance(x, float):
        return x if math.isfinite(x) else None
    if isinstance(x, dict):
        return {k: _finite(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_finite(v) for v in x]
    return x


def _preview(m):
    text = (m["body"] or "").strip().split("\n")
    skip = (
        "dear",
        "guten tag",
        "hello",
        "hi ",
        "thank you",
        "viele gr",
        "best regards",
        "kind regards",
        "mit freundlichen",
    )
    lines = [ln.strip() for ln in text if ln.strip()]
    lines = [ln for ln in lines if not (ln.lower().startswith(skip) and (len(ln) <= 40 or ln.endswith(",")))]
    # the first sentence that carries content; signature lines come last, so they only win when nothing else is left
    line = next((ln for ln in lines if len(ln) > 25), lines[0] if lines else "")
    return (line or m["subject"] or "")[:110]


def _first_c(svc, case, msg):
    if not msg or not msg["term_sheets"]:
        return None
    from arena_kit.docs import standard_terms

    from ..core.cost import total_cost
    from ..core.pricing import default_standard

    try:
        standard = {**default_standard(case), **standard_terms([msg["raw"]])}
        c = total_cost(case, msg["term_sheets"][0]["terms"], standard)
        return None if c == float("inf") else c
    except Exception:
        return None


class ReadOnlyError(PermissionError):
    pass


class AppService:
    def __init__(self, store, runner, world, read_only=False):
        self.store, self.runner, self.world = store, runner, world
        self.read_only = read_only

    def _write(self):
        if self.read_only:
            raise ReadOnlyError("the server is in read-only mode")

    # -- reads ------------------------------------------------------------------------------------

    def cases(self):
        out = []
        for row in self.store.list_cases():
            row["policy"] = self.store.get_policy(row["case_id"]).model_dump()
            row["pending_approvals"] = len(self.store.approvals("pending", row["case_id"]))
            out.append(row)
        return out

    def case(self, case_id):
        row = self.store.get_case(case_id)
        if row is None:
            raise KeyError(case_id)
        row["policy"] = self.store.get_policy(case_id).model_dump()
        row["threads"] = self.store.threads(case_id)
        row["approvals"] = self.store.approvals(case_id=case_id)
        return row

    def dossier(self, case_id, supplier_id=None):
        case = self.store.get_case(case_id)["case_file"]
        sid = supplier_id or case["suppliers"][0]
        d = build_world_dossier(self.world, case, sid, case["buyer"]["current_unit_price"], self.world.facts)
        d.memory = [m for m in self.store.memory(sid) if m["case_id"] != case_id]
        if d.memory:
            last = d.memory[-1]
            d.evidence.append(f"last case with this supplier ({last['case_id']}): {last['summary'] or last['outcome']}")
        return d.to_dict()

    def thread(self, case_id, thread_id):
        return self.store.messages(case_id, thread_id)

    def events(self, case_id, after_id=0):
        return self.store.events(case_id, after_id)

    # -- chats (the left list and the timelines) --------------------------------------------------

    @staticmethod
    def thread_chat_id(case_id, sid):
        return f"thread--{case_id.split(':')[-1]}--{sid.split(':')[-1]}"

    @staticmethod
    def parse_chat_id(chat_id):
        kind, _, rest = chat_id.partition("--")
        if kind == "thread":
            short, _, sid = rest.partition("--")
            return "thread", f"case:{short}", f"sup:{sid}"
        return kind, rest, None

    def chats(self):
        """Pinned Copilot, one row per thread (grouped by case), and the internal agents."""
        threads = []
        parties = self.store.parties()
        pending = self.store.approvals("pending")
        for row in self.store.list_cases():
            if row["status"] == "ready":
                continue
            case = self.store.get_case(row["case_id"])["case_file"]
            part = self.world.part(case["parts"][0]) or {}
            result = row["result"] or {}
            for t in self.store.threads(row["case_id"]):
                chat_id = self.thread_chat_id(row["case_id"], t["supplier_id"])
                msgs = self.store.messages(row["case_id"], t["thread_id"])
                if not msgs:
                    continue
                last, first_in = msgs[-1], next((m for m in msgs if m["direction"] == "in"), None)
                status = t["status"]
                if any(a["case_id"] == row["case_id"] and a["thread_id"] == t["thread_id"] for a in pending):
                    status = "waiting_approval"
                elif row["status"] == "done":
                    status = (
                        "agreed" if result.get("deal") and result.get("supplier_id") == t["supplier_id"] else "lost"
                    )
                elif row["status"] in ("paused", "killed", "error", "suggest_only"):
                    status = row["status"]
                opening = _first_c(self, case, first_in)
                saved = None
                if row["status"] == "done" and result.get("supplier_id") == t["supplier_id"] and result.get("c_deal"):
                    saved = (result.get("c_open") or 0) - result["c_deal"]
                elif opening and t["standing_c"]:
                    saved = max(0.0, opening - t["standing_c"])
                last_read = self.store.get_read(chat_id)
                threads.append(
                    {
                        "chat_id": chat_id,
                        "case_id": row["case_id"],
                        "case_title": row["title"],
                        "case_type": row["type"],
                        "type_label": TYPE_LABEL.get(row["type"], row["type"]),
                        "case_status": row["status"],
                        "supplier_id": t["supplier_id"],
                        "supplier_name": (parties.get(t["supplier_id"]) or {}).get("name") or t["supplier_id"],
                        "category": part.get("category"),
                        "status": status,
                        "preview": _preview(last),
                        "last_ts": timeline._ts(last["created_at"]),
                        "unread": sum(m["direction"] == "in" and m["id"] > last_read for m in msgs),
                        "saved_eur": round(saved, 2) if saved else None,
                        "category_goal": case["buyer"].get("category_goal"),
                    }
                )
        threads.sort(key=lambda r: -r["last_ts"])
        return {
            "copilot": {"chat_id": "copilot", "name": "Buyer Copilot"},
            "threads": threads,
            "agents": AGENT_ROWS,
            "approvals": len(pending),
        }

    def chat_messages(self, chat_id, case_id=None):
        kind, a, b = self.parse_chat_id(chat_id)
        if kind == "thread":
            if self.store.get_case(a) is None:
                raise KeyError(chat_id)
            last_read = self.store.get_read(chat_id)
            return timeline.thread_timeline(self.store, a, b, last_read)
        if kind == "agent":
            if a not in timeline.AGENT_KEYS:
                raise KeyError(chat_id)
            if not case_id:
                return []
            return timeline.agent_timeline(self.store, case_id, a)
        raise KeyError(chat_id)

    def mark_read(self, chat_id):
        kind, case_id, sid = self.parse_chat_id(chat_id)
        if kind != "thread":
            return
        msgs = self.store.messages(case_id, f"{sid}")
        if msgs:
            self.store.set_read(chat_id, max(m["id"] for m in msgs))

    def figures(self, case_id):
        """The savings card: opening C, best standing C, alternative, the result."""
        row = self.store.get_case(case_id)
        case = row["case_file"]
        result = row["result"] or {}
        opens, nows = [], []
        best_t, best_msg = None, None
        for t in self.store.threads(case_id):
            msgs = self.store.messages(case_id, t["thread_id"])
            first_in = next((m for m in msgs if m["direction"] == "in"), None)
            c = _first_c(self, case, first_in)
            if c:
                opens.append(c)
            if t["standing_c"] and t["status"] not in ("walked_away", "no_bid"):
                nows.append(t["standing_c"])
                if best_t is None or t["standing_c"] < best_t["standing_c"]:
                    best_t = t
                    best_msg = next((m for m in reversed(msgs) if m["direction"] == "in" and m["term_sheets"]), None)
        alt = (case["buyer"].get("alternative") or {}).get("terms", {})
        c_alt = result.get("c_alt")
        if c_alt is None and alt.get("unit_price"):
            from ..core.cost import total_cost

            c_alt = total_cost(case, alt)
        c_open = result.get("c_open") or (min(opens) if opens else None)
        c_now = result.get("c_deal") or (min(nows) if nows else None)
        return {
            "c_open": c_open,
            "c_now": c_now,
            "c_alt": c_alt,
            "c_best": result.get("c_best"),
            "saved_eur": round(c_open - c_now, 2) if c_open and c_now else None,
            "saved_pct": round(100 * (c_open - c_now) / c_open, 2) if c_open and c_now else None,
            "score": result.get("score"),
            "deal": result.get("deal"),
            "breakdown": result.get("cost_breakdown") or self._standing_breakdown(case, best_msg),
        }

    def _standing_breakdown(self, case, msg):
        """Where the cost of the standing offer comes from (the cheapest live thread's last sheet)."""
        if not msg:
            return None
        from arena_kit.docs import standard_terms

        from ..core.pricing import default_standard

        standard = {**default_standard(case), **standard_terms([msg["raw"]])}
        _, bd = timeline._cost(case, msg["term_sheets"][-1]["terms"], standard)
        return bd or None

    def memory(self, supplier_id):
        return self.store.memory(supplier_id)

    def bench(self):
        return latest_bench()

    def runs(self):
        rows = []
        root = self.runner.run_root
        for d in sorted(root.glob("*")) if root.exists() else []:
            files = sorted(d.glob("*.jsonl"))
            if files:
                rows.append({"run_id": d.name, "files": [f.name for f in files]})
        return rows

    def run(self, run_id):
        d = self.runner.run_root / run_id
        if not d.is_dir():
            raise KeyError(run_id)
        return self.dump({f.stem: read_events(f) for f in sorted(d.glob("*.jsonl"))})

    # -- writes (every one checks the server mode first) ------------------------------------------

    def start_case(self, ref=None, *, email=None, level=None, env_kind="mail", seed=0):
        """Open a case from a built case id (P01), a pasted supplier e-mail, or a case dict, and start it."""
        self._write()
        if email:
            case = case_from_email(email, self.world)
        elif isinstance(ref, dict):
            case = ref
        else:
            case = get_case(ref, self.world)
        existing = self.store.get_case(case["case_id"])
        if existing and existing["status"] in ("done", "killed", "error"):
            self.store.reset_case(case["case_id"])
        self.runner.create(case, level=level, env_kind=env_kind, env_config={"seed": seed})
        self.runner.start(case["case_id"])
        return case["case_id"]

    async def run_bench(self):
        """Run the simulator benchmark on every built case (a few seconds) and save it."""
        self._write()
        import asyncio

        from .bench import run_bench

        out = await asyncio.to_thread(run_bench, self.world)
        return out["summary"] | {"stamp": out["stamp"]}

    def approve(self, approval_id, note="", by="buyer"):
        self._write()
        return self.runner.decide(approval_id, True, note, by)

    def reject(self, approval_id, note="", by="buyer"):
        self._write()
        return self.runner.decide(approval_id, False, note, by)

    def pause(self, case_id):
        self._write()
        self.runner.pause(case_id)

    def resume(self, case_id):
        self._write()
        self.runner.resume(case_id)

    def kill(self, case_id):
        self._write()
        self.runner.kill(case_id)

    def set_level(self, level, case_id="*"):
        self._write()
        self.store.set_policy(Policy(level=level), case_id)

    def instruct(self, case_id, thread_id, text):
        """A note to our agent for one thread (never sent to the supplier)."""
        self._write()
        if self.store.get_policy(case_id).level == "L0":
            raise PermissionError("L0 is suggest only: notes are not used")
        self.runner.add_note(case_id, thread_id, text[:1000])

    def dump(self, obj):
        """JSON-safe copy: non-finite floats (an impossible cost is inf) become null."""
        return _finite(json.loads(json.dumps(obj, default=str, allow_nan=True)))

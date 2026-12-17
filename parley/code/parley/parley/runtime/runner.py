"""The asyncio case runner. One background task per case, talking only to an `Environment`.

Each step: the negotiator decides (code prices every number), the policy envelope rules on the move
(send / hold for approval / suggest only), the environment executes it, and everything is persisted to the
app DB and the run's JSONL and published on the bus. Open cases resume after a restart by replaying our
stored messages into a fresh (deterministic) environment. Pause, resume and kill are per case.
"""

import asyncio
from datetime import datetime
from pathlib import Path

from ..agents.analyst import analyze
from ..agents.llm import FakeProvider
from ..agents.negotiator import Negotiator
from ..config import RUNS_DIR
from ..core import policy as policy_lib
from ..core.cost import total_cost
from ..core.threads import live_threads
from .events import Bus
from .store import Store

OPEN_STATUSES = ("running", "waiting_approval", "paused")
MAX_STEPS = 200


class _Ctl:
    """Per-case control: pause, kill and a wake-up for approval waits."""

    def __init__(self):
        self.running = asyncio.Event()
        self.running.set()
        self.wake = asyncio.Event()
        self.killed = False
        self.task = None
        self.analyzed = set()  # message ids the analyst has read
        self.flagged = {}  # thread id -> flags of a supplier e-mail that needs a person's eyes


def _eur(x):
    return f"€{x:,.0f}" if isinstance(x, int | float) and x == x and abs(x) != float("inf") else "n/a"


def _score(x):
    return f"{x * 100:.0f}/100" if isinstance(x, int | float) else "n/a"


def _closing_line(result):
    if not result.get("deal"):
        return f"case closed without a deal (opening offer C {_eur(result.get('c_open'))})"
    return (
        f"case closed: deal at C {_eur(result.get('c_deal'))} vs their opening {_eur(result.get('c_open'))}, "
        f"score {_score(result.get('score'))}"
    )


class CaseRunner:
    def __init__(
        self, store: Store, env_factory, facts, *, bus=None, run_root=None, step_delay=0.0, world=None, provider=None
    ):
        """`env_factory(env_kind, env_config) -> Environment`; `facts`: claims.Facts for the negotiator."""
        self.store, self.env_factory, self.facts = store, env_factory, facts
        self.bus = bus or Bus()
        self.run_root = Path(run_root) if run_root else RUNS_DIR
        self.step_delay = step_delay
        self.world = world
        self.provider = provider or FakeProvider()  # LLM (analyst, writer); the fake one means code-only fallbacks
        self._ctl: dict[str, _Ctl] = {}
        self.bus.subscribe(self._persist_event)

    # -- public API (all called from the event loop) ----------------------------------------------

    def create(self, case, *, level=None, env_kind="sim", env_config=None):
        """Register a case (status `ready`); `level` sets its autonomy level, else the default policy applies."""
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        run_id = f"{stamp}-{case['case_id'].split(':')[-1]}"
        existing = self.store.get_case(case["case_id"])
        self.store.save_case(
            case,
            env_kind=env_kind,
            env_config=env_config,
            level=level,
            run_id=(existing or {}).get("run_id") or run_id,
        )
        return case["case_id"]

    def start(self, case_id):
        """Run (or continue) the case in a background task."""
        row = self.store.get_case(case_id)
        if row is None:
            raise KeyError(case_id)
        if row["status"] in ("done", "killed"):
            raise ValueError(f"{case_id} is already {row['status']}")
        ctl = self._ctl.get(case_id)
        if ctl and ctl.task and not ctl.task.done():
            ctl.running.set()
            return ctl.task
        ctl = self._ctl[case_id] = _Ctl()
        ctl.task = asyncio.create_task(self._run(case_id, ctl), name=f"case-{case_id}")
        return ctl.task

    def pause(self, case_id):
        ctl = self._ctl.get(case_id)
        if ctl and ctl.task and not ctl.task.done():
            ctl.running.clear()
            self._status(case_id, "paused", "paused by the buyer")

    def resume(self, case_id):
        ctl = self._ctl.get(case_id)
        if ctl and ctl.task and not ctl.task.done():
            ctl.running.set()
            ctl.wake.set()
            return ctl.task
        return self.start(case_id)

    def kill(self, case_id):
        ctl = self._ctl.get(case_id)
        if ctl:
            ctl.killed = True
            ctl.running.set()
            ctl.wake.set()
        row = self.store.get_case(case_id)
        if row and row["status"] not in ("done", "killed"):
            self._status(case_id, "killed", "killed by the buyer")

    def decide(self, approval_id, approve, note="", by="buyer"):
        """Approve or reject a held move; wakes the case waiting on it. Returns the approval row."""
        row = self.store.get_approval(approval_id)
        if row is None:
            raise KeyError(approval_id)
        if row["status"] == "suggested":
            raise ValueError("L0 is suggest only: raise the autonomy level to act on this draft")
        status = "approved" if approve else "rejected"
        if not self.store.decide_approval(approval_id, status, by, note):
            raise ValueError(f"approval {approval_id} is already {row['status']}")
        self._emit(
            row["case_id"],
            "approval_decided",
            f"{row['kind']} {status} by {by}" + (f": {note}" if note else ""),
            approval_id=approval_id,
            status=status,
            action=row["kind"],
            supplier=row["thread_id"],
        )
        ctl = self._ctl.get(row["case_id"])
        if ctl:
            ctl.wake.set()
        return self.store.get_approval(approval_id)

    def add_note(self, case_id, thread_id, text):
        """A buyer's note to our agent (never sent to the supplier)."""
        self._emit(case_id, "note", f"Buyer note: {text}", supplier=thread_id, from_buyer=True)

    def resume_open(self):
        """After a restart: continue every case that was running or waiting."""
        return [self.start(r["case_id"]) for r in self.store.list_cases() if r["status"] in OPEN_STATUSES]

    async def wait(self, case_id, timeout=60):
        ctl = self._ctl.get(case_id)
        if ctl and ctl.task:
            await asyncio.wait_for(asyncio.shield(ctl.task), timeout)

    # -- internals --------------------------------------------------------------------------------

    def _persist_event(self, event):
        self.store.add_event(event.kind, event.case_id, event.why, event.data, ts=event.t)

    def _status(self, case_id, status, why=""):
        self.store.set_case(case_id, status=status)
        self._emit(case_id, "status", why or status, status=status)

    def _emit(self, case_id, kind, why, **data):
        row = self.store.get_case(case_id)
        run_dir = self.run_root / row["run_id"] if row and row["run_id"] else None
        from .events import EventLog

        EventLog(run_dir / f"{case_id.split(':')[-1]}.jsonl" if run_dir else None, self.bus).emit(
            kind, case_id, why, **data
        )

    def _sync(self, case_id, case, threads):
        """Persist every message not stored yet (opening quotes, our sends, replies, the order confirmation)."""
        for sid, msgs in threads.items():
            name = (self.world.supplier(sid) or {}).get("name") if self.world else None
            self.store.save_party(sid, name or sid)
            have = self.store.message_count(case_id, sid)
            for m in msgs[have:]:
                self.store.add_message(case_id, sid, m)
            status = next((m.get("status") for m in reversed(msgs) if m.get("from") != "buyer"), None)
            c = None
            terms = next(
                (
                    m["term_sheets"][0]["terms"]
                    for m in reversed(msgs)
                    if m.get("from") != "buyer" and m.get("term_sheets")
                ),
                None,
            )
            if terms:
                try:
                    c = round(total_cost(case, terms), 2)
                except Exception:
                    c = None
            self.store.save_thread(case_id, sid, sid, status=status, standing_c=c)

    def _open_or_resume(self, env, case, case_id):
        case, threads = env.open(case)
        sent = self.store.messages(case_id, direction="out")
        for m in sent:  # deterministic replay of what we already sent
            raw = {k: v for k, v in m["raw"].items() if k in ("subject", "body", "term_sheets", "refs")}
            env.send(m["thread_id"], raw)
        return case, env.threads()

    async def _run(self, case_id, ctl):
        row = self.store.get_case(case_id)
        case = row["case_file"]
        env = self.env_factory(row["env_kind"], row["env_config"])
        run_dir = self.run_root / row["run_id"]
        nego = Negotiator(self.facts, run_dir=run_dir, bus=self.bus, provider=self.provider)
        try:
            resumed = bool(self.store.messages(case_id))
            case, threads = await asyncio.to_thread(self._open_or_resume, env, case, case_id)
            self._sync(case_id, case, threads)
            self._status(case_id, "running", "resumed after a restart" if resumed else "negotiation started")
            for _ in range(MAX_STEPS):
                if env.result is not None or await self._gate(case_id, ctl):
                    break
                threads = env.threads()
                await self._analyze_new(case_id, case, threads, ctl)
                if not live_threads(threads):
                    await self._execute(
                        case_id, case, env, nego, next(iter(threads)), {"action": {"type": "walk_away"}}
                    )
                    break
                decision = await asyncio.to_thread(nego.decide, case, threads)
                sid, msg = decision["supplier_id"], decision["message"]
                ok = await self._govern(case_id, case, threads, sid, msg, ctl)
                if ok is None:
                    return  # held for good (suggest only, rejected, killed)
                await self._execute(case_id, case, env, nego, sid, msg)
                if self.step_delay:
                    await asyncio.sleep(self.step_delay)
            self._sync(case_id, case, env.threads())
            if env.result is not None:
                self._finish(case_id, case, env)
        except Exception as e:  # a failing case must not take the server down
            self.store.set_case(case_id, status="error", note=f"{type(e).__name__}: {e}")
            self._emit(case_id, "note", f"case stopped by an error: {type(e).__name__}: {e}", error=True)
            raise

    async def _analyze_new(self, case_id, case, threads, ctl):
        """The Analyst reads each new supplier e-mail once; flagged e-mails escalate the next move to a person."""
        for sid, msgs in threads.items():
            last = next((m for m in reversed(msgs) if m.get("from") != "buyer"), None)
            mid = last and last.get("message_id")
            if not mid or mid in ctl.analyzed:
                continue
            ctl.analyzed.add(mid)
            a = await asyncio.to_thread(analyze, self.provider, last)
            self._emit(case_id, "analysis", f"Analyst: {a.summary}", supplier=sid, analysis=a.model_dump(mode="json"))
            if a.injection_flags:
                ctl.flagged[sid] = a.injection_flags

    async def _gate(self, case_id, ctl):
        """Wait while paused; True when the case was killed."""
        if not ctl.running.is_set():
            await ctl.running.wait()
            if not ctl.killed:
                self._status(case_id, "running", "resumed by the buyer")
        return ctl.killed

    async def _govern(self, case_id, case, threads, sid, msg, ctl):
        """Apply the autonomy envelope to a move. Returns True to execute it, None to stop the task."""
        action = msg.get("action")
        kind = "send" if not action else ("accept" if action["type"] == "accept" else "walk")
        pol_kind = {"send": "counter", "accept": "accept", "walk": "walk_away"}[kind]
        terms = None
        if kind == "accept":
            terms = next(
                (
                    ts["terms"]
                    for m in reversed(threads[sid])
                    for ts in m.get("term_sheets") or []
                    if ts.get("term_sheet_id") == action.get("term_sheet_id")
                ),
                None,
            )
        elif kind == "send" and msg.get("term_sheets"):
            terms = msg["term_sheets"][0]["terms"]
        rounds = sum(m.get("from") == "buyer" for ev in threads.values() for m in ev)
        verdict = policy_lib.check(self.store.get_policy(case_id), pol_kind, case, terms, rounds)
        if verdict.mode == "auto" and sid in ctl.flagged:
            flags = "; ".join(ctl.flagged[sid])[:200]
            verdict = policy_lib.Verdict("approve", f"escalated: the supplier's e-mail was flagged ({flags})", "buyer")
        if verdict.mode == "auto":
            return True
        payload = {"message": msg, "terms": terms}
        if verdict.mode == "suggest":
            self.store.add_approval(case_id, sid, kind, payload, verdict.reason, verdict.approver, "suggested")
            self._status(case_id, "suggest_only", f"draft ready, {verdict.reason}")
            return None
        pending = [a for a in self.store.approvals("pending", case_id) if a["thread_id"] == sid and a["kind"] == kind]
        if pending:
            aid = pending[0]["id"]
        else:
            aid = self.store.add_approval(case_id, sid, kind, payload, verdict.reason, verdict.approver)
            self._emit(
                case_id,
                "approval_requested",
                f"{kind} needs approval: {verdict.reason}",
                approval_id=aid,
                action=kind,
                supplier=sid,
                approver=verdict.approver,
            )
        self._status(case_id, "waiting_approval", f"waiting for {verdict.approver}: {verdict.reason}")
        while True:
            if ctl.killed:
                return None
            a = self.store.get_approval(aid)
            if a["status"] == "approved":
                ctl.flagged.pop(sid, None)
                self._status(case_id, "running", "approved, continuing")
                return True
            if a["status"] == "rejected":
                self._status(case_id, "paused", f"{kind} rejected: {a['note'] or 'no note'}; resume to re-decide")
                return None
            ctl.wake.clear()
            try:
                await asyncio.wait_for(ctl.wake.wait(), 0.5)
            except TimeoutError:
                pass

    async def _execute(self, case_id, case, env, nego, sid, msg):
        action = msg.get("action")
        if action:
            await asyncio.to_thread(env.close, sid, action)
        else:
            await asyncio.to_thread(env.send, sid, msg)
        self._sync(case_id, case, env.threads())

    def _finish(self, case_id, case, env):
        result = env.result
        won = result.get("supplier_id") if result.get("deal") else None
        for sid in case["suppliers"]:
            outcome = "deal" if sid == won else ("no_deal" if not won else "lost")
            self.store.add_memory(
                sid,
                case_id,
                outcome,
                f"{case.get('title')}: {outcome}, C {_eur(result.get('c_deal'))}, score {_score(result.get('score'))}",
                {"c_open": result.get("c_open"), "c_deal": result.get("c_deal"), "score": result.get("score")},
            )
        self.store.set_case(case_id, status="done", result=result)
        self._emit(
            case_id,
            "result",
            _closing_line(result),
            **{k: v for k, v in result.items() if k != "deal"},
            deal=bool(result.get("deal")),
        )

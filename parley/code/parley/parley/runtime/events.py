"""Every decision is an event: one JSON line per event in `runs/<stamp>/<case>.jsonl`, and the same
event on an in-process bus for the cockpit. Each event carries a one-line human "why"."""

import json
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

KINDS = (
    "case_opened",
    "dossier_ready",
    "analysis",
    "candidates",
    "email_sent",
    "reply_received",
    "claim_results",
    "accept",
    "walk_away",
    "result",
    "note",
    "status",
    "approval_requested",
    "approval_decided",
)


@dataclass
class Event:
    kind: str
    case_id: str
    why: str
    data: dict = field(default_factory=dict)
    t: float = field(default_factory=time.time)


class Bus:
    """A tiny in-process publish/subscribe bus; the cockpit's SSE stream subscribes to it."""

    def __init__(self):
        self._subs, self._lock = [], threading.Lock()

    def subscribe(self, fn):
        with self._lock:
            self._subs.append(fn)
        return fn

    def publish(self, event):
        with self._lock:
            subs = list(self._subs)
        for fn in subs:
            try:
                fn(event)
            except Exception:  # a broken UI listener must never stop a negotiation
                pass


class EventLog:
    """Writes one case's events to its JSONL file and publishes them on the bus."""

    def __init__(self, path=None, bus=None):
        self.path = Path(path) if path else None
        self.bus = bus
        self._lock = threading.Lock()
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def emit(self, kind, case_id, why, **data):
        if kind not in KINDS:
            raise ValueError(f"unknown event kind {kind!r}")
        event = Event(kind, case_id, why, data)
        line = json.dumps(asdict(event), ensure_ascii=False, default=str)
        if self.path:
            with self._lock, self.path.open("a", encoding="utf-8") as f:
                f.write(line + "\n")
        if self.bus:
            self.bus.publish(event)
        return event


def read_events(path):
    """The events of one run file, in order (for replay and reports)."""
    with Path(path).open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]

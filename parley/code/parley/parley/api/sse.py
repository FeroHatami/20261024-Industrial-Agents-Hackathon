"""Server-sent events: the runner's bus, fanned out to every connected cockpit (with a heartbeat)."""

import asyncio
import json
from dataclasses import asdict


class Broadcaster:
    def __init__(self, bus, loop=None):
        self.loop, self.queues = loop, set()
        bus.subscribe(self._on_event)

    def _on_event(self, event):
        """Called on whatever thread emitted the event: hand it to the event loop."""
        loop = self.loop
        if loop is None or loop.is_closed():
            return
        data = asdict(event)
        data["thread_id"] = data["data"].get("supplier")
        for q in list(self.queues):
            loop.call_soon_threadsafe(q.put_nowait, data)

    async def stream(self, heartbeat=15.0):
        q = asyncio.Queue(maxsize=1000)
        self.queues.add(q)
        try:
            yield ": connected\n\n"
            while True:
                try:
                    data = await asyncio.wait_for(q.get(), heartbeat)
                    yield f"event: {data['kind']}\ndata: {json.dumps(data, default=str)}\n\n"
                except TimeoutError:
                    yield ": heartbeat\n\n"
        finally:
            self.queues.discard(q)

"""The Live Final's rule: no human input, and no reading of the event feed, the screen, the
leaderboard or the results while the final runs. The guard sits in the HTTP client, so no code
path can reach those endpoints in final mode by accident."""

import os

from arena_kit.client import ArenaClient

# Paths relative to /v1, as the client passes them (the kit's `_call` takes them without /v1).
FORBIDDEN_IN_FINAL = ("/events", "/events/stream", "/screen", "/leaderboard", "/results")
MODE_ENV = "MODE"


class ForbiddenInFinal(RuntimeError):
    """Raised when final mode is asked to read a people-only endpoint."""


def is_forbidden(path):
    p = path if path.startswith("/") else f"/{path}"
    if p.startswith("/v1/"):
        p = p[3:]
    return any(p == f or p.startswith(f + "/") for f in FORBIDDEN_IN_FINAL)


def current_mode(env=None):
    mode = (env or os.environ).get(MODE_ENV, "practice").strip().lower()
    if mode not in {"practice", "sandbox", "final"}:
        raise ValueError(f"MODE must be practice, sandbox or final, not {mode!r}")
    return mode


class GuardedClient(ArenaClient):
    """The kit's client, refusing the forbidden people-only paths while MODE=final."""

    def __init__(self, *args, mode=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.mode = mode or current_mode()

    def _call(self, method, path, body=None, params=None, raw=False):
        if self.mode == "final" and is_forbidden(path):
            raise ForbiddenInFinal(f"{path} is not read during the Live Final (MODE=final)")
        return super()._call(method, path, body, params, raw)

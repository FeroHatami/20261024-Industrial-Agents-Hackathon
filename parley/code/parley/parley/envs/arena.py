"""ArenaEnv: the hosted arena behind the Environment protocol, plus the arena CLI.

Every run writes `runs/<stamp>/<case>.jsonl`.

parley arena play <case>            one case against the arena (MODE picks the set: practice/sandbox)
parley arena practice [--cases ...] every hosted practice case, in parallel
parley arena sandbox                the sandbox cases (free, no board)
parley arena final [--waves N]      the Live Final: MODE=final, guard on, resumes after a crash
parley arena report [RUN]           scores and C figures of the runs in runs/

The only module that imports the arena kit's HTTP client and play loop (ADR-0003). Also holds the Live Final's
guard: no human input and no reading of the event feed, the screen, the leaderboard or the results in final mode."""

import argparse
import functools
import json
import logging
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from arena_kit.client import ArenaClient, ArenaError
from arena_kit.play import RemoteTable, hosted, play, play_all

from ..agents.negotiator import Negotiator
from ..core.claims import Facts
from ..runtime.events import read_events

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


PROJECT = Path(__file__).resolve().parents[2]
REPO = PROJECT.parents[1]
WORLD = REPO / "resources" / "tacto-arena-kit" / "data"
DEFAULT_FACTS = WORLD / "facts.json"
DEFAULT_DB = WORLD / "world.sqlite"
RUNS = PROJECT / "runs"
log = logging.getLogger("cockpit")


def load_env(path=PROJECT / ".env"):
    """KEY=VALUE lines from .env; real environment variables win (never committed; see .env.example)."""
    p = Path(path)
    if p.is_file():
        for line in p.read_text().splitlines():
            key, sep, value = line.partition("=")
            value = value.strip().strip("\"'")
            if sep and value and not key.strip().startswith("#"):
                os.environ.setdefault(key.strip(), value)


def make_negotiator_factory(run_dir, facts, bus=None):
    """A fresh negotiator per case: no state is shared between cases running in parallel."""

    def new():
        return Negotiator(facts, run_dir=run_dir, bus=bus, db_path=DEFAULT_DB)

    return new


def run_case(client, case_id, new_agent, deadline=None):
    """Play one case and record its result as an event in the case's file."""
    table = RemoteTable(client)
    neg = new_agent()
    result = play(table, case_id, neg, deadline)
    summary = {k: result.get(k) for k in ("deal", "supplier_id", "c_open", "c_deal", "c_best", "score") if k in result}
    try:
        replay = client.session(table.session_id).get("replay_url")
    except Exception:  # the replay link is a convenience; a missing one must not fail the case
        replay = None
    neg.log({"case_id": case_id}).emit(
        "result",
        case_id,
        f"score {summary.get('score')}, deal {summary.get('deal')}",
        **summary,
        replay_url=replay,
        session_id=table.session_id,
    )
    return result


def _run_dir(name):
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    run = RUNS / (name or stamp)
    run.mkdir(parents=True, exist_ok=True)
    return run


def _client(mode):
    return GuardedClient(mode=mode)


def cmd_play(args):
    client = _client(current_mode())
    facts = Facts.load(args.facts)
    run_dir = _run_dir(args.run)
    result = run_case(client, args.case_id, make_negotiator_factory(run_dir, facts))
    print(
        json.dumps({k: result.get(k) for k in ("deal", "supplier_id", "c_open", "c_deal", "c_best", "score")}, indent=2)
    )
    print(f"events: {run_dir / (args.case_id.split(':')[-1] + '.jsonl')}")


def cmd_practice(args):
    client = _client("practice")
    facts = Facts.load(args.facts)
    run_dir = _run_dir(args.run)
    ids = [c["case_id"] for c in hosted(client.cases("practice")) if not args.cases or c["case_id"] in args.cases]
    new_agent = make_negotiator_factory(run_dir, facts)
    out = play_all(lambda: RemoteTable(client), ids, new_agent, min(args.parallel, 10))
    for cid, res in out.items():
        print(cid, res if isinstance(res, Exception) else {k: res.get(k) for k in ("deal", "score")})
    scores = [r["score"] for r in out.values() if isinstance(r, dict) and r.get("score") is not None]
    if scores:
        print(f"mean score: {100 * statistics.mean(scores):.1f} over {len(scores)} cases; events in {run_dir}")
    if client.practice_remaining is not None:
        print(f"practice sessions left: {client.practice_remaining}")


def cmd_sandbox(args):
    client = _client("sandbox")
    facts = Facts.load(args.facts)
    run_dir = _run_dir(args.run)
    ids = [c["case_id"] for c in client.cases("sandbox")]
    out = play_all(lambda: RemoteTable(client), ids, make_negotiator_factory(run_dir, facts), 2)
    for cid, res in out.items():
        print(cid, res if isinstance(res, Exception) else {k: res.get(k) for k in ("deal", "score")})


def play_final(client, new_agent, waves=5, parallel=10, poll=5.0, run=run_case):
    """The Live Final, as the kit's `play_waves` plays it, but each case goes through `run_case`, so its
    result is recorded. Waits for each wave, plays its cases in parallel within the wave's cap, and
    returns once `waves` waves have closed and every case has finished. A restart resumes the
    running sessions (the kit's RemoteTable) and skips the cases that already ended."""
    started, closed, caps = {}, set(), {}

    def one(case, deadline):
        try:
            return run(client, case["case_id"], new_agent, deadline)
        except Exception as e:  # one broken case must not stop the others
            log.exception("%s failed", case["case_id"])
            return e

    with ThreadPoolExecutor(max_workers=parallel) as pool:
        while len(closed) < waves or not all(f.done() for f in started.values()):
            try:
                cases = client.cases("final")
            except ArenaError as e:
                if e.status != 403:  # 403: no wave has started yet
                    raise
                cases = []
            for case in cases:
                if not case.get("open"):
                    closed.add(case["wave"])
                    continue
                if case.get("seconds_left") is not None:  # each wave has its own cap; follow an extension
                    caps[case["wave"]] = time.time() + case["seconds_left"]
                if case["case_id"] not in started and case.get("seconds_left"):
                    log.warning("wave %s: starting %s", case["wave"], case["case_id"])
                    started[case["case_id"]] = pool.submit(one, case, functools.partial(caps.get, case["wave"]))
            time.sleep(poll)
    return {case_id: f.result() for case_id, f in started.items()}


def cmd_final(args):
    client = _client("final")  # MODE is forced to final: the guard refuses people-only endpoints
    facts = Facts.load(args.facts)
    run_dir = _run_dir(args.run or "final")
    _log_to_file(run_dir / "final.log")
    out = play_final(client, make_negotiator_factory(run_dir, facts), args.waves, min(args.parallel, 10))
    for cid, res in out.items():
        print(cid, res if isinstance(res, Exception) else {k: res.get(k) for k in ("deal", "score")}, flush=True)


def _log_to_file(path):
    """A file handler on the root logger: basicConfig does nothing once main() has configured logging."""
    handler = logging.FileHandler(path, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logging.getLogger().addHandler(handler)
    logging.getLogger().setLevel(logging.INFO)


def cmd_report(args):
    runs = sorted(RUNS.glob("*")) if not args.run else [RUNS / args.run]
    for run in runs:
        for f in sorted(run.glob("*.jsonl")):
            res = [e for e in read_events(f) if e["kind"] == "result"]
            if not res:
                print(f"{run.name}/{f.name}: not finished")
                continue
            d = res[-1]["data"]
            print(
                f"{run.name}/{f.name}  score {d.get('score')}  deal {d.get('deal')}  "
                f"C_open {d.get('c_open')}  C_deal {d.get('c_deal')}  C_best {d.get('c_best')}  "
                f"replay {d.get('replay_url')}"
            )


def build_parser():
    ap = argparse.ArgumentParser(prog="cockpit-engine")
    ap.add_argument("-v", "--verbose", action="store_true")
    ap.add_argument("--facts", default=str(DEFAULT_FACTS), help="facts.json of the data package")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("play")
    p.add_argument("case_id")
    p.add_argument("--run")
    pr = sub.add_parser("practice")
    pr.add_argument("--cases", nargs="*")
    pr.add_argument("--parallel", type=int, default=4)
    pr.add_argument("--run")
    sb = sub.add_parser("sandbox")
    sb.add_argument("--run")
    f = sub.add_parser("final")
    f.add_argument("--waves", type=int, default=5)
    f.add_argument("--parallel", type=int, default=10)
    f.add_argument("--run")
    rp = sub.add_parser("report")
    rp.add_argument("run", nargs="?")
    return ap


def main(argv=None):
    load_env()
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format="%(asctime)s %(message)s")
    handlers = {
        "play": cmd_play,
        "practice": cmd_practice,
        "sandbox": cmd_sandbox,
        "final": cmd_final,
        "report": cmd_report,
    }
    try:
        handlers[args.cmd](args)
    except Exception as e:  # show the arena's reason (a 403, the quota) rather than a traceback
        if isinstance(e, ArenaError):
            print(str(e), file=sys.stderr)
            return 1
        raise
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


class ArenaEnv:
    """The arena's table behind the Environment protocol (used for regression runs against the hosted arena)."""

    def __init__(self, client=None, case=None):
        self.table = RemoteTable(client or GuardedClient(), case)
        self._threads: dict[str, list[dict]] = {}

    def open(self, case_ref):
        case, self._threads = self.table.open(case_ref)
        return case, self._threads

    def send(self, thread_id, message):
        reply = self.table.send(thread_id, message)
        self._threads.setdefault(thread_id, []).extend([{**message, "from": "buyer"}, reply])
        return reply

    def attachment(self, attachment_id):
        return self.table.attachment(attachment_id)

    def close(self, thread_id, action):
        return self.table.close(thread_id, {"action": action})

    def threads(self):
        return self._threads

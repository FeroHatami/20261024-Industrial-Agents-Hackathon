"""`parley` command line. Subcommands are added milestone by milestone (cases, dossier, bench, db, serve, ...)."""

import argparse
import json
import sys

from . import __version__
from .config import CASES_DIR


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="parley", description="Parley: agentic procurement negotiation.")
    ap.add_argument("--version", action="version", version=f"parley {__version__}")
    sub = ap.add_subparsers(dest="cmd")
    cs = sub.add_parser("cases", help="list or build the negotiation cases")
    cs.add_argument("action", choices=["list", "build", "show"], nargs="?", default="list")
    cs.add_argument("ref", nargs="?", help="case id for `show`, e.g. P01")
    ds = sub.add_parser("dossier", help="print the dossier of a case, e.g. `parley dossier case:P01`")
    ds.add_argument("ref")
    ds.add_argument("--supplier", help="supplier id (default: the case's first supplier)")
    ds.add_argument("--json", action="store_true")
    bn = sub.add_parser("bench", help="negotiator vs the simulator on every built case (saved to var/bench)")
    bn.add_argument("--env", choices=["sim"], default="sim")
    bn.add_argument("--cases", help="comma-separated case ids, e.g. P01,P05 (default: all)")
    bn.add_argument("--seed", type=int, default=0)
    sv = sub.add_parser("serve", help="the API and the built cockpit on one port")
    sv.add_argument("--host", default="127.0.0.1")
    sv.add_argument("--port", type=int, default=8000)
    sv.add_argument("--reload", action="store_true", help="hot reload (development)")
    sm = sub.add_parser(
        "smoke-llm", help="one small negotiation with the real model (needs LLM_ENABLED=1 + key; <= 10 calls)"
    )
    sm.add_argument("--case", default="P19")
    sm.add_argument("--max-calls", type=int, default=10)
    db = sub.add_parser("db", help="app database: reset (empty it) or seed (register every built case)")
    db.add_argument("action", choices=["reset", "seed", "info"])
    sd = sub.add_parser("seed", help="reset the DB and pre-run the demo negotiations (P01, P05, P11, P02 held)")
    sd.add_argument("--if-empty", action="store_true", help="only seed when no case has been started yet")
    sd.add_argument("--no-bench", action="store_true")
    sub.add_parser("arena", help="play cases against the hosted arena (regression only); see `parley arena -h`")
    return ap


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "arena":
        from .envs.arena import main as arena_main

        return arena_main(argv[1:])
    ap = build_parser()
    args = ap.parse_args(argv)
    if args.cmd == "cases":
        return cmd_cases(args)
    if args.cmd == "dossier":
        return cmd_dossier(args)
    if args.cmd == "bench":
        return cmd_bench(args)
    if args.cmd == "db":
        return cmd_db(args)
    if args.cmd == "seed":
        return cmd_seed(args)
    if args.cmd == "serve":
        import uvicorn

        uvicorn.run("parley.api.app:create_app", factory=True, host=args.host, port=args.port, reload=args.reload)
        return 0
    if args.cmd == "smoke-llm":
        return cmd_smoke_llm(args)
    if not args.cmd:
        ap.print_help()
    return 0


def cmd_cases(args) -> int:
    from .knowledge.cases import all_cases, get_case, write_cases
    from .knowledge.world import World

    world = World()
    if args.action == "build":
        paths = write_cases(CASES_DIR, world)
        print(f"wrote {len(paths)} cases to {CASES_DIR}")
        return 0
    if args.action == "show":
        print(json.dumps(get_case(args.ref, world), indent=2, ensure_ascii=False))
        return 0
    cases = all_cases(world)
    print(f"{'case':10} {'type':15} {'goal':14} {'suppliers':>3}  title")
    for c in cases:
        goal = c["buyer"]["category_goal"]
        print(f"{c['case_id']:10} {c['type']:15} {goal:14} {len(c['suppliers']):>3}  {c['title']}")
    print(f"{len(cases)} cases")
    return 0


def cmd_smoke_llm(args) -> int:
    import asyncio
    import tempfile
    from pathlib import Path

    from .agents.llm import AnthropicProvider, llm_status
    from .knowledge.cases import get_case
    from .runtime.factory import make_runner
    from .runtime.store import Store

    store = Store(Path(tempfile.mkdtemp()) / "smoke.db")  # throwaway DB: usage is counted here
    provider = AnthropicProvider(store=store)
    if not provider.enabled or not llm_status(store)["enabled"]:
        print("LLM is off: set LLM_ENABLED=1 and ANTHROPIC_API_KEY (environment or code/parley/.env)")
        return 1
    complete = provider.complete

    def capped(*a, **kw):  # hard limit on real calls for the smoke run
        return complete(*a, **kw) if store.usage_total()["calls"] < args.max_calls else None

    provider.complete = capped
    runner = make_runner(store, run_root=Path(tempfile.mkdtemp()), provider=provider)
    case = get_case(args.case, runner.world)

    async def go():
        runner.create(case, level="L3")
        task = runner.start(case["case_id"])
        while not task.done():
            for a in store.approvals("pending"):
                runner.decide(a["id"], True, by="smoke")
            await asyncio.sleep(0.05)
        await task

    asyncio.run(go())
    row = store.get_case(case["case_id"])
    sources = [e["data"].get("writer") for e in store.events(case["case_id"]) if e["kind"] == "email_sent"]
    u = store.usage_total()
    print(
        f"{case['case_id']}: {row['status']}, e-mail text by {sources}; {u['calls']} real calls, ~${u['cost_usd']:.4f}"
    )
    return 0 if row["status"] == "done" else 1


def cmd_db(args) -> int:
    from .config import DB_PATH
    from .runtime.factory import make_runner, register_cases
    from .runtime.store import Store

    store = Store()
    if args.action == "reset":
        store.reset()
        print(f"reset {DB_PATH}")
    elif args.action == "seed":
        rows = register_cases(make_runner(store))
        print(f"registered {len(rows)} cases in {DB_PATH}")
    else:
        rows = store.list_cases()
        print(f"{DB_PATH}: {len(rows)} cases, {len(store.approvals('pending'))} pending approvals")
    return 0


def cmd_seed(args) -> int:
    from .runtime.seed import seed
    from .runtime.store import Store

    if args.if_empty:
        started = [r for r in Store().list_cases() if r["status"] != "ready"]
        if started:
            print(f"DB already has {len(started)} started cases; keeping it (run `make seed` to reset)")
            return 0
    seed(bench=not args.no_bench)
    return 0


def cmd_dossier(args) -> int:
    from .knowledge.cases import get_case
    from .knowledge.dossier import build_world_dossier
    from .knowledge.world import World

    world = World()
    case = get_case(args.ref, world)
    sid = args.supplier or case["suppliers"][0]
    d = build_world_dossier(world, case, sid, case["buyer"]["current_unit_price"], world.facts)
    if args.json:
        print(json.dumps(d.to_dict(), indent=2, ensure_ascii=False, default=str))
        return 0
    name = d.profile.get("name") or sid
    print(f"Dossier {case['case_id']}  {name} ({sid})  part {d.part_id}")
    print(f"tags: {', '.join(d.tags) or 'none'}")
    for line in d.evidence:
        print(f"  - {line}")
    return 0


def cmd_bench(args) -> int:
    from .runtime.bench import format_table, run_bench

    ids = [c.strip().removeprefix("case:") for c in args.cases.split(",")] if args.cases else None
    out = run_bench(case_ids=ids, seed=args.seed)
    print(format_table(out))
    print(f"saved var/bench/{out['stamp']}.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

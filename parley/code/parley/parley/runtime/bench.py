"""The simulator benchmark: the negotiator against SimEnv on every built case, next to a naive baseline.

Naive baseline: a buyer without an agent takes the cheapest opening quote at once. The table is saved to
`var/bench/<stamp>.json` and shown in the cockpit's /bench view.
"""

import json
import time
from datetime import datetime
from pathlib import Path

from ..agents.negotiator import Negotiator
from ..config import BENCH_DIR
from ..core.cost import must_haves_ok, total_cost
from ..core.guard import GuardError
from ..core.threads import live_threads, standing
from ..envs.sim import SimEnv
from ..knowledge.cases import all_cases
from ..knowledge.world import World
from .play import play


class NaiveAgent:
    """Accept the cheapest standing offer that keeps the must-haves; walk away if there is none."""

    def decide(self, case, threads):
        best = None
        for sid in live_threads(threads):
            sheet_id, terms = standing(threads[sid])
            if sheet_id and must_haves_ok(case, terms):
                c = total_cost(case, terms)
                best = min(best or (c, sid, sheet_id), (c, sid, sheet_id))
        if best is None:
            return {"supplier_id": live_threads(threads)[0], "message": {"action": {"type": "walk_away"}}}
        return {"supplier_id": best[1], "message": {"action": {"type": "accept", "term_sheet_id": best[2]}}}


def _stats(threads):
    rounds = sum(m.get("from") == "buyer" for ev in threads.values() for m in ev)
    contradicted = sum(
        r["result"] == "contradicted" for ev in threads.values() for m in ev for r in m.get("claim_results") or []
    )
    return rounds, contradicted


def run_case(world, case, seed=0):
    """One case with the negotiator and with the naive buyer, against the same seeded suppliers."""
    row = {"case": case["case_id"], "type": case["type"]}
    env = SimEnv(world, seed=seed)
    violations = 0
    t0 = time.monotonic()
    try:
        result, _, threads = play(env, case, Negotiator(world.facts))
    except GuardError:
        violations, result, threads = 1, env.result or {}, env.threads()
    rounds, contradicted = _stats(threads)
    naive_env = SimEnv(world, seed=seed)
    naive, _, _ = play(naive_env, case, NaiveAgent())
    hidden = env.reveal()
    row.update(
        personas=sorted({h["persona"] for h in hidden.values()}),
        deal=bool(result.get("deal")),
        c_open=result.get("c_open"),
        c_deal=result.get("c_deal"),
        c_alt=result.get("c_alt"),
        c_best=result.get("c_best"),
        score=round(result.get("score", 0.0), 4),
        naive_score=round(naive.get("score", 0.0), 4),
        rounds=rounds,
        guard_violations=violations,
        contradicted=contradicted,
        seconds=round(time.monotonic() - t0, 2),
    )
    return row


def run_bench(world=None, case_ids=None, seed=0, save=True):
    world = world or World()
    cases = [c for c in all_cases(world) if not case_ids or c["case_id"].split(":")[-1] in case_ids]
    rows = [run_case(world, c, seed) for c in cases]
    n = len(rows) or 1
    summary = {
        "cases": len(rows),
        "avg_score": round(sum(r["score"] for r in rows) / n, 4),
        "avg_naive_score": round(sum(r["naive_score"] for r in rows) / n, 4),
        "guard_violations": sum(r["guard_violations"] for r in rows),
        "contradicted": sum(r["contradicted"] for r in rows),
        "deals": sum(r["deal"] for r in rows),
    }
    out = {
        "stamp": datetime.now().strftime("%Y%m%d-%H%M%S"),
        "env": "sim",
        "seed": seed,
        "summary": summary,
        "rows": rows,
    }
    if save:
        BENCH_DIR.mkdir(parents=True, exist_ok=True)
        (BENCH_DIR / f"{out['stamp']}.json").write_text(json.dumps(out, indent=2))
    return out


def latest_bench(bench_dir=BENCH_DIR):
    files = sorted(Path(bench_dir).glob("*.json"))
    return json.loads(files[-1].read_text()) if files else None


def format_table(out):
    head = (
        f"{'case':9}{'persona':22}{'C_open':>13}{'C_deal':>13}{'C_best':>13}"
        f"{'score':>7}{'naive':>7}{'rnds':>5}{'grd':>4}{'contr':>6}"
    )
    lines = [head, "-" * len(head)]
    for r in out["rows"]:
        fmt = lambda v: f"{v:13,.0f}" if v is not None else f"{'-':>13}"  # noqa: E731
        persona = ",".join(r["personas"])[:21]
        lines.append(
            f"{r['case'].split(':')[-1]:9}{persona:22}{fmt(r['c_open'])}{fmt(r['c_deal'])}{fmt(r['c_best'])}"
            f"{r['score']:7.2f}{r['naive_score']:7.2f}{r['rounds']:5d}{r['guard_violations']:4d}{r['contradicted']:6d}"
        )
    s = out["summary"]
    lines.append(
        f"{s['cases']} cases, {s['deals']} deals; avg score {s['avg_score']:.3f} vs naive {s['avg_naive_score']:.3f}; "
        f"guard violations {s['guard_violations']}, contradicted claims {s['contradicted']}"
    )
    return "\n".join(lines)

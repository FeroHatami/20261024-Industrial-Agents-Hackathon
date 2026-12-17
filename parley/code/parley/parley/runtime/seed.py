"""Demo seed: a DB that is full on first open (finished negotiations, one held move, one case ready to start)."""

import asyncio
import contextlib
import shutil

from ..config import MAIL_DIR
from ..knowledge.cases import get_case
from .factory import make_runner, register_cases
from .service import AppService
from .store import Store

FINISHED = [("P01", "L3"), ("P05", "L3"), ("P11", "L3")]  # price increase, RFQ with 3 bidders, quality
ENV_KIND = "mail"  # the suppliers answer by .eml files, so var/mail/outbox fills up like a real mailbox
WAITING = ("P02", "L2")  # stops at the first held move, so the Approvals inbox is not empty


async def _run_to_end(runner, store, case_id, timeout=120):
    task = runner.start(case_id)

    async def approve():
        while not task.done():
            for a in store.approvals("pending", case_id):
                runner.decide(a["id"], True, "demo seed", by="seed")
            await asyncio.sleep(0.02)

    helper = asyncio.create_task(approve())
    try:
        await asyncio.wait_for(asyncio.shield(task), timeout)
    finally:
        helper.cancel()


async def _run_until_held(runner, store, case_id, timeout=60):
    task = runner.start(case_id)
    for _ in range(int(timeout / 0.05)):
        if store.approvals("pending", case_id) or task.done():
            break
        await asyncio.sleep(0.05)
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError, Exception):
        await task
    if store.get_case(case_id)["status"] == "running":
        store.set_case(case_id, status="waiting_approval")


async def seed_async(store=None, world=None, bench=True, log=print):
    store = store or Store()
    store.reset()
    shutil.rmtree(MAIL_DIR, ignore_errors=True)
    runner = make_runner(store, world)
    register_cases(runner)
    for ref, level in FINISHED:
        case_id = get_case(ref, runner.world)["case_id"]
        runner.create(get_case(ref, runner.world), level=level, env_kind=ENV_KIND)
        log(f"running {ref} ({level}) ...")
        await _run_to_end(runner, store, case_id)
        svc = AppService(store, runner, runner.world)
        for t in store.threads(case_id):  # finished demo chats open as read; the held case keeps its unread badges
            svc.mark_read(svc.thread_chat_id(case_id, t["supplier_id"]))
    ref, level = WAITING
    case_id = get_case(ref, runner.world)["case_id"]
    runner.create(get_case(ref, runner.world), level=level, env_kind=ENV_KIND)
    log(f"running {ref} ({level}) until it needs approval ...")
    await _run_until_held(runner, store, case_id)
    if bench:
        from .bench import run_bench

        out = await asyncio.to_thread(run_bench, runner.world)
        log(f"benchmark: avg score {out['summary']['avg_score']} vs naive {out['summary']['avg_naive_score']}")
    rows = store.list_cases()
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    log(f"seeded {len(rows)} cases: " + ", ".join(f"{n} {s}" for s, n in sorted(counts.items())))
    return rows


def seed(**kw):
    return asyncio.run(seed_async(**kw))

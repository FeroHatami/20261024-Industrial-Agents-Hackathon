"""M4: the policy envelope, the app DB and the async runner (SimEnv, DB, approvals, resume)."""

import asyncio
import json

import pytest

from parley.core import policy as policy_lib
from parley.core.domain import Policy
from parley.envs.sim import SimEnv
from parley.knowledge.cases import get_case
from parley.knowledge.world import World
from parley.runtime.events import read_events
from parley.runtime.runner import CaseRunner
from parley.runtime.store import Store


@pytest.fixture(scope="module")
def world():
    return World()


def _case(world, ref):
    return get_case(ref, world)


def _runner(world, store, tmp_path, **kw):
    def factory(kind, config):
        return SimEnv(world, seed=config.get("seed", 0))

    return CaseRunner(store, factory, world.facts, run_root=tmp_path / "runs", world=world, **kw)


async def _auto_approve(runner, store, until, seen=None):
    """Approve every pending approval until the task is done."""
    seen = seen if seen is not None else []
    while not until.done():
        for a in store.approvals("pending"):
            seen.append(a["kind"])
            runner.decide(a["id"], True, by="test")
        await asyncio.sleep(0.02)
    return seen


# -- policy -------------------------------------------------------------------------------------


def test_policy_levels(world):
    case = _case(world, "P01")
    small = {"unit_price": 1.0}  # tiny deal value
    p = lambda level: Policy(level=level)  # noqa: E731
    assert policy_lib.check(p("L0"), "counter", case).mode == "suggest"
    assert policy_lib.check(p("L1"), "counter", case).mode == "approve"
    assert policy_lib.check(p("L2"), "counter", case).mode == "auto"
    assert policy_lib.check(p("L2"), "accept", case, small).mode == "approve"
    assert policy_lib.check(p("L2"), "walk_away", case).mode == "approve"
    assert policy_lib.check(p("L3"), "accept", case, small).mode == "auto"
    assert policy_lib.check(p("L3"), "walk_away", case).mode == "auto"


def test_policy_thresholds_gate_big_deals_even_at_l3(world):
    case = _case(world, "P01")  # need x horizon is large
    big = {"unit_price": 200.0}
    v = policy_lib.check(Policy(level="L3"), "accept", case, big)
    assert v.mode == "approve" and v.approver in ("head of purchasing", "managing director")
    huge = {"unit_price": 1e6}
    assert policy_lib.check(Policy(level="L3"), "accept", case, huge).approver == "managing director"


# -- store --------------------------------------------------------------------------------------


def test_store_roundtrip(tmp_path):
    st = Store(tmp_path / "t.db")
    case = {"case_id": "case:X1", "title": "X", "type": "rfq", "suppliers": ["sup:1"]}
    st.save_case(case, level="L3")
    assert st.get_case("case:X1")["status"] == "ready"
    assert st.get_policy("case:X1").level == "L3" and st.get_policy("other").level == "L2"
    st.add_message(
        "case:X1", "sup:1", {"from": "Acme", "body": "hi", "attachments": [{"attachment_id": "a1", "text": "t"}]}
    )
    st.add_message("case:X1", "sup:1", {"from": "buyer", "body": "yo", "refs": ["ctr:1"]})
    assert [m["direction"] for m in st.messages("case:X1")] == ["in", "out"]
    assert st.attachment("a1")["text"] == "t"
    aid = st.add_approval("case:X1", "sup:1", "accept", {"a": 1}, "why")
    assert st.decide_approval(aid, "approved") and not st.decide_approval(aid, "rejected")
    st.add_event("note", "case:X1", "hello", {"supplier": "sup:1"})
    assert st.events("case:X1")[0]["thread_id"] == "sup:1"
    st.add_usage("m", 10, 5, 0.01, "test")
    assert st.usage_total()["calls"] == 1
    st.reset()
    assert st.list_cases() == []


# -- runner -------------------------------------------------------------------------------------


def test_l3_runs_without_approvals_and_persists_everything(world, tmp_path):
    store = Store(tmp_path / "a.db")
    runner = _runner(world, store, tmp_path)
    case = _case(world, "P19")  # a small deal: L3 closes it inside the envelope

    async def go():
        runner.create(case, level="L3")
        runner.start(case["case_id"])
        await runner.wait(case["case_id"])

    asyncio.run(go())
    row = store.get_case(case["case_id"])
    assert row["status"] == "done" and row["result"]["deal"]
    assert store.approvals() == []
    msgs = store.messages(case["case_id"])
    assert any(m["direction"] == "out" for m in msgs) and any(m["direction"] == "in" for m in msgs)
    kinds = {e["kind"] for e in store.events(case["case_id"])}
    assert {"case_opened", "email_sent", "reply_received", "accept", "result", "status"} <= kinds
    jsonl = next((tmp_path / "runs").glob("*/*.jsonl"))
    assert len(read_events(jsonl)) == len(store.events(case["case_id"]))  # DB and JSONL agree
    assert store.memory(case["suppliers"][0])[0]["outcome"] == "deal"
    assert store.parties()[case["suppliers"][0]]["name"]


def test_l2_holds_accept_for_approval(world, tmp_path):
    store = Store(tmp_path / "b.db")
    runner = _runner(world, store, tmp_path)
    case = _case(world, "P01")

    async def go():
        runner.create(case, level="L2")
        task = runner.start(case["case_id"])
        seen = await _auto_approve(runner, store, task)
        await runner.wait(case["case_id"])
        return seen

    seen = asyncio.run(go())
    assert "accept" in seen and "send" not in seen
    assert store.get_case(case["case_id"])["status"] == "done"
    assert [a["status"] for a in store.approvals()] == ["approved"]
    assert any(e["kind"] == "approval_requested" for e in store.events(case["case_id"]))


def test_l1_approves_every_send(world, tmp_path):
    store = Store(tmp_path / "c.db")
    runner = _runner(world, store, tmp_path)
    case = _case(world, "P11")

    async def go():
        runner.create(case, level="L1")
        task = runner.start(case["case_id"])
        seen = await _auto_approve(runner, store, task)
        await runner.wait(case["case_id"])
        return seen

    seen = asyncio.run(go())
    sends = sum(m["direction"] == "out" for m in store.messages(case["case_id"]))
    assert seen.count("send") == sends > 0 and seen[-1] == "accept"


def test_reject_pauses_and_resume_redecides(world, tmp_path):
    store = Store(tmp_path / "d.db")
    runner = _runner(world, store, tmp_path)
    case = _case(world, "P11")

    async def go():
        runner.create(case, level="L2")
        task = runner.start(case["case_id"])
        while not store.approvals("pending"):
            await asyncio.sleep(0.02)
        runner.decide(store.approvals("pending")[0]["id"], False, "too expensive")
        await task
        assert store.get_case(case["case_id"])["status"] == "paused"
        task = runner.resume(case["case_id"])
        await _auto_approve(runner, store, task)

    asyncio.run(go())
    assert store.get_case(case["case_id"])["status"] == "done"
    assert [a["status"] for a in store.approvals()] == ["rejected", "approved"]


def test_l0_only_suggests(world, tmp_path):
    store = Store(tmp_path / "e.db")
    runner = _runner(world, store, tmp_path)
    case = _case(world, "P11")

    async def go():
        runner.create(case, level="L0")
        runner.start(case["case_id"])
        await runner.wait(case["case_id"])

    asyncio.run(go())
    assert store.get_case(case["case_id"])["status"] == "suggest_only"
    assert [a["status"] for a in store.approvals()] == ["suggested"]
    assert not any(m["direction"] == "out" for m in store.messages(case["case_id"]))
    with pytest.raises(ValueError):
        runner.decide(store.approvals()[0]["id"], True)


def test_kill_stops_the_case(world, tmp_path):
    store = Store(tmp_path / "f.db")
    runner = _runner(world, store, tmp_path)
    case = _case(world, "P01")

    async def go():
        runner.create(case, level="L2")
        task = runner.start(case["case_id"])
        while not store.approvals("pending"):
            await asyncio.sleep(0.02)
        runner.kill(case["case_id"])
        await asyncio.wait_for(task, 5)

    asyncio.run(go())
    assert store.get_case(case["case_id"])["status"] == "killed" and not store.get_case(case["case_id"])["result"]


def test_restart_mid_case_resumes(world, tmp_path):
    db = tmp_path / "g.db"
    case = _case(world, "P11")
    store = Store(db)
    runner = _runner(world, store, tmp_path)

    async def first():
        runner.create(case, level="L1")  # held at the first send
        runner.start(case["case_id"])
        while not store.approvals("pending"):
            await asyncio.sleep(0.02)
        runner.decide(store.approvals("pending")[0]["id"], True)
        while len(store.approvals()) < 2:  # the second send is now held
            await asyncio.sleep(0.02)
        # "crash": drop the task without finishing the case
        runner._ctl[case["case_id"]].task.cancel()

    async def crash():
        try:
            await first()
        finally:
            await asyncio.sleep(0.1)

    asyncio.run(crash())
    before = len(store.messages(case["case_id"]))
    assert store.get_case(case["case_id"])["status"] == "waiting_approval"

    store2 = Store(db)  # a new process: new store, new runner, same file
    runner2 = _runner(world, store2, tmp_path)

    async def second():
        tasks = runner2.resume_open()
        assert len(tasks) == 1
        await _auto_approve(runner2, store2, tasks[0])

    asyncio.run(second())
    row = store2.get_case(case["case_id"])
    assert row["status"] == "done" and row["result"]["deal"]
    msgs = store2.messages(case["case_id"])
    assert len(msgs) > before
    # no duplicated messages from the replay: our sends are each stored once, in order
    out_bodies = [m["body"] for m in msgs if m["direction"] == "out"]
    assert len(out_bodies) == len(set(out_bodies))
    assert json.dumps(row["result"], default=str)


def test_cli_db_seed(tmp_path, monkeypatch, capsys):
    import parley.runtime.store as store_mod
    from parley.cli import main

    monkeypatch.setattr(store_mod, "DB_PATH", tmp_path / "cli.db")
    assert main(["db", "seed"]) == 0
    assert "registered 22 cases" in capsys.readouterr().out
    assert main(["db", "reset"]) == 0
    assert main(["db", "info"]) == 0
    assert "0 cases" in capsys.readouterr().out

import pytest

from parley.knowledge.world import World
from parley.runtime.seed import seed
from parley.runtime.store import Store


@pytest.fixture(scope="module")
def world():
    return World()


def test_seed_fills_the_demo_db(world, tmp_path, monkeypatch):
    monkeypatch.setattr("parley.runtime.runner.RUNS_DIR", tmp_path / "runs")
    store = Store(tmp_path / "seed.db")
    lines = []
    rows = seed(store=store, world=world, bench=False, log=lines.append)
    status = {r["case_id"].split(":")[-1]: r["status"] for r in rows}
    assert [status[c] for c in ("P01", "P05", "P11")] == ["done"] * 3
    assert status["P02"] == "waiting_approval" and store.approvals("pending", "case:P02")
    assert sum(s == "ready" for s in status.values()) >= 10
    assert len(store.messages("case:P05")) > 6  # an RFQ with several bidders

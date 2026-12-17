"""The negotiator against arena-sim (the kit's simulator, in-process): the kit's own `play` loop drives it."""

import pytest
from arena_kit.client import ArenaClient
from arena_kit.play import RemoteTable, play

from engine.events import read_events
from engine.negotiator import Negotiator


@pytest.mark.parametrize("case_id", ["case:S01", "case:S02", "case:S03"])
def test_negotiator_plays_a_sim_case_to_the_end(sim, facts, tmp_path, case_id):
    url, _state, _clock = sim
    key = ArenaClient(url).register("Cockpit Test", "sim")["api_key"]
    client = ArenaClient(url, key)
    neg = Negotiator(facts, run_dir=tmp_path)
    result = play(RemoteTable(client), case_id, neg)
    assert result.get("score") is not None  # the case ended, with a score

    events = read_events(tmp_path / f"{case_id.split(':')[-1]}.jsonl")
    kinds = [e["kind"] for e in events]
    assert kinds[0] == "case_opened"
    assert "candidates" in kinds and ("accept" in kinds or "walk_away" in kinds)
    assert all(e["why"] for e in events)  # every event has its one-line why
    for e in events:
        if e["kind"] == "claim_results":
            assert all(r["result"] != "contradicted" for r in e["data"]["results"]), e

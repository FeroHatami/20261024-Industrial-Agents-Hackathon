import httpx
import pytest
from arena_kit.client import ArenaClient

from engine.guard import ForbiddenInFinal, GuardedClient, current_mode, is_forbidden


@pytest.mark.parametrize(
    "path",
    ["/events", "/v1/events", "/events/stream", "/screen", "/v1/screen", "/leaderboard", "/results", "/results/Team A"],
)
def test_people_only_paths_are_forbidden(path):
    assert is_forbidden(path)


@pytest.mark.parametrize("path", ["/cases", "/sessions/s1/threads/sup:1/messages", "/me", "/data", "/leaderboards-x"])
def test_agent_paths_are_allowed(path):
    assert not is_forbidden(path)


def _recording_client(mode):
    calls = []

    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(200, json={"ok": True})

    client = GuardedClient("http://arena.test", "key", mode=mode, transport=httpx.MockTransport(handler))
    return client, calls


def test_final_mode_refuses_leaderboard_before_any_request():
    client, calls = _recording_client("final")
    with pytest.raises(ForbiddenInFinal):
        client.leaderboard("final")
    with pytest.raises(ForbiddenInFinal):
        client._call("GET", "/results")
    assert calls == []  # the guard raised before the HTTP layer was touched


def test_final_mode_still_plays_and_reads_cases():
    client, calls = _recording_client("final")
    assert client.cases("final") == {"ok": True}
    assert calls == ["/v1/cases"]


def test_practice_mode_may_read_the_board():
    client, calls = _recording_client("practice")
    client.leaderboard("practice")
    assert calls == ["/v1/leaderboard"]


def test_mode_defaults_and_rejects_unknown(monkeypatch):
    monkeypatch.delenv("MODE", raising=False)
    assert current_mode() == "practice"
    assert current_mode({"MODE": "FINAL"}) == "final"
    with pytest.raises(ValueError):
        current_mode({"MODE": "live"})


def test_guard_is_a_subclass_of_the_kit_client():
    assert issubclass(GuardedClient, ArenaClient)

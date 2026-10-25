"""M7: every API route through FastAPI's TestClient, plus the SSE stream while a sim case runs."""

import json
import time

import pytest
from fastapi.testclient import TestClient

from parley.api.app import create_app
from parley.knowledge.world import World
from parley.runtime.factory import make_runner
from parley.runtime.store import Store


@pytest.fixture(scope="module")
def world():
    return World()


def _client(world, tmp_path, **kw):
    store = Store(tmp_path / "api.db")
    runner = make_runner(store, world, run_root=tmp_path / "runs")
    return TestClient(create_app(store, runner, world, serve_web=False, **kw))


def _wait(client, case_id, status="done", approve=True, timeout=30):
    t0 = time.time()
    while time.time() - t0 < timeout:
        row = client.get(f"/api/cases/{case_id}").json()
        if row["status"] == status:
            return row
        if approve:
            for a in client.get("/api/approvals").json():
                client.post(f"/api/approvals/{a['id']}", json={"decision": "approve"})
        time.sleep(0.05)
    raise AssertionError(f"{case_id} did not reach {status}")


def test_routes_cover_a_full_case(world, tmp_path):
    with _client(world, tmp_path) as c:
        assert c.get("/api/health").json()["ok"]
        cases = c.get("/api/cases").json()
        assert len(cases) >= 22 and all(r["status"] == "ready" for r in cases)
        assert c.get("/api/chats").json()["threads"] == []  # nothing started yet

        # start P11 at L2: the accept waits for approval
        r = c.post("/api/cases", json={"case_ref": "P11", "level": "L2"})
        assert r.status_code == 200 and r.json()["case_id"] == "case:P11"
        _wait(c, "case:P11", "waiting_approval", approve=False)
        approval = c.get("/api/approvals").json()[0]
        assert approval["kind"] == "accept" and approval["case_title"]
        chats = c.get("/api/chats").json()
        thread = chats["threads"][0]
        assert thread["status"] == "waiting_approval" and thread["supplier_name"] and thread["type_label"] == "Quality"
        assert chats["approvals"] == 1 and thread["unread"] > 0 and chats["copilot"]["chat_id"] == "copilot"

        # the timeline: e-mails with term-sheet cards, claim chips, reasoning bubbles and the approval card
        tl = c.get(f"/api/chats/{thread['chat_id']}/messages").json()
        kinds = {i["type"] for i in tl}
        assert {"email", "reasoning", "approval", "system"} <= kinds
        emails = [i for i in tl if i["type"] == "email"]
        assert emails[0]["direction"] == "in" and emails[0]["term_sheets"][0]["c"] > 0
        assert (
            emails[0]["term_sheets"][0]["breakdown"]["price"] > 0 and emails[0]["attachments"][0]["name"] == "quote.md"
        )
        out = [e for e in emails if e["direction"] == "out"]
        assert out and out[0]["claims"] and {cl["result"] for cl in out[0]["claims"]} <= {"verified", None}
        assert [i["ts"] for i in tl] == sorted(i["ts"] for i in tl)
        assert c.get(f"/api/chats/{thread['chat_id']}/messages", params={"mark_read": True}).status_code == 200
        assert c.get("/api/chats").json()["threads"][0]["unread"] == 0

        # approve through the API: the case closes
        assert (
            c.post(f"/api/approvals/{approval['id']}", json={"decision": "approve", "note": "ok"}).json()["status"]
            == "approved"
        )
        done = _wait(c, "case:P11")
        assert done["result"]["deal"] and done["figures"]["saved_eur"] > 0 and done["dossier"]["tags"] is not None
        assert c.post(f"/api/approvals/{approval['id']}", json={"decision": "approve"}).status_code == 409

        # the rest of the read routes
        assert c.get("/api/cases/P11/dossier").json()["evidence"]
        assert c.get("/api/cases/P11/events").json()
        runs = c.get("/api/runs").json()
        assert runs and c.get(f"/api/runs/{runs[0]['run_id']}").json()["P11"]
        assert c.get("/api/suppliers/70140/memory").json()[0]["outcome"] == "deal"
        att = c.get("/api/attachments/" + emails[0]["attachments"][0]["id"])
        assert (
            att.json()["text"].startswith("Quote")
            and c.get(f"/api/attachments/{att.json()['attachment_id']}?raw=true").status_code == 200
        )
        assert c.get("/api/attachments/nope").status_code == 404
        assert c.get("/api/cases/nope").status_code == 404
        agent = c.get("/api/chats/agent--analyst/messages", params={"case_id": "P11"}).json()
        assert agent and agent[0]["agent"] == "Analyst"
        assert c.get("/api/bench/latest").status_code == 200

        # controls: pause/resume/kill on a second case, instruction, settings
        c.post("/api/cases", json={"case_ref": "P19", "level": "L1"})
        _wait(c, "case:P19", "waiting_approval", approve=False)
        assert c.post("/api/cases/P19/pause").status_code == 200
        t19 = next(t for t in c.get("/api/chats").json()["threads"] if t["case_id"] == "case:P19")
        r = c.post(f"/api/chats/{t19['chat_id']}/instruction", json={"text": "stay firm on payment"})
        assert r.status_code == 200
        assert any("stay firm" in e["why"] for e in c.get("/api/cases/P19/events").json())
        assert c.post("/api/chats/copilot/instruction", json={"text": "x"}).status_code == 422
        assert c.post("/api/cases/P19/kill").status_code == 200
        assert c.get("/api/cases/P19").json()["status"] == "killed"
        s = c.get("/api/settings").json()
        assert s["autonomy"] == "L2" and s["llm"]["enabled"] is False and s["mail"]["transport"] == "local"
        assert c.put("/api/settings", json={"autonomy": "L3"}).json()["autonomy"] == "L3"
        assert c.put("/api/settings", json={"autonomy": "L9"}).status_code == 422

        # the Copilot answers from the event log
        r = c.post("/api/copilot", json={"text": "why did you offer that?", "case_id": "case:P11"}).json()
        assert r["intent"] == "explain" and "EUR" in r["reply"]
        assert [m["type"] for m in c.get("/api/chats/copilot/messages").json()] == ["user", "assistant"]


def test_paste_email_starts_a_case(world, tmp_path):
    with _client(world, tmp_path) as c:
        letter = world.trigger_text(world.document("doc:20260911-70110-P01"))
        assert c.post("/api/cases", json={"email": letter, "level": "L3"}).json()["case_id"] == "case:P01"
        assert c.post("/api/cases", json={"email": "hello hello hello hello hello"}).status_code == 422
        assert c.post("/api/cases", json={}).status_code == 422
        _wait(c, "case:P01")


def test_read_only_mode_blocks_every_write(world, tmp_path):
    with _client(world, tmp_path, read_only=True) as c:
        assert c.get("/api/cases").status_code == 200 and c.get("/api/health").json()["read_only"]
        assert c.post("/api/cases", json={"case_ref": "P11"}).status_code == 403
        assert c.put("/api/settings", json={"autonomy": "L3"}).status_code == 403
        assert c.post("/api/cases/P11/start").status_code == 403
        assert c.post("/api/copilot", json={"text": "start P11"}).status_code == 403
        assert all(r["status"] == "ready" for r in c.get("/api/cases").json())


def test_sse_streams_events_while_a_case_runs(world, tmp_path):
    with _client(world, tmp_path) as c:
        c.post("/api/cases", json={"case_ref": "P19", "level": "L3"})
        seen = []
        with c.stream("GET", "/api/stream") as r:
            assert r.headers["content-type"].startswith("text/event-stream")
            for line in r.iter_lines():
                if line.startswith("data: "):
                    seen.append(json.loads(line[6:]))
                    if seen[-1]["kind"] == "result":
                        break
        kinds = [e["kind"] for e in seen]
        assert "email_sent" in kinds and kinds[-1] == "result" and all(e["case_id"] == "case:P19" for e in seen)


def test_run_replay_is_json_safe_for_rfq_with_impossible_costs(world, tmp_path):
    """An RFQ event can carry an infinite cost; the replay endpoint must still return valid JSON."""
    with _client(world, tmp_path) as c:
        c.post("/api/cases", json={"case_ref": "P05", "level": "L2"})
        _wait(c, "case:P05", "waiting_approval", approve=False)
        run_id = c.get("/api/runs").json()[0]["run_id"]
        r = c.get(f"/api/runs/{run_id}")
        assert r.status_code == 200 and r.json()["P05"]


def test_chat_preview_skips_greetings_and_signatures():
    from parley.runtime.service import _preview

    msg = {
        "body": "Guten Tag,\n\nThis is our final offer: price EUR 138.01 per unit.\n\nViele Grüße\nSales",
        "subject": "Re: x",
    }
    assert _preview(msg).startswith("This is our final offer")


def test_figures_carry_a_breakdown_of_the_standing_offer(world, tmp_path):
    with _client(world, tmp_path) as c:
        c.post("/api/cases", json={"case_ref": "P11", "level": "L2"})
        _wait(c, "case:P11", "waiting_approval", approve=False)
        f = c.get("/api/cases/P11").json()["figures"]
        assert f["breakdown"] and f["breakdown"]["price"] > 0


def test_dossier_carries_memory_of_earlier_cases(world, tmp_path):
    store = Store(tmp_path / "mem.db")
    runner = make_runner(store, world, run_root=tmp_path / "runs")
    with TestClient(create_app(store, runner, world, serve_web=False)) as c:
        c.post("/api/cases", json={"case_ref": "P11", "level": "L2"})
        _wait(c, "case:P11", "waiting_approval", approve=False)
        d = c.get("/api/cases/P11/dossier").json()
        sid = d["supplier_id"]
        assert d["memory"] == []
        store.add_memory(sid, "case:OLD", "deal", "Earlier renewal: deal, C EUR 1.00, score 0.90")
        d = c.get("/api/cases/P11/dossier").json()
        assert d["memory"][0]["case_id"] == "case:OLD"
        assert any(e.startswith("last case with this supplier (case:OLD)") for e in d["evidence"])

"""The FastAPI app (ADR-0005/0007): the server owns the runner, the cockpit only looks and asks.

Every state change goes through `AppService`; read-only mode and the autonomy policy are enforced there, so the UI
cannot bypass the runner. In production mode the built web app is served from `code/web/dist` at `/`.
"""

import asyncio
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response, StreamingResponse
from pydantic import BaseModel

from .. import __version__
from ..agents.copilot import Copilot
from ..agents.llm import get_provider, llm_status
from ..config import WEB_DIST, env_flag, load_env
from ..envs.mail import transport_status
from ..knowledge.intake import IntakeError
from ..runtime.events import Bus
from ..runtime.factory import make_runner, register_cases
from ..runtime.service import AppService, ReadOnlyError
from ..runtime.store import Store
from .sse import Broadcaster


class NewCase(BaseModel):
    case_ref: str | None = None  # a built case id: P01, case:P05, S01
    email: str | None = None  # a pasted supplier e-mail
    level: str | None = None
    env_kind: str = "mail"
    seed: int = 0
    start: bool = True


class Instruction(BaseModel):
    text: str


class CopilotIn(BaseModel):
    text: str
    case_id: str | None = None
    thread_id: str | None = None


class Decision(BaseModel):
    decision: str  # approve | reject
    note: str = ""


class SettingsIn(BaseModel):
    autonomy: str | None = None
    llm_enabled: bool | None = None


def create_app(store=None, runner=None, world=None, *, read_only=None, serve_web=True, seed_cases=True):
    load_env()
    read_only = env_flag("PARLEY_READ_ONLY") if read_only is None else read_only

    @asynccontextmanager
    async def lifespan(app):
        st = store or Store()
        bus = Bus()
        provider = get_provider(st)
        delay = float(os.environ.get("SIM_DEMO_DELAY_S", "0") or 0)
        rn = runner or make_runner(st, world, bus=bus, step_delay=delay, provider=provider)
        app.state.service = AppService(rn.store, rn, rn.world, read_only=read_only)
        app.state.copilot = Copilot(app.state.service, rn.provider)
        app.state.broadcaster = Broadcaster(rn.bus, asyncio.get_running_loop())
        app.state.copilot_log = []
        if seed_cases:
            register_cases(rn)
        rn.resume_open()
        yield
        for c in list(rn._ctl.values()):
            if c.task and not c.task.done():
                c.task.cancel()

    app = FastAPI(title="Parley", version=__version__, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def svc():
        return app.state.service

    @app.exception_handler(ReadOnlyError)
    async def _ro(_, e):
        return Response(status_code=403, content=str(e))

    @app.exception_handler(KeyError)
    async def _nf(_, e):
        return Response(status_code=404, content=f"not found: {e}")

    @app.exception_handler(IntakeError)
    async def _intake(_, e):
        return Response(status_code=422, content=str(e))

    @app.exception_handler(ValueError)
    async def _bad(_, e):
        return Response(status_code=409, content=str(e))

    @app.exception_handler(PermissionError)
    async def _perm(_, e):
        return Response(status_code=403, content=str(e))

    # -- basics -----------------------------------------------------------------------------------

    @app.get("/api/health")
    def health():
        return {"ok": True, "version": __version__, "time": time.time(), "read_only": svc().read_only}

    # -- cases ------------------------------------------------------------------------------------

    @app.get("/api/cases")
    def cases():
        return svc().cases()

    @app.post("/api/cases")
    async def new_case(body: NewCase):
        if body.email or body.case_ref:
            pass
        else:
            raise HTTPException(422, "give case_ref or email")
        if not body.start:
            raise HTTPException(422, "creating without starting is not supported: use case_ref with start=true")
        case_id = svc().start_case(
            body.case_ref, email=body.email, level=body.level, env_kind=body.env_kind, seed=body.seed
        )
        return {"case_id": case_id}

    @app.get("/api/cases/{case_id}")
    def case(case_id: str):
        cid = _cid(case_id)
        out = svc().case(cid)
        out["figures"] = svc().figures(cid)
        out["dossier"] = svc().dossier(cid)
        return svc().dump(out)

    @app.get("/api/cases/{case_id}/dossier")
    def dossier(case_id: str, supplier: str | None = None):
        return svc().dump(svc().dossier(_cid(case_id), supplier))

    @app.get("/api/cases/{case_id}/events")
    def events(case_id: str, after: int = 0):
        return svc().events(_cid(case_id), after)

    for action in ("start", "pause", "resume", "kill"):

        def _make(action):
            async def handler(case_id: str):
                cid = _cid(case_id)
                svc().case(cid)  # 404 for an unknown case
                if action == "start":
                    svc()._write()
                    svc().runner.start(cid)
                else:
                    getattr(svc(), action)(cid)
                return {"case_id": cid, "ok": True}

            return handler

        app.post(f"/api/cases/{{case_id}}/{action}")(_make(action))

    @app.get("/api/suppliers/{supplier_id}/memory")
    def memory(supplier_id: str):
        return svc().memory(_sid(supplier_id))

    # -- chats ------------------------------------------------------------------------------------

    @app.get("/api/chats")
    def chats():
        return svc().chats()

    @app.get("/api/chats/{chat_id}/messages")
    def chat_messages(chat_id: str, case_id: str | None = None, mark_read: bool = False):
        if chat_id == "copilot":
            return app.state.copilot_log
        out = svc().chat_messages(chat_id, _cid(case_id) if case_id else None)
        if mark_read:
            svc().mark_read(chat_id)
        return svc().dump(out)

    @app.post("/api/chats/{chat_id}/read")
    def read(chat_id: str):
        svc().mark_read(chat_id)
        return {"ok": True}

    @app.post("/api/chats/{chat_id}/instruction")
    async def instruction(chat_id: str, body: Instruction):
        kind, case_id, sid = svc().parse_chat_id(chat_id)
        if kind != "thread":
            raise HTTPException(422, "notes go to a negotiation thread")
        svc().instruct(case_id, sid, body.text)
        return {"ok": True}

    @app.get("/api/stream")
    async def stream():
        return StreamingResponse(
            app.state.broadcaster.stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.post("/api/copilot")
    async def copilot(body: CopilotIn):
        log = app.state.copilot_log
        log.append({"type": "user", "key": f"u{len(log)}", "text": body.text, "ts": time.time()})
        reply = await app.state.copilot.chat(body.text, {"case_id": body.case_id, "thread_id": body.thread_id})
        log.append(
            {
                "type": "assistant",
                "key": f"a{len(log)}",
                "text": reply["reply"],
                "intent": reply["intent"],
                "actions": reply["actions"],
                "ts": time.time(),
            }
        )
        return reply

    # -- approvals, runs, bench, settings, attachments ---------------------------------------------

    @app.get("/api/approvals")
    def approvals(status: str | None = "pending"):
        rows = svc().store.approvals(status if status != "all" else None)
        titles = {c["case_id"]: c["title"] for c in svc().store.list_cases()}
        for r in rows:
            r["case_title"] = titles.get(r["case_id"])
        return svc().dump(rows)

    @app.post("/api/approvals/{approval_id}")
    async def decide(approval_id: int, body: Decision):
        if body.decision not in ("approve", "reject"):
            raise HTTPException(422, "decision is approve or reject")
        fn = svc().approve if body.decision == "approve" else svc().reject
        return svc().dump(fn(approval_id, body.note))

    @app.get("/api/runs")
    def runs():
        return svc().runs()

    @app.get("/api/runs/{run_id}")
    def run(run_id: str):
        return svc().run(run_id)

    @app.get("/api/bench/latest")
    def bench():
        return svc().bench() or {}

    @app.post("/api/bench/run")
    async def bench_run():
        return await svc().run_bench()

    @app.get("/api/settings")
    def get_settings():
        return _settings()

    @app.put("/api/settings")
    def put_settings(body: SettingsIn):
        if body.autonomy:
            svc()._write()
            if body.autonomy not in ("L0", "L1", "L2", "L3"):
                raise HTTPException(422, "autonomy is L0..L3")
            svc().set_level(body.autonomy)
        if body.llm_enabled is not None:
            svc()._write()
            os.environ["LLM_ENABLED"] = "1" if body.llm_enabled else "0"
            provider = get_provider(svc().store)
            svc().runner.provider = provider
            app.state.copilot.provider = provider
        return _settings()

    def _settings():
        return {
            "autonomy": svc().store.get_policy().level,
            "policy": svc().store.get_policy().model_dump(),
            "llm": llm_status(svc().store),
            "mail": transport_status(),
            "read_only": svc().read_only,
            "demo_delay_s": svc().runner.step_delay,
        }

    @app.get("/api/attachments/{attachment_id:path}")
    def attachment(attachment_id: str, raw: bool = Query(False)):
        a = svc().store.attachment(attachment_id)
        if a is None:
            raise HTTPException(404, "no such attachment")
        if raw:
            return Response(
                a["text"].encode(),
                media_type="text/markdown",
                headers={"Content-Disposition": f'inline; filename="{a["name"]}"'},
            )
        return a

    # -- the built web app ------------------------------------------------------------------------

    if serve_web and (Path(WEB_DIST) / "index.html").is_file():
        dist = Path(WEB_DIST)

        @app.get("/{path:path}")
        def spa(path: str):
            target = (dist / path).resolve()
            if path and target.is_file() and dist.resolve() in target.parents:
                return FileResponse(target)
            return FileResponse(dist / "index.html")

    return app


def _cid(x):
    return x if x.startswith("case:") else f"case:{x}"


def _sid(x):
    return x if x.startswith("sup:") else f"sup:{x}"

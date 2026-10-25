"""The app database (ADR-0005): SQLite via SQLAlchemy 2.0 at `var/parley.db`.

Tables: cases, parties, threads, messages, attachments, events, approvals, policies, supplier_memory, llm_usage.
Every method opens its own short session, so the store is safe to share between the runner's worker threads
and the API.
"""

import json
import time
from contextlib import contextmanager
from datetime import UTC, datetime

from sqlalchemy import JSON, Float, ForeignKey, Integer, String, Text, create_engine, event, func, select, update
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from ..config import DB_PATH
from ..core.domain import Policy


def _now():
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class CaseRow(Base):
    __tablename__ = "cases"
    case_id: Mapped[str] = mapped_column(String, primary_key=True)
    title: Mapped[str] = mapped_column(String, default="")
    type: Mapped[str] = mapped_column(String, default="")
    status: Mapped[str] = mapped_column(String, default="ready")  # ready running waiting_approval paused done killed
    case_file: Mapped[dict] = mapped_column(JSON, default=dict)
    env_kind: Mapped[str] = mapped_column(String, default="sim")
    env_config: Mapped[dict] = mapped_column(JSON, default=dict)  # seed, personas: enough to rebuild the env
    run_id: Mapped[str | None] = mapped_column(String, nullable=True)
    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(default=_now)
    updated_at: Mapped[datetime] = mapped_column(default=_now)


class PartyRow(Base):
    __tablename__ = "parties"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, default="")
    role: Mapped[str] = mapped_column(String, default="supplier")
    country: Mapped[str | None] = mapped_column(String, nullable=True)


class ThreadRow(Base):
    __tablename__ = "threads"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_id: Mapped[str] = mapped_column(ForeignKey("cases.case_id"), index=True)
    thread_id: Mapped[str] = mapped_column(String)  # the environment's thread id (the supplier id)
    supplier_id: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="open")
    standing_c: Mapped[float | None] = mapped_column(Float, nullable=True)


class MessageRow(Base):
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_id: Mapped[str] = mapped_column(String, index=True)
    thread_id: Mapped[str] = mapped_column(String, index=True)
    direction: Mapped[str] = mapped_column(String)  # in | out
    sender: Mapped[str] = mapped_column(String, default="")
    subject: Mapped[str | None] = mapped_column(String, nullable=True)
    body: Mapped[str] = mapped_column(Text, default="")
    term_sheets: Mapped[list] = mapped_column(JSON, default=list)
    refs: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str | None] = mapped_column(String, nullable=True)
    claim_results: Mapped[list] = mapped_column(JSON, default=list)
    message_id: Mapped[str | None] = mapped_column(String, nullable=True)
    in_reply_to: Mapped[str | None] = mapped_column(String, nullable=True)
    raw: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(default=_now)


class AttachmentRow(Base):
    __tablename__ = "attachments"
    attachment_id: Mapped[str] = mapped_column(String, primary_key=True)
    case_id: Mapped[str] = mapped_column(String, index=True)
    thread_id: Mapped[str] = mapped_column(String)
    message_id: Mapped[str | None] = mapped_column(String, nullable=True)
    name: Mapped[str] = mapped_column(String, default="")
    type: Mapped[str] = mapped_column(String, default="")
    text: Mapped[str] = mapped_column(Text, default="")


class EventRow(Base):
    __tablename__ = "events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String)
    case_id: Mapped[str] = mapped_column(String, index=True)
    thread_id: Mapped[str | None] = mapped_column(String, nullable=True)
    why: Mapped[str] = mapped_column(Text, default="")
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    ts: Mapped[float] = mapped_column(Float, default=time.time)


class ApprovalRow(Base):
    __tablename__ = "approvals"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_id: Mapped[str] = mapped_column(String, index=True)
    thread_id: Mapped[str | None] = mapped_column(String, nullable=True)
    kind: Mapped[str] = mapped_column(String)  # send | accept | walk
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    reason: Mapped[str] = mapped_column(Text, default="")
    approver: Mapped[str] = mapped_column(String, default="buyer")
    status: Mapped[str] = mapped_column(String, default="pending")  # pending approved rejected suggested
    note: Mapped[str] = mapped_column(Text, default="")
    decided_by: Mapped[str | None] = mapped_column(String, nullable=True)
    ts: Mapped[float] = mapped_column(Float, default=time.time)
    decided_ts: Mapped[float | None] = mapped_column(Float, nullable=True)


class PolicyRow(Base):
    __tablename__ = "policies"
    case_id: Mapped[str] = mapped_column(String, primary_key=True)  # "*" is the default policy
    level: Mapped[str] = mapped_column(String, default="L2")
    limits: Mapped[dict] = mapped_column(JSON, default=dict)


class SupplierMemoryRow(Base):
    __tablename__ = "supplier_memory"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    supplier_id: Mapped[str] = mapped_column(String, index=True)
    case_id: Mapped[str] = mapped_column(String)
    outcome: Mapped[str] = mapped_column(String)
    summary: Mapped[str] = mapped_column(Text, default="")
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    ts: Mapped[float] = mapped_column(Float, default=time.time)


class ReadRow(Base):
    __tablename__ = "reads"
    chat_id: Mapped[str] = mapped_column(String, primary_key=True)
    last_id: Mapped[int] = mapped_column(Integer, default=0)


class LlmUsageRow(Base):
    __tablename__ = "llm_usage"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model: Mapped[str] = mapped_column(String)
    tokens_in: Mapped[int] = mapped_column(Integer, default=0)
    tokens_out: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    purpose: Mapped[str] = mapped_column(String, default="")
    ts: Mapped[float] = mapped_column(Float, default=time.time)


def _dict(row, drop=()):
    return {c.name: getattr(row, c.name) for c in row.__table__.columns if c.name not in drop}


class Store:
    def __init__(self, path=None):
        """`path`: a SQLite file, or ':memory:'. Default `var/parley.db`."""
        path = str(path or DB_PATH)
        if path == ":memory:":
            from sqlalchemy.pool import StaticPool

            self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        else:
            from pathlib import Path

            Path(path).parent.mkdir(parents=True, exist_ok=True)
            self.engine = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False, "timeout": 30})

            @event.listens_for(self.engine, "connect")
            def _pragmas(conn, _):
                conn.execute("PRAGMA journal_mode=WAL")
                conn.execute("PRAGMA synchronous=NORMAL")

        self._sessions = sessionmaker(self.engine, expire_on_commit=False)
        self.create_all()

    def create_all(self):
        Base.metadata.create_all(self.engine)

    def reset(self):
        Base.metadata.drop_all(self.engine)
        Base.metadata.create_all(self.engine)

    @contextmanager
    def session(self):
        with self._sessions.begin() as s:
            yield s

    # -- cases ------------------------------------------------------------------------------------

    def save_case(self, case, *, env_kind="sim", env_config=None, level=None, run_id=None):
        """Insert a case (status `ready`) or refresh its case file; keeps status and result of an existing row."""
        with self.session() as s:
            row = s.get(CaseRow, case["case_id"])
            if row is None:
                row = CaseRow(case_id=case["case_id"])
                s.add(row)
                row.status = "ready"
            row.title, row.type, row.case_file = case.get("title", ""), case.get("type", ""), case
            row.env_kind = env_kind
            row.env_config = env_config or row.env_config or {}
            if run_id:
                row.run_id = run_id
            row.updated_at = _now()
        if level:
            self.set_policy(Policy(level=level), case["case_id"])

    def get_case(self, case_id):
        with self.session() as s:
            row = s.get(CaseRow, case_id)
            return _dict(row) if row else None

    def list_cases(self):
        with self.session() as s:
            return [_dict(r, drop=("case_file",)) for r in s.scalars(select(CaseRow).order_by(CaseRow.created_at))]

    def reset_case(self, case_id):
        """Forget a finished case's conversation so it can be run again (the case file and policy stay)."""
        from sqlalchemy import delete

        with self.session() as s:
            for model in (MessageRow, AttachmentRow, ThreadRow, EventRow, ApprovalRow):
                s.execute(delete(model).where(model.case_id == case_id))
            s.execute(
                update(CaseRow)
                .where(CaseRow.case_id == case_id)
                .values(status="ready", result=None, note="", run_id=None, updated_at=_now())
            )

    def set_case(self, case_id, **fields):
        with self.session() as s:
            s.execute(update(CaseRow).where(CaseRow.case_id == case_id).values(updated_at=_now(), **fields))

    # -- parties, threads -------------------------------------------------------------------------

    def save_party(self, pid, name, role="supplier", country=None):
        with self.session() as s:
            row = s.get(PartyRow, pid) or PartyRow(id=pid)
            row.name, row.role, row.country = name, role, country
            s.merge(row)

    def parties(self):
        with self.session() as s:
            return {r.id: _dict(r) for r in s.scalars(select(PartyRow))}

    def save_thread(self, case_id, thread_id, supplier_id, status=None, standing_c=None):
        with self.session() as s:
            row = s.scalar(select(ThreadRow).where(ThreadRow.case_id == case_id, ThreadRow.thread_id == thread_id))
            if row is None:
                row = ThreadRow(case_id=case_id, thread_id=thread_id, supplier_id=supplier_id)
                s.add(row)
            if status:
                row.status = status
            if standing_c is not None:
                row.standing_c = standing_c

    def threads(self, case_id=None):
        with self.session() as s:
            q = select(ThreadRow).order_by(ThreadRow.id)
            if case_id:
                q = q.where(ThreadRow.case_id == case_id)
            return [_dict(r) for r in s.scalars(q)]

    # -- messages and attachments -----------------------------------------------------------------

    def message_count(self, case_id, thread_id):
        with self.session() as s:
            return s.scalar(
                select(func.count())
                .select_from(MessageRow)
                .where(MessageRow.case_id == case_id, MessageRow.thread_id == thread_id)
            )

    def add_message(self, case_id, thread_id, msg):
        """Persist one message in the arena shape; returns its row id."""
        direction = "out" if msg.get("from") == "buyer" else "in"
        with self.session() as s:
            row = MessageRow(
                case_id=case_id,
                thread_id=thread_id,
                direction=direction,
                sender=msg.get("from", ""),
                subject=msg.get("subject"),
                body=msg.get("body", ""),
                term_sheets=msg.get("term_sheets") or [],
                refs=msg.get("refs") or [],
                status=msg.get("status"),
                claim_results=msg.get("claim_results") or [],
                message_id=msg.get("message_id"),
                in_reply_to=msg.get("in_reply_to"),
                raw=json.loads(json.dumps(msg, default=str)),
            )
            s.add(row)
            s.flush()
            for a in msg.get("attachments") or []:
                if s.get(AttachmentRow, a["attachment_id"]) is None:
                    s.add(
                        AttachmentRow(
                            attachment_id=a["attachment_id"],
                            case_id=case_id,
                            thread_id=thread_id,
                            message_id=msg.get("message_id"),
                            name=a.get("name", ""),
                            type=a.get("type", ""),
                            text=a.get("text", ""),
                        )
                    )
            return row.id

    def messages(self, case_id, thread_id=None, direction=None):
        with self.session() as s:
            q = select(MessageRow).where(MessageRow.case_id == case_id).order_by(MessageRow.id)
            if thread_id:
                q = q.where(MessageRow.thread_id == thread_id)
            if direction:
                q = q.where(MessageRow.direction == direction)
            return [_dict(r) for r in s.scalars(q)]

    def messages_all(self):
        with self.session() as s:
            return [_dict(r) for r in s.scalars(select(MessageRow).order_by(MessageRow.id))]

    def attachment(self, attachment_id):
        with self.session() as s:
            row = s.get(AttachmentRow, attachment_id)
            return _dict(row) if row else None

    # -- events -----------------------------------------------------------------------------------

    def add_event(self, kind, case_id, why, data=None, ts=None, thread_id=None):
        data = json.loads(json.dumps(data or {}, default=str))
        with self.session() as s:
            row = EventRow(
                kind=kind,
                case_id=case_id,
                why=why,
                data=data,
                thread_id=thread_id or data.get("supplier"),
                ts=ts or time.time(),
            )
            s.add(row)
            s.flush()
            return row.id

    def events(self, case_id=None, after_id=0, limit=None):
        with self.session() as s:
            q = select(EventRow).where(EventRow.id > after_id).order_by(EventRow.id)
            if case_id:
                q = q.where(EventRow.case_id == case_id)
            if limit:
                q = q.limit(limit)
            return [_dict(r) for r in s.scalars(q)]

    # -- approvals --------------------------------------------------------------------------------

    def add_approval(self, case_id, thread_id, kind, payload, reason, approver="buyer", status="pending"):
        with self.session() as s:
            row = ApprovalRow(
                case_id=case_id,
                thread_id=thread_id,
                kind=kind,
                payload=json.loads(json.dumps(payload, default=str)),
                reason=reason,
                approver=approver,
                status=status,
            )
            s.add(row)
            s.flush()
            return row.id

    def get_approval(self, approval_id):
        with self.session() as s:
            row = s.get(ApprovalRow, approval_id)
            return _dict(row) if row else None

    def approvals(self, status=None, case_id=None):
        with self.session() as s:
            q = select(ApprovalRow).order_by(ApprovalRow.id)
            if status:
                q = q.where(ApprovalRow.status == status)
            if case_id:
                q = q.where(ApprovalRow.case_id == case_id)
            return [_dict(r) for r in s.scalars(q)]

    def decide_approval(self, approval_id, status, decided_by="buyer", note=""):
        """Set approved/rejected on a pending approval; returns False if it was not pending."""
        with self.session() as s:
            row = s.get(ApprovalRow, approval_id)
            if row is None or row.status != "pending":
                return False
            row.status, row.decided_by, row.note, row.decided_ts = status, decided_by, note, time.time()
            return True

    # -- policies ---------------------------------------------------------------------------------

    def set_policy(self, policy: Policy, case_id="*"):
        with self.session() as s:
            limits = policy.model_dump(exclude={"level"})
            s.merge(PolicyRow(case_id=case_id, level=policy.level, limits=limits))

    def get_policy(self, case_id="*") -> Policy:
        """The case's policy, else the default (`*`), else L2."""
        with self.session() as s:
            row = s.get(PolicyRow, case_id) or s.get(PolicyRow, "*")
            return Policy(level=row.level, **row.limits) if row else Policy()

    def get_read(self, chat_id):
        with self.session() as s:
            row = s.get(ReadRow, chat_id)
            return row.last_id if row else 0

    def set_read(self, chat_id, last_id):
        with self.session() as s:
            s.merge(ReadRow(chat_id=chat_id, last_id=last_id))

    # -- memory and usage -------------------------------------------------------------------------

    def add_memory(self, supplier_id, case_id, outcome, summary="", data=None):
        with self.session() as s:
            s.add(
                SupplierMemoryRow(
                    supplier_id=supplier_id, case_id=case_id, outcome=outcome, summary=summary, data=data or {}
                )
            )

    def memory(self, supplier_id):
        with self.session() as s:
            q = select(SupplierMemoryRow).where(SupplierMemoryRow.supplier_id == supplier_id)
            return [_dict(r) for r in s.scalars(q.order_by(SupplierMemoryRow.id))]

    def add_usage(self, model, tokens_in, tokens_out, cost_usd, purpose=""):
        with self.session() as s:
            s.add(
                LlmUsageRow(model=model, tokens_in=tokens_in, tokens_out=tokens_out, cost_usd=cost_usd, purpose=purpose)
            )

    def usage_total(self):
        with self.session() as s:
            calls, cost = s.execute(select(func.count(), func.coalesce(func.sum(LlmUsageRow.cost_usd), 0.0))).one()
            return {"calls": calls, "cost_usd": float(cost)}

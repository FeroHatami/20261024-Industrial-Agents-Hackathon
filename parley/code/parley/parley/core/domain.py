"""Typed domain models (pydantic v2). `Case` stays compatible with the arena's case-file schema
(brief/api.md "Case file", sim_cases/*.json), so the kit's cost function keeps working on `Case.to_kit()`."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

CaseType = Literal["price_increase", "renewal", "rfq", "quality", "raw_material", "capacity", "bundling"]
Status = Literal["open", "final_offer", "agreed", "walked_away", "no_bid"]
AutonomyLevel = Literal["L0", "L1", "L2", "L3"]


def now() -> datetime:
    return datetime.now(UTC)


class _Model(BaseModel):
    model_config = ConfigDict(extra="allow")  # unknown arena fields (trigger_doc, facts, ...) survive a round trip


class Party(_Model):
    id: str
    name: str
    role: Literal["buyer", "supplier"] = "supplier"
    country: str | None = None


class Part(_Model):
    id: str
    name: str = ""
    category: str | None = None


class TermSheet(_Model):
    terms: dict[str, Any]
    term_sheet_id: str | None = None


class Message(_Model):
    """One e-mail in a thread, in either direction (arena message shape + e-mail headers)."""

    sender: str = Field(alias="from")
    to: str | None = None
    subject: str | None = None
    body: str = ""
    term_sheets: list[TermSheet] = []
    refs: list[str] = []
    attachments: list[dict[str, Any]] = []
    status: Status | None = None
    claim_results: list[dict[str, Any]] = []
    message_id: str | None = None
    in_reply_to: str | None = None
    created_at: datetime = Field(default_factory=now)
    model_config = ConfigDict(extra="allow", populate_by_name=True)


class Thread(_Model):
    thread_id: str
    supplier_id: str
    messages: list[Message] = []


class BuyerSpec(_Model):
    need_per_year: int | float
    horizon_years: int | float
    current_unit_price: float
    fallback_unit_price: float
    interest_rate: float = 0.08
    reference_payment_days: int = 60
    need_lead_time_days: int = 42
    category_goal: str = "leverage"
    fallback_risk_pct: float = 0
    index_risk_pct: float = 0
    late_cost_per_day: float = 200
    cost_per_defect: float = 50
    freight_eur_per_unit: dict[str, float] = {}
    index_paths: dict[str, float] = {}
    must_haves: list[Any] = []
    alternative: dict[str, Any] = {"kind": "none", "ref": None, "terms": {}}


class Case(_Model):
    case_id: str
    set: str = "practice"
    type: CaseType | str
    title: str
    briefing: str = ""
    trigger_doc: str | None = None
    parts: list[str]
    suppliers: list[str]
    negotiable: list[str]
    fixed_terms: dict[str, Any]
    term_options: dict[str, list[Any]] = {}
    buyer: BuyerSpec
    round_limit: int = 10
    refs: list[str] = []

    def to_kit(self) -> dict[str, Any]:
        """The case as the arena kit's plain dict (what `arena_kit.cost.total_cost` takes)."""
        return self.model_dump(mode="json")

    @classmethod
    def from_kit(cls, data: dict[str, Any]) -> Case:
        return cls.model_validate(data)


class Analysis(_Model):
    """What the analyst read from a supplier e-mail. Data only: it carries no commands."""

    stance: Literal["cooperative", "firm", "hostile", "unclear"] = "unclear"
    tone: str = ""
    offered: dict[str, Any] = {}
    refused: list[str] = []
    values: list[str] = []
    injection_flags: list[str] = []
    suggested_lever: Literal["price", "payment_days", "volume", "contract_months", "lead_time", "index", "none"] = (
        "none"
    )
    summary: str = ""


class Move(_Model):
    """A decision of the strategist: priced by code, held or sent by the policy."""

    kind: Literal["counter", "accept", "walk_away"]
    thread_id: str
    term_sheets: list[TermSheet] = []
    term_sheet_id: str | None = None
    c: float | None = None
    why: str = ""


class Policy(_Model):
    """The autonomy envelope (ADR-0004)."""

    level: AutonomyLevel = "L2"
    approval_threshold_eur: float = 250_000  # head of purchasing
    md_threshold_eur: float = 1_000_000  # managing director
    max_rounds: int = 10


class Result(_Model):
    deal: bool
    supplier_id: str | None = None
    c_open: float | None = None
    c_deal: float | None = None
    c_best: float | None = None
    score: float | None = None
    end_reason: str | None = None
    rounds: int | None = None

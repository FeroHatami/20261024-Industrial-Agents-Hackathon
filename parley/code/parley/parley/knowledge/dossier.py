"""The pre-session dossier: no clock, so it may read everything. For a case and one supplier it gathers
situation tags (what the supplier is going through), its estimated full cost and cost of money, and
the index-justified change of its price. Code computes all of it; the tags come from a rule-based
classifier over the case briefing and the supplier's news topics (an LLM pass may confirm them later)."""

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from ..core.claims import month_index
from ..core.pricing import CASH_SQUEEZE_RATE, DEFAULT_RATE
from .tags import Signal, classify_text, numeric_tags
from .world import World

TAG_PATTERNS = {
    "cash_squeeze": r"pay(?:ment)? within 10 days|cash|liquidity|restructur|credit (?:watch|downgrade|risk)|insolv",
    "hedged_inputs": r"hedg|covered at fixed|fixed prices? until|fixed-price",
    "price_freeze": r"price freeze|frozen|head[- ]office",
    "refocus": r"not strategic|refocus",
    "full_capacity": r"fully booked|full order book|order book is full",
    "free_capacity": r"free capacity|spare capacity|looks for new customers",
    "open_book": r"open book|walk (?:us|you) through|cost breakdown",
}
NEWS_TAGS = {
    "credit_watch": "cash_squeeze",
    "restructuring": "cash_squeeze",
    "credit_downgrade": "cash_squeeze",
    "energy_contract": "hedged_inputs",
    "free_capacity": "free_capacity",
    "full_order_book": "full_capacity",
    "refocus": "refocus",
}
# Cost level of a country against Germany (company.md, "Should-cost"): a generic German row is adjusted by it.
COUNTRY_FACTOR = {"DE": 1.0, "AT": 1.05, "CH": 1.05, "CZ": 0.825, "PL": 0.825, "HU": 0.825, "TR": 0.75, "CN": 0.7}
GENERIC_FALLBACK = 0.85  # no should-cost row at all: a rough guess from the current price, flagged as an estimate
REPO = Path(__file__).resolve().parents[4]
DEFAULT_DB = REPO / "resources" / "tacto-arena-kit" / "data" / "world.sqlite"


@dataclass
class Dossier:
    case_id: str
    supplier_id: str
    part_id: str
    tags: list = field(default_factory=list)
    full_cost: float = 0.0
    cost_source: str = (
        "fallback"  # plant (the supplier's own plant), adjusted (another plant, country factor), fallback
    )
    cost_fact_id: str | None = None  # a `cost:` fact we may cite: only when it is this supplier's own plant
    interest_rate: float = DEFAULT_RATE
    justified_index_pct: float | None = None
    evidence: list = field(default_factory=list)  # one-line reasons (with data IDs), for the event log
    # v2: everything the cockpit shows about this supplier and part
    profile: dict = field(default_factory=dict)
    contract: dict = field(default_factory=dict)  # clauses and the notice check
    scorecard: dict = field(default_factory=dict)  # latest (both OTD figures) and the trend
    quality: dict = field(default_factory=dict)
    late_payments: dict = field(default_factory=dict)  # our own late payments to this supplier
    history: dict = field(default_factory=dict)  # asked vs settled
    quotes: list = field(default_factory=list)  # incl. rfq_id NULL, with remarks
    index: dict = field(default_factory=dict)  # index-justified change vs the asked change
    alternatives: list = field(default_factory=list)
    news: list = field(default_factory=list)
    notes: list = field(default_factory=list)  # excerpts of the situation notes
    tag_evidence: dict = field(default_factory=dict)  # tag -> [{source, text, strength}]
    memory: list = field(default_factory=list)  # earlier Parley cases with this supplier (app store)

    @property
    def full_cost_estimated(self):
        return self.cost_source != "plant"

    def tag(self, name):
        return name in self.tags

    def to_dict(self):
        return asdict(self)


def classify_tags(text, news_topics=()):
    """Situation tags from free text (briefing, notes) and news topics; deterministic and sorted."""
    tags = {tag for tag, pat in TAG_PATTERNS.items() if re.search(pat, text or "", re.I)}
    tags |= {NEWS_TAGS[t] for t in news_topics if t in NEWS_TAGS}
    return sorted(tags)


def _news_topics(db, supplier_id):
    rows = db.execute("select topic from news where supplier_id = ? and topic != 'noise'", (supplier_id,))
    return [r[0] for r in rows]


def _country(db, supplier_id):
    row = db.execute("select country from suppliers where id = ?", (supplier_id,)).fetchone()
    return row[0] if row else None


def _index_change(db, series):
    """(window, pct) of an index over the last 12 months of its own series, or None."""
    rows = dict(db.execute("select month, value from index_values where series_id = ?", (series,)).fetchall())
    if not rows:
        return None
    later = max(rows)
    earlier = [m for m in rows if 0 < month_index(later) - month_index(m) <= 12]
    if not earlier:
        return None
    start = min(earlier)
    return (start, later), (rows[later] / rows[start] - 1) * 100


def justified_index_change(db, part_id):
    """The index-justified change of a part's price: each series' 12-month change times its cost-driver weight
    (the share of the price it drives, so the weights need not sum to 1). None without drivers."""
    drivers = db.execute("select series_id, weight from cost_drivers where part_id = ?", (part_id,)).fetchall()
    total, used = 0.0, 0.0
    for series, weight in drivers:
        change = _index_change(db, series)
        if change is None:
            continue
        total += weight * change[1]
        used += weight
    return round(total, 2) if used else None


def cost_estimate(db, part_id, supplier_id, cost_fact, fallback_price):
    """(full cost EUR per unit, source, the `cost:` fact to cite or None). Best source first:
      plant     the supplier's own should-cost row (±5 %); its `cost:` fact is cited only if the fact
                carries the same figure, since facts.json does not name the plant
      adjusted  another plant's or the generic German row, times the country factor (±5-15 %)
      fallback  no row at all: a rough guess from the price (flagged as an estimate)
    `cost_fact`: (id, unit_cost) of the part's `cost:` fact, or None."""
    if db is None:
        if cost_fact:
            return cost_fact[1], "adjusted", None
        return round(fallback_price * GENERIC_FALLBACK, 2), "fallback", None
    own = db.execute(
        "select unit_cost from should_cost where part_id = ? and supplier_id = ? order by id", (part_id, supplier_id)
    ).fetchone()
    if own:
        cid = cost_fact[0] if cost_fact and abs(cost_fact[1] - own[0]) < 0.005 else None
        return round(own[0], 2), "plant", cid
    other = db.execute(
        "select unit_cost, supplier_id from should_cost where part_id = ? order by id limit 1", (part_id,)
    ).fetchone()
    if other:
        their_country = _country(db, other[1]) if other[1] else "DE"  # a generic row is a German cost base
        ours = _country(db, supplier_id) or "DE"
        factor = COUNTRY_FACTOR.get(ours, 1.0) / COUNTRY_FACTOR.get(their_country or "DE", 1.0)
        return round(other[0] * factor, 2), "adjusted", None
    return round(fallback_price * GENERIC_FALLBACK, 2), "fallback", None


def _trigger_doc(world, case, supplier_id):
    """The letter that started the case: the case's `trigger_doc`, else the supplier's latest price/notice letter."""
    if case.get("trigger_doc"):
        return world.document(case["trigger_doc"])
    return world.one(
        "select * from documents where supplier_id = ? and id glob '*-P[0-9][0-9]' order by date desc",
        supplier_id,
    )


def _notice_check(world, case, supplier_id, doc, contract):
    """The notice argument: the letter's notice against the contract's, with the citable IDs."""
    if not contract:
        return {}
    price_clause = next((c for c in contract["clauses"] if c["type"] == "price"), None)
    out = {
        "contract": contract["id"],
        "price_basis": contract.get("price_basis"),
        "notice_days_contract": contract.get("notice_days"),
        "clause": price_clause["id"] if price_clause else None,
        "valid_to": contract.get("valid_to"),
    }
    given = (doc or {}).get("notice_days")
    if given and contract.get("notice_days"):
        out |= {
            "doc": doc["id"],
            "notice_days_given": given,
            "short_by_days": max(0, contract["notice_days"] - given),
        }
    return out


def build_dossier(case, supplier_id, offer_price, facts, db_path=None):
    """The dossier for one supplier of a case. `facts` is a claims.Facts; `offer_price` the supplier's
    current standing unit price (only used when the data has no cost row at all)."""
    path = Path(db_path) if db_path else DEFAULT_DB
    world = World(path.parent) if path.exists() else None
    return build_world_dossier(world, case, supplier_id, offer_price, facts)


def build_world_dossier(world, case, supplier_id, offer_price, facts):
    part_id = case["parts"][0]
    d = Dossier(case["case_id"], supplier_id, part_id)
    text = " ".join([case.get("briefing") or "", case.get("title") or ""])
    cid = f"cost:{part_id.split(':')[-1]}"
    cost_row = facts.with_case(case).get(cid)
    cost_fact = (cid, cost_row["unit_cost"]) if cost_row else None
    current = case["buyer"].get("current_unit_price") or offer_price
    db = world.db if world else None
    signals = [Signal("briefing", text)]
    news_rows = []
    if world:
        news_rows = world.news(supplier_id)
        d.justified_index_pct = justified_index_change(db, part_id)
        signals += [Signal(f, t) for f, t in world.notes(supplier_id)]
        remarks = {
            q["id"]: q for q in world.quotes(part_id, supplier_id) + world.quotes_by_supplier_without_part(supplier_id)
        }
        signals += [Signal(i, q["remarks"]) for i, q in remarks.items() if q.get("remarks")]
    d.full_cost, d.cost_source, d.cost_fact_id = cost_estimate(db, part_id, supplier_id, cost_fact, current)
    if len(case["parts"]) > 1 and db is not None:  # a kit: one of each part, so the full cost is the sum
        extra = [cost_estimate(db, p, supplier_id, None, current / len(case["parts"])) for p in case["parts"][1:]]
        d.full_cost = round(d.full_cost + sum(e[0] for e in extra), 2)
        d.cost_source, d.cost_fact_id = "adjusted", None
    found = classify_text(signals, news_rows)
    if world:
        found |= numeric_tags(world.late_payments(supplier_id), current, d.full_cost)
        _fill_world_sections(d, world, case, supplier_id, part_id, current)
    d.tags = sorted(found)
    d.tag_evidence = {
        t: [{"source": e.source, "text": e.text, "strength": e.strength} for e in ev] for t, ev in found.items()
    }
    d.interest_rate = CASH_SQUEEZE_RATE if "cash_squeeze" in d.tags else DEFAULT_RATE
    d.evidence = _evidence_lines(d, current)
    return d


def _fill_world_sections(d, world, case, supplier_id, part_id, current):
    sup = world.supplier(supplier_id) or {}
    part = world.part(part_id) or {}
    d.profile = {
        "name": sup.get("name"),
        "country": sup.get("country"),
        "category": part.get("category"),
        "part": part.get("description"),
        "payment_days": sup.get("payment_days"),
        "incoterm": sup.get("incoterm"),
        "intel": world.intel(supplier_id) or {},
    }
    contract = world.contract(supplier_id)
    doc = _trigger_doc(world, case, supplier_id)
    d.contract = _notice_check(world, case, supplier_id, doc, contract)
    cards = world.scorecards(supplier_id)
    d.scorecard = {
        "latest": cards[0] if cards else None,
        "trend": [
            {k: c[k] for k in ("id", "quarter", "otd_pct", "otd_confirmed_pct", "ppm", "colour")} for c in cards[:6]
        ],
    }
    qns = world.quality_notifications(supplier_id, part_id)
    d.quality = {"count": len(qns), "supplier_caused": sum(bool(q["supplier_caused"]) for q in qns), "recent": qns[:3]}
    d.late_payments = world.late_payments(supplier_id)
    hist = world.negotiation_history(supplier_id, part_id)
    asked = [h["asked_pct"] for h in hist if h["asked_pct"] is not None and h["settled_pct"] is not None]
    settled = [h["settled_pct"] for h in hist if h["asked_pct"] is not None and h["settled_pct"] is not None]
    d.history = {
        "events": hist[:6],
        "avg_asked_pct": round(sum(asked) / len(asked), 2) if asked else None,
        "avg_settled_pct": round(sum(settled) / len(settled), 2) if settled else None,
    }
    d.quotes = [
        {k: q[k] for k in ("id", "rfq_id", "supplier_id", "quote_date", "unit_price_norm", "payment_days", "remarks")}
        for q in world.quotes(part_id, supplier_id)
    ]
    items = []
    for drv in world.cost_drivers(part_id):
        ch = world.index_change(drv["series_id"])
        if ch:
            items.append({**ch, "weight": drv["weight"], "contribution_pct": round(drv["weight"] * ch["pct"], 2)})
    d.index = {
        "justified_pct": d.justified_index_pct,
        "asked_pct": (doc or {}).get("asked_pct") if (doc := _trigger_doc(world, case, supplier_id)) else None,
        "items": items,
    }
    d.alternatives = [
        {
            "supplier_id": a["supplier_id"],
            "status": a["status"],
            "quota_pct": a["quota_pct"],
            "quote": (a["quote"] or {}).get("id"),
            "unit_price": (a["quote"] or {}).get("unit_price_norm"),
        }
        for a in world.alternatives(part_id, exclude=[supplier_id])
    ]
    d.news = [
        {"id": n["id"], "date": n["date"], "topic": n["topic"], "headline": n["headline"]}
        for n in world.news(supplier_id)
    ]
    d.notes = [
        {"file": f, "excerpt": " ".join(t.split("\n", 2)[-1].split())[:240]} for f, t in world.notes(supplier_id)
    ]


def _evidence_lines(d, current):
    lines = [f"tags {', '.join(d.tags) or 'none'}"]
    if d.cost_source == "plant":
        lines.append(
            f"full cost EUR {d.full_cost:.2f} from the supplier's own should-cost ({d.cost_fact_id or 'cost row'})"
        )
    else:
        lines.append(f"full cost EUR {d.full_cost:.2f} estimated ({d.cost_source}, ±5-15 %)")
    if d.justified_index_pct is not None:
        asked = d.index.get("asked_pct")
        extra = f" against the asked {asked:+.1f}%" if asked else ""
        lines.append(f"index-justified change {d.justified_index_pct:+.1f}%{extra}")
    c = d.contract
    if c.get("clause"):
        basis = c.get("price_basis") or "per contract"
        line = f"{c['clause']}: prices {basis}, {c.get('notice_days_contract')} days' notice"
        if c.get("notice_days_given"):
            line += f"; {c['doc']} gives {c['notice_days_given']}"
        lines.append(line)
    for tag, ev in d.tag_evidence.items():
        e = ev[0]
        lines.append(f"{tag}: {e['source']}: {e['text']}")
    return lines

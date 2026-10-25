"""The pre-session dossier: no clock, so it may read everything. For a case and one supplier it gathers
situation tags (what the supplier is going through), its estimated full cost and cost of money, and
the index-justified change of its price. Code computes all of it; the tags come from a rule-based
classifier over the case briefing and the supplier's news topics (an LLM pass may confirm them later)."""

import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

from ..core.claims import month_index
from ..core.pricing import CASH_SQUEEZE_RATE, DEFAULT_RATE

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
    evidence: list = field(default_factory=list)  # one-line reasons, for the event log

    @property
    def full_cost_estimated(self):
        return self.cost_source != "plant"

    def tag(self, name):
        return name in self.tags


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
    """The index-justified change of a part's price: each series' 12-month change weighted by the
    category team's cost drivers. None without drivers."""
    drivers = db.execute("select series_id, weight from cost_drivers where part_id = ?", (part_id,)).fetchall()
    total, used = 0.0, 0.0
    for series, weight in drivers:
        change = _index_change(db, series)
        if change is None:
            continue
        total += weight * change[1]
        used += weight
    return round(total / used, 2) if used else None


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


def build_dossier(case, supplier_id, offer_price, facts, db_path=None):
    """The dossier for one supplier of a case. `facts` is a claims.Facts; `offer_price` the supplier's
    current standing unit price (only used when the data has no cost row at all)."""
    part_id = case["parts"][0]
    d = Dossier(case["case_id"], supplier_id, part_id)
    text = " ".join([case.get("briefing") or "", case.get("title") or ""])
    cid = f"cost:{part_id.split(':')[-1]}"
    cost_row = facts.with_case(case).get(cid)
    cost_fact = (cid, cost_row["unit_cost"]) if cost_row else None
    path = Path(db_path) if db_path else DEFAULT_DB
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True) if path.exists() else None
    topics = []
    try:
        if db:
            topics = _news_topics(db, supplier_id)
            d.justified_index_pct = justified_index_change(db, part_id)
        d.full_cost, d.cost_source, d.cost_fact_id = cost_estimate(
            db, part_id, supplier_id, cost_fact, case["buyer"].get("current_unit_price") or offer_price
        )
    finally:
        if db:
            db.close()
    d.tags = classify_tags(text, topics)
    d.interest_rate = CASH_SQUEEZE_RATE if "cash_squeeze" in d.tags else DEFAULT_RATE
    d.evidence = [f"tags {', '.join(d.tags) or 'none'}"]
    if d.cost_source == "plant":
        d.evidence.append(f"full cost EUR {d.full_cost:.2f} from the supplier's own should-cost")
    else:
        d.evidence.append(f"full cost EUR {d.full_cost:.2f} estimated ({d.cost_source}, ±5-15 %)")
    if d.justified_index_pct is not None:
        d.evidence.append(f"index-justified change {d.justified_index_pct:+.1f}%")
    return d

"""Pre-verified arguments. Every claim is one sentence with its figure and its IDs, checked here
against `facts.json` (plus the case's own facts) by the arena's rules from `api.md` "What counts".
A claim the local check rejects is never written, so the arena should never mark ours contradicted.
"""

import json
from dataclasses import dataclass
from pathlib import Path

PCT_TOLERANCE = 0.5  # percentage points for %; the arena's tolerance
EUR_TOLERANCE = 0.5  # the arena's tolerance otherwise (at least 0.01)
MAX_CLAIMS_PER_MESSAGE = 3  # the arena checks at most three per message


@dataclass(frozen=True)
class Claim:
    kind: str
    refs: tuple
    figure: float
    sentence: str
    ok: bool
    reason: str = ""


class Facts:
    """Citable facts: the data package's facts.json, merged with a case's own hidden facts."""

    def __init__(self, facts):
        self.f = dict(facts)

    @classmethod
    def load(cls, path):
        return cls(json.loads(Path(path).read_text(encoding="utf-8")))

    def with_case(self, case):
        return Facts({**self.f, **(case.get("facts") or {})})

    def get(self, fact_id):
        return self.f.get(fact_id)

    def ids(self, prefix):
        return [k for k in self.f if k.startswith(prefix + ":")]

    def idx_series(self, series):
        """{month: value} of one index series."""
        return {v["month"]: v["value"] for k, v in self.f.items() if k.startswith("idx:") and v["series"] == series}

    def data_end(self):
        """The last month any index in the data reaches: the 'end of the data' the arena checks against."""
        months = [v["month"] for k, v in self.f.items() if k.startswith("idx:")]
        return max(months) if months else None


def month_index(month):
    y, m = month.split("-")
    return int(y) * 12 + int(m) - 1


def months_apart(a, b):
    return abs(month_index(b) - month_index(a))


def index_change(facts, series, data_end, label=None):
    """Change of one index over the last 12 months it covers, if that window ends within the last 12
    months of the data (else irrelevant, so no claim)."""
    values = facts.idx_series(series)
    if not values or not data_end:
        return None
    later = max(values)
    if month_index(data_end) - month_index(later) > 12:
        return None
    earlier_options = [m for m in values if 0 < months_apart(m, later) <= 12 and m < later]
    if not earlier_options:
        return None
    earlier = min(earlier_options)  # the longest window that still fits in 12 months
    true = (values[later] / values[earlier] - 1) * 100
    change = round(true, 1)
    ids = (f"idx:{series}@{earlier}", f"idx:{series}@{later}")
    name = label or series
    sentence = f"{name} changed {change:+.1f}% from {earlier} to {later} ({ids[0]}, {ids[1]})."
    return _check(facts, "index", ids, change, sentence, true, pct=True)


def _check(facts, kind, refs, figure, sentence, true, pct=False):
    """The arena's check, mirrored: every ID must exist, and the figure we write must match `true`,
    the value the data gives for those IDs (recomputed by the caller from the facts themselves)."""
    for ref in refs:
        if facts.get(ref) is None:
            return Claim(kind, refs, figure, sentence, False, f"unknown id {ref}")
    if kind == "index":
        a, b = (facts.get(r) for r in refs)
        if a["series"] != b["series"] or months_apart(a["month"], b["month"]) > 12:
            return Claim(kind, refs, figure, sentence, False, "window not one series within 12 months")
    tol = PCT_TOLERANCE if pct else max(EUR_TOLERANCE, 0.01)
    ok = abs(true - figure) <= tol
    return Claim(kind, refs, figure, sentence, ok, "" if ok else f"figure {figure} vs data {true:.2f}")


def should_cost(facts, cost_fact_id, label=None):
    """Our should-cost estimate of a part, per unit in EUR, from its `cost:` fact. Only cited when the
    dossier found that fact is this supplier's own plant (facts.json does not name the plant)."""
    row = facts.get(cost_fact_id) if cost_fact_id else None
    if not row:
        return None
    value = round(row["unit_cost"], 2)
    name = label or row.get("part", cost_fact_id)
    sentence = f"Our should-cost estimate for {name} is EUR {value:.2f} per unit ({cost_fact_id})."
    return _check(facts, "should_cost", (cost_fact_id,), value, sentence, row["unit_cost"])


def scorecard_mean(facts, supplier_id, quarters=4):
    """Mean on-time delivery of the last `quarters` scorecards of a supplier."""
    rows = sorted(
        (k for k in facts.ids("sc") if facts.get(k)["supplier"] == supplier_id),
        key=lambda k: k.split("@")[1],
    )[-quarters:]
    if len(rows) < 2:
        return None
    true = sum(facts.get(k)["otd_pct"] for k in rows) / len(rows)
    mean = round(true, 1)
    first, last = rows[0].split("@")[1], rows[-1].split("@")[1]
    sentence = f"Our on-time delivery from {supplier_id} averaged {mean:.1f}% from {first} to {last}."
    return _check(facts, "scorecard", tuple(rows), mean, sentence, true, pct=True)


def notice_breach(facts, supplier_id, doc_id, ctr_id):
    """A letter gives notice in days; the contract agreed another number. Both IDs are cited."""
    doc, ctr = facts.get(doc_id), facts.get(ctr_id)
    if not doc or not ctr or doc.get("days") is None or ctr.get("days") is None:
        return None
    if doc.get("supplier") != supplier_id or ctr.get("supplier") != supplier_id or doc["days"] >= ctr["days"]:
        return None
    sentence = (
        f"Your letter gives {doc['days']} days' notice ({doc_id}), while the contract "
        f"agreed {ctr['days']} days ({ctr_id})."
    )
    return _check(facts, "notice", (doc_id, ctr_id), float(doc["days"]), sentence, float(doc["days"]))


def rival_offer(offer_id, unit_price, part_label):
    """Another supplier's standing quote in this session (allowed in an RFQ, once per supplier)."""
    sentence = f"A competing quote for {part_label} is EUR {unit_price:.2f} per unit ({offer_id})."
    return Claim("rival_offer", (offer_id,), round(unit_price, 2), sentence, True)


def library(facts, case, supplier_id, cost_fact_id=None, used=frozenset(), priority=()):
    """Every verified claim this supplier's case can support, most relevant first. `cost_fact_id` is the
    `cost:` fact of this supplier's own plant, if the dossier has one. `used` are IDs already cited in
    this case: each ID counts once, so they are skipped."""
    facts = facts.with_case(case)
    data_end = facts.data_end()
    series = sorted(set((case.get("buyer", {}).get("index_paths") or {}).keys()))
    candidates = {}
    for s in series:
        if (c := index_change(facts, s, data_end)) is not None:
            candidates.setdefault("index", []).append(c)
    if (c := should_cost(facts, cost_fact_id)) is not None:
        candidates["should_cost"] = [c]
    if (c := scorecard_mean(facts, supplier_id)) is not None:
        candidates["scorecard"] = [c]
    notices = _notice_candidates(facts, supplier_id)
    if notices:
        candidates["notice"] = notices
    out = []
    for kind in list(priority) + [k for k in candidates if k not in priority]:
        for c in candidates.get(kind, []):
            if c.ok and not (set(c.refs) & set(used)):
                out.append(c)
    return out


def _notice_candidates(facts, supplier_id):
    out = []
    for doc_id in facts.ids("doc"):
        doc = facts.get(doc_id)
        if doc.get("supplier") != supplier_id or doc.get("days") is None:
            continue
        for ctr_id in facts.ids("ctr"):
            ctr = facts.get(ctr_id)
            if ctr.get("supplier") == supplier_id and ctr.get("valid_from", "") <= doc.get("date", "") <= ctr.get(
                "valid_to", "9999"
            ):
                if (c := notice_breach(facts, supplier_id, doc_id, ctr_id)) is not None:
                    out.append(c)
    return out


def limit(claims, n=MAX_CLAIMS_PER_MESSAGE):
    """At most `n` claims per message, one sentence each."""
    return list(claims)[:n]

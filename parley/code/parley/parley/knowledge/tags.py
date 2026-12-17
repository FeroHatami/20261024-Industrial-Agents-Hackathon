"""Situation tags: what a supplier is going through, read from phrase rules over the situation notes, quote
remarks and news topics, plus two numeric tags (we pay late, our price is already below its cost).

Each tag comes with evidence (the source ID and the phrase), so the cockpit can show why. Rules, not a model:
a model may later confirm a tag, never invent one. The phrase families are in `Foundation-and-Plan.md` §3."""

import re
from dataclasses import dataclass

TAGS = (
    "cash_squeeze",
    "hedged_inputs",
    "price_freeze",
    "refocus",
    "naive_costing",
    "full_capacity",
    "free_capacity",
    "open_book",
    "we_pay_late",
    "below_cost_already",
)

# tag -> (strong phrases, weak phrases). Strong = one hit is enough; weak = needs a second signal.
PHRASES = {
    "cash_squeeze": (
        r"bank is watching|banks?\b.*\bcash|cash and the banks|lowers our margin now|short of cash|liquidity|"
        r"restructur|credit (?:watch|downgrade)|insolv|short[- ]time work|half the shop floor was idle",
        r"pay(?:ment)? (?:our invoices )?within 10 days|asked twice whether we could pay earlier",
    ),
    "hedged_inputs": (
        r"covered at fixed prices|bought (?:their )?\w[\w ]* forward|not our reality|material covered until|"
        r"secures (?:power|energy) prices",
        r"fixed prices until",
    ),
    "price_freeze": (
        r"frozen all price|price list applies to all customers without exception|head[- ]office directive|"
        r"no room on price|discounts not possible|standard items are not discounted",
        r"list conditions|only multi-year volume agreements|supply from stock only",
    ),
    "refocus": (
        r"not strategic|reorganising our range|sharpens its focus",
        r"reviewing small accounts|individual agreements will not be extended",
    ),
    "naive_costing": (
        r"not followed his material and energy prices|own spreadsheet, last updated",
        r"office manager does the costing",
    ),
    "full_capacity": (
        r"order intake is very strong|only against a binding 12-month commitment|fully booked|full order book",
        r"allocates volumes",
    ),
    "free_capacity": (
        r"free capacity|looks for new customers",
        r"second shift has been on hold|additional parts at short notice|spare capacity",
    ),
    "open_book": (r"walk us through their calculation|open book|cost breakdown", r"hourly rates and material"),
}
NEWS_TOPIC_TAG = {
    "credit_watch": "cash_squeeze",
    "restructuring": "cash_squeeze",
    "credit_downgrade": "cash_squeeze",
    "short_time_work": "cash_squeeze",
    "energy_contract": "hedged_inputs",
    "free_capacity": "free_capacity",
    "full_order_book": "full_capacity",
    "allocation": "full_capacity",
    "refocus": "refocus",
}
LATE_SHARE = 0.3  # we pay at least this share of the supplier's invoices late


@dataclass(frozen=True)
class Signal:
    source: str  # a data ID or file name
    text: str


@dataclass(frozen=True)
class TagEvidence:
    tag: str
    source: str
    text: str
    strength: str  # strong | weak | news | numeric


def classify_text(signals, news=()):
    """{tag: [TagEvidence]} from free-text signals and news items ({id, topic, headline}).
    A tag stands on one strong hit, a news topic, or two weak hits."""
    found = {}
    for sig in signals:
        for tag, (strong, weak) in PHRASES.items():
            for pat, strength in ((strong, "strong"), (weak, "weak")):
                if m := re.search(pat, sig.text or "", re.I | re.S):
                    found.setdefault(tag, []).append(TagEvidence(tag, sig.source, m.group(0).strip()[:90], strength))
                    break
    for n in news:
        if tag := NEWS_TOPIC_TAG.get(n.get("topic")):
            found.setdefault(tag, []).append(
                TagEvidence(tag, n.get("id", "news"), (n.get("headline") or n["topic"])[:90], "news")
            )
    out = {}
    for tag, ev in found.items():
        weak = [e for e in ev if e.strength == "weak"]
        solid = [e for e in ev if e.strength != "weak"]
        if solid:
            out[tag] = solid + weak
        elif len(weak) >= 2:
            out[tag] = weak
    return out


def numeric_tags(late, price, should_cost):
    """`we_pay_late` from our payment record, `below_cost_already` when our current price is under its full cost."""
    out = {}
    if late and late.get("invoices") and late["late"] / late["invoices"] >= LATE_SHARE:
        out["we_pay_late"] = [
            TagEvidence(
                "we_pay_late",
                "invoices",
                f"{late['late']} of {late['invoices']} invoices paid late, on average {late['avg_days_late']} days",
                "numeric",
            )
        ]
    if price and should_cost and price < should_cost:
        out["below_cost_already"] = [
            TagEvidence(
                "below_cost_already",
                "should_cost",
                f"our price EUR {price:.2f} is below its estimated full cost EUR {should_cost:.2f}",
                "numeric",
            )
        ]
    return out

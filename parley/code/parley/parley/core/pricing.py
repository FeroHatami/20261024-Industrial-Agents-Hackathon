"""Pure pricing: what a term sheet costs us (C), what it is worth to the supplier, and the
equal-value packages we offer. Code owns every binding number; nothing here calls a model.

Method: the supplier's value of a sheet is linear in its price, so the price that gives the
supplier any target value can be solved exactly. We walk the supplier's value down from its own
offer toward its estimated floor in steps, and for each step we price the trade-offs it can
accept (faster payment, a longer contract, ...) at that value. Packages are kept only when they
cost us less than the supplier's standing offer, keep the must-haves and beat the alternative.
"""

from dataclasses import dataclass
from itertools import product

from .cost import closing_terms, complete_offer, must_haves_ok, supplier_value, total_cost
from .strategy import DEFAULT as CFG

DEFAULT_RATE = CFG.default_rate  # the company's cost of money (company.md)
CASH_SQUEEZE_RATE = CFG.cash_squeeze_rate  # a supplier short of cash values money now more than usual
MIN_MARGIN = CFG.min_margin  # the supplier's floor: its full cost plus 2 % (an estimate)
# Concession path: how far from its own offer toward its floor we ask it to move, round by round.
# The first move is a real anchor (half-way to the floor), not a value-neutral swap of payment days.
STEPS = CFG.steps
MAX_PACKAGES = CFG.max_packages  # term sheets per e-mail (the arena allows three)


@dataclass
class SupplierModel:
    """Our estimate of one supplier: what its cost is and what money is worth to it."""

    full_cost: float  # EUR per unit
    standard: dict  # its standard terms (quote PDF), or the case's plan defaults
    interest_rate: float = DEFAULT_RATE
    min_margin: float = MIN_MARGIN
    estimated: bool = True  # False when the cost is the supplier's own (should-cost of its plant)

    def kit(self):
        return {
            "standard": self.standard,
            "interest_rate": self.interest_rate,
            "full_cost": self.full_cost,
            "ppm": self.standard.get("ppm_commitment") or 0,
        }

    @property
    def floor_value(self):
        return self.full_cost * (1 + self.min_margin)


def default_standard(case):
    """Standard terms when the quote PDF is missing: the case's plan values."""
    plan = closing_terms(case, {"unit_price": None})
    return {
        "payment_days": plan["payment_days"],
        "incoterm": plan["incoterm"],
        "tooling_eur": 0,
        "ppm_commitment": 0,
        "chargeback_eur_per_complaint": 0,
    }


def value(case, terms, model):
    """What the sheet is worth to the supplier per unit, in cash (kit's `supplier_value`)."""
    return supplier_value(case, complete_offer(case, terms), model.kit())


def cost(case, terms, model):
    """C in EUR, with the relationship term when the category calls for it (kit's `total_cost`)."""
    return total_cost(case, complete_offer(case, terms), model.standard, model.kit())


def price_for_value(case, terms, model, target):
    """The unit price at which the supplier's value of the sheet equals `target`. The value is linear
    in the price, so two evaluations solve it exactly (to the cent). None if value does not rise with price."""
    terms = complete_offer(case, terms)
    p0 = terms["unit_price"]
    f0 = value(case, terms, model)
    slope = value(case, {**terms, "unit_price": p0 + 1.0}, model) - f0
    if slope <= 0:
        return None
    return round(p0 + (target - f0) / slope, 2)


def target_value(model, their_value, step):
    """The value we ask the supplier to accept: its own, moved `step` of the way toward its floor."""
    return their_value - step * (their_value - model.floor_value)


def alternative_cost(case):
    """C of the alternative without a deal (inf when there is none to beat)."""
    alt = case["buyer"].get("alternative") or {}
    terms = alt.get("terms") or {}
    if terms.get("unit_price") is None:
        return float("inf")
    return total_cost(case, complete_offer(case, terms))


def _levers(case):
    """The trade-offs we can offer: payment days, contract length and Incoterm (the supplier prices them in)."""
    opts = case.get("term_options") or {}
    negotiable = set(case.get("negotiable") or [])
    pays = opts.get("payment_days") if "payment_days" in negotiable else None
    months = opts.get("contract_months") if "contract_months" in negotiable else None
    incos = opts.get("incoterm") if "incoterm" in negotiable else None
    return list(pays or [case["buyer"]["reference_payment_days"]]), list(months or [None]), list(incos or [None])


def _asks(case):
    """Terms we simply ask for because they cost the supplier nothing in cash (its value model ignores them)
    or little: the tightest quality commitment, a chargeback that covers a defect, the shortest lead time."""
    opts = case.get("term_options") or {}
    negotiable = set(case.get("negotiable") or [])
    asks = {}
    if "ppm_commitment" in negotiable and opts.get("ppm_commitment"):
        asks["ppm_commitment"] = min(opts["ppm_commitment"])
    if "chargeback_eur_per_complaint" in negotiable and opts.get("chargeback_eur_per_complaint"):
        per_defect = case["buyer"].get("cost_per_defect", 0)
        enough = [o for o in opts["chargeback_eur_per_complaint"] if o >= per_defect]
        asks["chargeback_eur_per_complaint"] = min(enough) if enough else max(opts["chargeback_eur_per_complaint"])
    if "lead_time_days" in negotiable and opts.get("lead_time_days"):
        asks["lead_time_days"] = min(opts["lead_time_days"])
    return asks


@dataclass(frozen=True)
class Package:
    terms: dict
    c: float  # our cost, EUR
    value: float  # what it is worth to the supplier, EUR per unit
    step: float  # the concession step it was priced at


def packages(case, offer_terms, model, step, c_offer, c_alt):
    """Up to three sheets that cost us less than the supplier's standing offer, keep the must-haves,
    and beat the alternative, each priced to leave the supplier the same value (at this step)."""
    base = complete_offer(case, offer_terms)
    their = value(case, base, model)
    target = target_value(model, their, step)
    pays, months, incos = _levers(case)
    asks = _asks(case)
    best = {}
    for pd, mo, inco in product(pays, months, incos):
        t = {**base, **asks, "payment_days": pd}
        if mo is not None:
            t["contract_months"] = mo
        if inco is not None:
            t["incoterm"] = inco
        price = price_for_value(case, t, model, target)
        if price is None:
            continue
        t = complete_offer(case, {**t, "unit_price": price})
        c = cost(case, t, model)
        if c >= min(c_offer, c_alt) or not must_haves_ok(case, t, model.standard):
            continue
        key = tuple(sorted((k, str(v)) for k, v in t.items() if k != "unit_price"))
        if key not in best or c < best[key].c:
            best[key] = Package(t, c, round(value(case, t, model), 2), step)
    return sorted(best.values(), key=lambda p: p.c)[:MAX_PACKAGES]


def first_packages(case, offer_terms, model, c_alt, start=0):
    """The first concession step (from `start`) that yields any package: (step_index, packages)."""
    c_offer = cost(case, offer_terms, model)
    for i in range(start, len(STEPS)):
        pk = packages(case, offer_terms, model, STEPS[i], c_offer, c_alt)
        if pk:
            return i, pk
    return len(STEPS), []

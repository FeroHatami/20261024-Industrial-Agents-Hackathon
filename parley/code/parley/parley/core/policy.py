"""The autonomy envelope (ADR-0004), enforced in code before any environment call.

  L0  suggest only: nothing leaves, the move is shown as a draft
  L1  draft, then a person approves each send (and each accept / walk)
  L2  sends inside the envelope; accept and walk need approval  (demo default)
  L3  closes inside the envelope too
Company policy adds a gate on deal size: above EUR 250k the head of purchasing, above EUR 1M the managing director.
"""

from dataclasses import dataclass

from .domain import Policy


@dataclass(frozen=True)
class Verdict:
    mode: str  # "auto" | "approve" | "suggest"
    reason: str
    approver: str = "buyer"  # who must decide when mode == "approve"


def deal_value(case, terms):
    """Total contract value of a term sheet in EUR: unit price x need over the horizon."""
    buyer = case["buyer"]
    return float(terms.get("unit_price") or 0) * float(buyer["need_per_year"]) * float(buyer["horizon_years"])


def approver_for(policy: Policy, value):
    if value > policy.md_threshold_eur:
        return "managing director"
    if value > policy.approval_threshold_eur:
        return "head of purchasing"
    return "buyer"


def check(policy: Policy, kind: str, case, terms=None, rounds_used=0) -> Verdict:
    """Decide what the policy lets us do with a move: `kind` is counter | accept | walk_away."""
    level = policy.level
    if level == "L0":
        return Verdict("suggest", "L0: suggest only, nothing is sent without you", "buyer")
    if kind == "counter":
        if rounds_used >= min(policy.max_rounds, case.get("round_limit", policy.max_rounds)):
            return Verdict("approve", "round limit of the envelope reached", "buyer")
        if level == "L1":
            return Verdict("approve", "L1: every e-mail is approved before it is sent")
        return Verdict("auto", "inside the envelope")
    value = deal_value(case, terms or {}) if kind == "accept" else 0.0
    who = approver_for(policy, value)
    if kind == "accept" and who != "buyer":
        return Verdict("approve", f"deal value EUR {value:,.0f} needs the {who}", who)
    if level == "L3":
        return Verdict("auto", "inside the envelope")
    label = "accepting an offer" if kind == "accept" else "walking away"
    return Verdict("approve", f"{level}: {label} needs approval", who)

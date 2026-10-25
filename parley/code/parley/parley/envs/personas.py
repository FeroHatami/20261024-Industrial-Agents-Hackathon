"""Supplier personas for the simulator, chosen by the situation tags of the dossier (ADR-0003).

A persona fixes how hard a supplier holds (`hold`), how fast it concedes (`rate`), which verified arguments move
it (`claims`: fraction of its remaining room per claim kind) and the floor margin over its full cost.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Persona:
    name: str
    blurb: str
    margin: float  # floor = full cost x (1 + margin)
    rate: float  # share of the remaining room it concedes per round
    hold: float  # share of the room above its floor it insists on in round 1 (fades to 0 by round 5)
    open_up: float  # opening markup over the buyer's reference price (when the letter names no price)
    claims: dict = field(default_factory=dict)  # claim kind -> extra share of the room conceded when verified
    commit_bonus: float = 0.0  # extra concession for a longer contract (committed volume)
    refuses_index: bool = False
    pay_days: int | None = None  # its standard payment terms, if tighter than the master data
    voice: str = ""


PERSONAS = {
    p.name: p
    for p in (
        Persona(
            "cash_short",
            "Cash-short foundry: values payment days strongly",
            0.01,
            0.22,
            0.25,
            0.08,
            {"should_cost": 0.05, "scorecard": 0.05, "rival_offer": 0.10},
            pay_days=30,
            voice="Liquidity is tight for us right now; faster payment would really help.",
        ),
        Persona(
            "hedged",
            "Hedged distributor: index arguments are 'not our reality'",
            0.04,
            0.10,
            0.45,
            0.10,
            {"scorecard": 0.08, "notice": 0.10, "should_cost": 0.06, "rival_offer": 0.10},
            refuses_index=True,
            voice="Our inputs are hedged for the year; spot index moves are not our reality.",
        ),
        Persona(
            "frozen",
            "Frozen group: will not move price, moves terms",
            0.03,
            0.08,
            0.55,
            0.06,
            {"notice": 0.10, "rival_offer": 0.10, "should_cost": 0.05},
            voice="Group policy leaves little room on price; terms we can discuss.",
        ),
        Persona(
            "refocus",
            "Refocusing supplier: minimal movement",
            0.05,
            0.06,
            0.50,
            0.07,
            {"index": 0.04, "should_cost": 0.04, "scorecard": 0.04, "notice": 0.04, "rival_offer": 0.04},
            voice="We are focusing on our core customers; this quote is valid for a short time.",
        ),
        Persona(
            "naive",
            "Naive owner: index claims move it a lot",
            0.02,
            0.25,
            0.15,
            0.09,
            {"index": 0.30, "should_cost": 0.25, "scorecard": 0.10, "notice": 0.10, "rival_offer": 0.15},
            voice="We calculated this quickly; if the data says otherwise, we will look again.",
        ),
        Persona(
            "full_book",
            "Full order book: wants a commitment",
            0.06,
            0.10,
            0.40,
            0.08,
            {"index": 0.05, "should_cost": 0.05, "scorecard": 0.05, "notice": 0.05, "rival_offer": 0.05},
            commit_bonus=0.15,
            voice="Our capacity is booked out; a firm commitment from you would change the picture.",
        ),
        Persona(
            "free_capacity",
            "Free capacity: concedes on price for volume",
            0.01,
            0.25,
            0.20,
            0.08,
            {"rival_offer": 0.20, "scorecard": 0.05, "should_cost": 0.05},
            commit_bonus=0.10,
            voice="We have capacity to fill and would be glad to secure the volume.",
        ),
        Persona(
            "standard",
            "Standard supplier",
            0.03,
            0.15,
            0.30,
            0.08,
            {
                "index": 0.12,
                "should_cost": 0.12,
                "scorecard": 0.08,
                "notice": 0.10,
                "rival_offer": 0.12,
                "news": 0.04,
                "orders": 0.04,
            },
        ),
    )
}

# tag -> persona, in priority order
TAG_PERSONA = (
    ("cash_squeeze", "cash_short"),
    ("hedged_inputs", "hedged"),
    ("price_freeze", "frozen"),
    ("refocus", "refocus"),
    ("naive_costing", "naive"),
    ("full_capacity", "full_book"),
    ("free_capacity", "free_capacity"),
)


def persona_for_tags(tags) -> Persona:
    for tag, name in TAG_PERSONA:
        if tag in tags:
            return PERSONAS[name]
    return PERSONAS["standard"]

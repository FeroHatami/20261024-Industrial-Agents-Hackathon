import sqlite3

from engine.dossier import build_dossier, classify_tags, justified_index_change
from tests.conftest import KIT, make_case


def test_tags_from_the_briefing_text():
    tags = classify_tags("The supplier is short of cash and asks for payment within 10 days.")
    assert "cash_squeeze" in tags
    assert classify_tags("Owner wants to walk us through the cost breakdown.") == ["open_book"]


def test_news_topics_map_to_tags():
    assert classify_tags("", ["full_order_book", "credit_watch", "noise"]) == ["cash_squeeze", "full_capacity"]


def test_justified_index_change_is_weighted_by_cost_drivers():
    con = sqlite3.connect(f"file:{KIT / 'data' / 'world.sqlite'}?mode=ro", uri=True)
    try:
        pct = justified_index_change(con, "part:310010")
    finally:
        con.close()
    assert pct is not None and -5 < pct < 15


def test_dossier_uses_the_should_cost_row_for_a_real_part(facts):
    case = make_case()
    d = build_dossier(case, "sup:70110", 126.53, facts)
    assert d.full_cost == 132.64 and d.full_cost_estimated is False
    assert d.cost_fact_id == "cost:310010"  # the fact is this supplier's own plant, so it may be cited
    assert d.interest_rate == 0.08


def test_another_plants_fact_is_not_cited_to_this_supplier(facts):
    """sup:70510 has the plant row for part 350010 (244.39). CZ sup:70520 has its own row (221.47)."""
    case = make_case(parts=["part:350010"])
    own = build_dossier(case, "sup:70520", 239.55, facts)
    assert own.full_cost == 221.47 and own.cost_source == "plant" and own.cost_fact_id is None
    other = build_dossier(case, "sup:70510", 239.55, facts)
    assert other.full_cost == 244.39 and other.cost_fact_id == "cost:350010"


def test_a_supplier_without_its_own_row_gets_the_adjusted_generic_cost(facts):
    case = make_case(parts=["part:350010"])
    d = build_dossier(case, "sup:70340", 239.55, facts)  # DE, no own row: the generic German row
    assert d.cost_source == "adjusted" and d.cost_fact_id is None and d.full_cost_estimated


def test_dossier_estimates_the_cost_when_no_row_exists(facts):
    case = make_case(parts=["part:999999"])
    d = build_dossier(case, "sup:1", 100.0, facts)
    assert d.full_cost_estimated is True
    assert d.full_cost == round(126.53 * 0.85, 2)

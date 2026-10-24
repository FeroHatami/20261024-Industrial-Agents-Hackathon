from engine.claims import (
    Facts,
    index_change,
    library,
    limit,
    months_apart,
    notice_breach,
    rival_offer,
    scorecard_mean,
    should_cost,
)


def test_months_apart():
    assert months_apart("2025-08", "2026-08") == 12
    assert months_apart("2026-08", "2025-08") == 12


def test_index_change_over_twelve_months_is_verified():
    f = Facts(
        {
            "idx:PPI-X@2025-08": {"series": "PPI-X", "month": "2025-08", "value": 100.0},
            "idx:PPI-X@2026-08": {"series": "PPI-X", "month": "2026-08", "value": 103.7},
            "idx:OTHER@2026-08": {"series": "OTHER", "month": "2026-08", "value": 1.0},
        }
    )
    c = index_change(f, "PPI-X", data_end="2026-08")
    assert c.ok and c.figure == 3.7
    assert c.refs == ("idx:PPI-X@2025-08", "idx:PPI-X@2026-08")
    assert c.sentence.startswith("PPI-X changed +3.7% from 2025-08 to 2026-08")


def test_index_window_older_than_twelve_months_is_irrelevant():
    f = Facts(
        {
            "idx:OLD@2020-01": {"series": "OLD", "month": "2020-01", "value": 10.0},
            "idx:OLD@2020-12": {"series": "OLD", "month": "2020-12", "value": 12.0},
        }
    )
    assert index_change(f, "OLD", data_end="2026-08") is None


def test_unknown_id_is_never_claimed():
    f = Facts({"cost:1": {"unit_cost": 10.0}})
    assert should_cost(f, "cost:1").ok
    assert should_cost(Facts({}), "cost:1") is None
    assert should_cost(f, None) is None


def test_notice_breach_needs_the_letter_shorter_than_the_contract():
    f = Facts(
        {
            "doc:L1": {"supplier": "sup:1", "days": 30, "date": "2026-01-01"},
            "ctr:C1": {"supplier": "sup:1", "days": 90, "valid_from": "2025-01-01", "valid_to": "2027-01-01"},
        }
    )
    c = notice_breach(f, "sup:1", "doc:L1", "ctr:C1")
    assert c.ok and c.figure == 30.0 and c.refs == ("doc:L1", "ctr:C1")
    assert notice_breach(f, "sup:2", "doc:L1", "ctr:C1") is None


def test_scorecard_mean_uses_the_last_quarters():
    f = Facts(
        {
            f"sc:sup:1@2026Q{q}": {"supplier": "sup:1", "otd_pct": v, "quarter": f"2026Q{q}"}
            for q, v in [(1, 80.0), (2, 90.0), (3, 85.0)]
        }
    )
    c = scorecard_mean(f, "sup:1", quarters=2)
    assert c.ok and c.figure == 87.5


def test_library_skips_ids_already_cited(case, facts):
    cited = {"cost:310010"}
    found = library(facts, case, "sup:70110", cost_fact_id="cost:310010", used=frozenset(cited))
    assert all(not (set(c.refs) & cited) for c in found)


def test_real_data_should_cost_for_the_brandlhuber_part(case, facts):
    found = library(facts, case, "sup:70110", cost_fact_id="cost:310010")
    kinds = {c.kind for c in found}
    assert "should_cost" in kinds
    sc = next(c for c in found if c.kind == "should_cost")
    assert "EUR 132.64" in sc.sentence and sc.refs == ("cost:310010",)


def test_no_should_cost_claim_without_the_suppliers_own_plant(case, facts):
    """The fact cost:350010 belongs to another plant: it must not be cited to sup:70520."""
    found = library(facts, case, "sup:70520", cost_fact_id=None)
    assert all(c.kind != "should_cost" for c in found)


def test_rival_offer_is_cited_with_its_offer_id():
    c = rival_offer("offer:70120-2", 128.5, "HN volute casings")
    assert c.refs == ("offer:70120-2",) and "EUR 128.50" in c.sentence


def test_limit_caps_claims_per_message(case):
    many = [rival_offer(f"offer:{i}", 100 + i, "x") for i in range(5)]
    assert len(limit(many)) == 3

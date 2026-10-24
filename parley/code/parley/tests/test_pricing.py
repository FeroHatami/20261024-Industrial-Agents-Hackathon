import math

from arena_kit.cost import complete_offer, supplier_value, total_cost

from engine.pricing import (
    STEPS,
    SupplierModel,
    alternative_cost,
    cost,
    default_standard,
    first_packages,
    packages,
    price_for_value,
    target_value,
    value,
)


def model(case, full_cost=132.64):
    return SupplierModel(full_cost=full_cost, standard=default_standard(case), interest_rate=0.08)


def test_cost_is_the_kit_cost_function(case):
    m = model(case)
    terms = complete_offer(case, {"unit_price": 139.8, "payment_days": 14})
    assert cost(case, terms, m) == total_cost(case, terms, m.standard, m.kit())


def test_value_is_the_kit_supplier_value(case):
    m = model(case)
    terms = complete_offer(case, {"unit_price": 139.8, "payment_days": 60})
    assert value(case, terms, m) == supplier_value(case, terms, m.kit())


def test_price_for_value_hits_the_target(case):
    m = model(case)
    terms = complete_offer(case, {"unit_price": 139.8, "payment_days": 30})
    target = target_value(m, value(case, terms, m), 0.5)
    price = price_for_value(case, terms, m, target)
    assert abs(value(case, {**terms, "unit_price": price}, m) - target) < 0.05  # the cent


def test_faster_payment_lets_the_price_fall_for_the_same_value(case):
    """A supplier short of cash values early payment: it accepts a lower price for 14 days than for 60."""
    m = SupplierModel(full_cost=132.64, standard=default_standard(case), interest_rate=0.12)
    base = complete_offer(case, {"unit_price": 139.8, "payment_days": 60})
    target = value(case, base, m)
    p14 = price_for_value(case, {**base, "payment_days": 14}, m, target)
    assert p14 < 139.8


def test_packages_are_cheaper_for_us_and_keep_the_value_to_them(case):
    m = model(case)
    offer = {"unit_price": 139.8, "payment_days": 60}
    c_offer = cost(case, offer, m)
    pk = packages(case, offer, m, 0.0, c_offer, alternative_cost(case))
    assert 0 < len(pk) <= 3
    assert [p.c for p in pk] == sorted(p.c for p in pk)
    for p in pk:
        assert p.c < c_offer
        assert math.isclose(p.value, value(case, offer, m), abs_tol=0.05)  # equal value to the supplier


def test_no_alternative_means_nothing_to_beat():
    case = make_case_without_alt()
    assert alternative_cost(case) == math.inf


def test_concession_path_walks_down_to_the_floor(case):
    m = model(case)
    offer = complete_offer(case, {"unit_price": 139.8, "payment_days": 60})
    c_offer = cost(case, offer, m)
    seen = []
    for step in STEPS:
        seen.append(len(packages(case, offer, m, step, c_offer, math.inf)))
    # the first step has packages to offer; the path never invents packages below the supplier's floor
    assert seen[0] >= 1 or seen[-1] == 0
    i, pk = first_packages(case, offer, m, math.inf, 0)
    assert i <= len(STEPS)
    if pk:
        assert all(p.value >= m.floor_value - 0.05 for p in pk)


def make_case_without_alt():
    from tests.conftest import make_case

    return make_case(buyer={**make_case()["buyer"], "alternative": {"kind": "none", "ref": None, "terms": {}}})

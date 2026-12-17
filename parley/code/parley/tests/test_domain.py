import json

from arena_kit.cost import total_cost

from parley.core.domain import Case, Message, Policy
from parley.core.strategy import DEFAULT
from parley.envs.base import Environment
from tests.conftest import KIT, make_case


def _sim_cases():
    d = KIT / "starter-kit" / "arena_kit" / "sim_cases"
    return [json.loads(p.read_text()) for p in sorted(d.glob("S0*.json"))]


def test_case_round_trips_the_kit_sim_cases():
    cases = _sim_cases()
    assert len(cases) == 3
    for raw in cases:
        assert Case.from_kit(raw).to_kit() == raw


def test_case_to_kit_prices_like_the_dict():
    raw = make_case()
    terms = {"unit_price": 130.0, "payment_days": 30}
    assert total_cost(Case.from_kit(raw).to_kit(), terms) == total_cost(raw, terms)


def test_message_uses_from_alias():
    m = Message.model_validate({"from": "buyer", "body": "Hi", "term_sheets": [{"terms": {"unit_price": 1.0}}]})
    assert m.sender == "buyer" and m.term_sheets[0].terms["unit_price"] == 1.0
    assert m.message_id is None and m.created_at is not None


def test_policy_defaults_and_strategy_config():
    assert Policy().level == "L2"
    assert DEFAULT.steps == (0.5, 0.75, 0.9, 1.0)


def test_environment_protocol_has_the_five_methods():
    for name in ("open", "send", "attachment", "close", "threads"):
        assert hasattr(Environment, name)

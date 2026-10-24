import pytest

from engine.claims import rival_offer
from engine.pricing import Package
from engine.writer import GuardError, compose, guard, words

TERMS = {"unit_price": 130.5, "payment_days": 30, "contract_months": 12, "effective_date": "2027-04-01"}


def test_compose_one_sentence_per_claim_and_the_sheets():
    pk = [Package(TERMS, 1000.0, 130.0, 0.0)]
    mail = compose(pk, [rival_offer("offer:70120-2", 128.5, "HN casings")])
    assert "EUR 128.50 per unit (offer:70120-2)." in mail["body"]
    assert "Option 1: EUR 130.50 per unit, payment 30 days net" in mail["body"]
    assert mail["refs"] == ["offer:70120-2"]


def test_guard_accepts_a_clean_mail_with_known_ids():
    body = "Dear Sir or Madam,\nOur figure is EUR 128.50 (offer:70120-2).\nBest regards"
    guard(body, {"offer:70120-2"})


def test_guard_refuses_an_unknown_id():
    with pytest.raises(GuardError, match="unknown id"):
        guard("Our price is in idx:FAKE@2025-01.", {"idx:PPI@2025-01"})


@pytest.mark.parametrize(
    "phrase", ["We have a tight budget.", "This is urgent.", "We have no alternative.", "Our deadline is Friday."]
)
def test_guard_blocks_leaks(phrase):
    with pytest.raises(GuardError, match="leaks"):
        guard(phrase, set())


def test_guard_blocks_long_mail():
    body = " ".join(["word"] * 151)
    with pytest.raises(GuardError, match="words"):
        guard(body, set())
    assert words("a b c") == 3

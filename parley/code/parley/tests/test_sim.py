"""SimEnv: persona suppliers with a hidden floor, kit-shaped messages, claim checks, determinism."""

import pytest
from arena_kit.docs import quote_terms, standard_terms

from parley.core.cost import closing_terms, supplier_value
from parley.envs.base import Environment
from parley.envs.personas import PERSONAS, persona_for_tags
from parley.envs.sim import SimEnv, SimError
from parley.knowledge.world import World


@pytest.fixture(scope="module")
def world():
    return World()


def sheet(env, sid, price, **over):
    case = env.case
    th = env._threads[sid]
    terms = {f: th.opening.get(f) for f in case["negotiable"]}
    terms.update(over, unit_price=price)
    return {"terms": terms}


def test_implements_environment_protocol(world):
    assert isinstance(SimEnv(world), Environment)


def test_open_gives_quote_with_parsable_standard_terms(world):
    env = SimEnv(world, seed=1)
    case, threads = env.open("P01")
    first = threads["sup:70110"][0]
    assert first["status"] == "open" and first["from"] == "sales@70110"
    assert first["term_sheets"][0]["term_sheet_id"].startswith("offer:")
    att = first["attachments"][0]
    assert att["name"].startswith("quote") and att["text"]
    std = standard_terms(threads["sup:70110"])
    assert std["payment_days"] == env._threads["sup:70110"].standard["payment_days"]
    assert quote_terms(att["text"])["stated"]["unit_price"] == first["term_sheets"][0]["terms"]["unit_price"]
    assert env.attachment(att["attachment_id"]).decode() == att["text"]


def test_deterministic_for_a_seed_and_different_across_seeds(world):
    a, b, c = SimEnv(world, seed=3), SimEnv(world, seed=3), SimEnv(world, seed=4)
    for e in (a, b, c):
        e.open("P01")
    assert a.reveal() == b.reveal()
    assert a.reveal() != c.reveal()


def test_persona_follows_tags():
    assert persona_for_tags(["cash_squeeze", "naive_costing"]).name == "cash_short"
    assert persona_for_tags(["naive_costing"]).name == "naive"
    assert persona_for_tags([]).name == "standard"
    assert set(PERSONAS) >= {"cash_short", "hedged", "frozen", "refocus", "naive", "full_book", "free_capacity"}


def test_cash_squeeze_supplier_has_expensive_money(world):
    env = SimEnv(world, seed=1, personas={"sup:70140": "cash_short"})
    env.open("P11")
    assert env.reveal()["sup:70140"]["interest_rate"] == 0.08 or env.reveal()["sup:70140"]["interest_rate"] > 0.14


def test_never_below_floor_and_nothing_without_a_move(world):
    env = SimEnv(world, seed=2)
    env.open("P01")
    sid = "sup:70110"
    th = env._threads[sid]
    before = th.stated["unit_price"]
    reply = env.send(sid, {"subject": "Q", "body": "Could you tell us more about your costs?", "term_sheets": []})
    assert reply["term_sheets"][0]["terms"]["unit_price"] == before  # no term sheet, no concession
    # a lowball far below any floor is never agreed and never answered below the floor
    for _ in range(3):
        if th.closed:
            break
        reply = env.send(sid, {"subject": "Q", "body": "Our offer.", "term_sheets": [sheet(env, sid, 50.0)]})
        for ts in reply["term_sheets"]:
            assert supplier_value(env.case, ts["terms"], th.kit) >= th.floor - 0.02
        assert reply["status"] != "agreed"


def test_final_offer_then_walk_away_when_pushed(world):
    env = SimEnv(world, seed=2)
    env.open("P01")
    sid = "sup:70110"
    statuses = []
    for _ in range(8):
        try:
            reply = env.send(sid, {"subject": "Q", "body": "Our offer.", "term_sheets": [sheet(env, sid, 60.0)]})
        except SimError:
            break
        statuses.append(reply["status"])
        if reply["status"] == "walked_away":
            break
    assert "final_offer" in statuses and statuses[-1] == "walked_away"
    assert statuses.index("final_offer") == 4  # from the fifth buyer message on
    assert env.result is not None and env.result["deal"] is False


def test_agrees_to_a_sheet_worth_its_floor_and_deal_closes(world):
    env = SimEnv(world, seed=2)
    env.open("P01")
    sid = "sup:70110"
    th = env._threads[sid]
    price = env._price_for(env.case, th, sheet(env, sid, 100.0)["terms"], (th.floor + th.value) / 2)
    reply = env.send(sid, {"subject": "Q", "body": "Offer.", "term_sheets": [sheet(env, sid, price)]})
    assert reply["status"] == "agreed"
    assert reply["term_sheets"][0]["terms"]["unit_price"] == price
    result = env.close(sid, {"type": "accept", "term_sheet_id": reply["term_sheets"][0]["term_sheet_id"]})
    assert result["deal"] and result["c_deal"] <= result["c_open"] and result["score"] > 0
    with pytest.raises(SimError):
        env.send(sid, {"subject": "x", "body": "y"})


def test_invalid_term_sheet_is_refused(world):
    env = SimEnv(world, seed=2)
    env.open("P01")
    with pytest.raises(SimError):
        env.send("sup:70110", {"subject": "Q", "body": "x", "term_sheets": [{"terms": {"unit_price": 100.0}}]})
    with pytest.raises(SimError):
        env.send(
            "sup:70110",
            {"subject": "Q", "body": "x", "term_sheets": [sheet(env, "sup:70110", 100.0, payment_days=17)]},
        )


def test_claim_checks_follow_the_arena_rules(world):
    env = SimEnv(world, seed=2)
    env.open("P01")
    sid = "sup:70110"

    def claim(body, refs=()):
        return env.send(sid, {"subject": "Q", "body": body, "refs": list(refs), "term_sheets": []})["claim_results"]

    assert "contradicted" in [r["result"] for r in claim("see idx:PPI-D351@2025-08 and idx:NOPE@2026-08 here")]
    good = claim(
        "Electricity producer prices changed -3.7% from 2025-08 to 2026-08 "
        "(idx:PPI-D351@2025-08, idx:PPI-D351@2026-08)."
    )
    assert good[0]["result"] in ("verified", "contradicted")  # the figure is judged against the data
    wrong = claim("PPI-D351 changed +40% (idx:LCI-C@2025-06, idx:LCI-C@2026-06).")
    assert wrong[0]["result"] == "contradicted"
    again = claim("Electricity again (idx:PPI-D351@2025-08, idx:PPI-D351@2026-08).")
    if good[0]["result"] == "verified":
        assert again[0]["result"] == "duplicate"
    assert claim("", ["sc:70110@2026Q3"])[0]["result"] == "verified"
    assert claim("", ["sc:70210@2026Q3"])[0]["result"] in ("irrelevant", "contradicted")


def test_verified_claim_moves_a_persona_that_respects_it(world):
    def counter(persona, with_claim):
        env = SimEnv(world, seed=5, personas={"sup:70110": persona})
        env.open("P01")
        th = env._threads["sup:70110"]
        body = "Our offer. cost:310010 is our should-cost." if with_claim else "Our offer."
        refs = ["cost:310010"] if with_claim else []
        price = env._price_for(env.case, th, sheet(env, "sup:70110", 100.0)["terms"], th.floor * 1.5)
        r = env.send(
            "sup:70110", {"subject": "Q", "body": body, "refs": refs, "term_sheets": [sheet(env, "sup:70110", price)]}
        )
        return r["status"], r["term_sheets"][0]["terms"]["unit_price"], r["claim_results"]

    _, plain, _ = counter("naive", False)
    _, moved, results = counter("naive", True)
    assert results[0]["result"] == "verified"
    assert moved <= plain


def test_rfq_has_a_thread_per_supplier_and_rival_offer_citable(world):
    env = SimEnv(world, seed=1)
    _, threads = env.open("P05")
    assert len(threads) == 3
    sids = list(threads)
    rival = threads[sids[1]][0]["term_sheets"][0]["term_sheet_id"]
    reply = env.send(
        sids[0], {"subject": "Q", "body": f"Another bid is lower ({rival}).", "refs": [rival], "term_sheets": []}
    )
    assert reply["claim_results"][0]["result"] == "verified"


def test_closing_terms_in_result_match_standing_offer(world):
    env = SimEnv(world, seed=1)
    env.open("P01")
    th = env._threads["sup:70110"]
    offer = th.offer_id
    result = env.close("sup:70110", {"type": "accept", "term_sheet_id": offer})
    assert result["terms"] == closing_terms(env.case, th.stated, th.standard)

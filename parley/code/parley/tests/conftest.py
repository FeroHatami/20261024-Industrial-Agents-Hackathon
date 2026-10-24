"""Shared fixtures: a synthetic price-increase case in the arena's case-file shape, the real facts.json,
and an in-process arena-sim (the kit's simulator) on a free port with a clock the tests move by hand."""

import socket
import threading
import time
from pathlib import Path

import pytest

from engine.claims import Facts

KIT = Path(__file__).resolve().parents[3] / "resources" / "tacto-arena-kit"
FACTS_PATH = KIT / "data" / "facts.json"


def make_case(**overrides):
    case = {
        "case_id": "case:T01",
        "set": "practice",
        "type": "price_increase",
        "title": "Test casings: price increase",
        "briefing": "The supplier asks for +9.5 % from November.",
        "parts": ["part:310010"],
        "suppliers": ["sup:70110"],
        "negotiable": ["unit_price", "payment_days"],
        "fixed_terms": {
            "lead_time_days": 42,
            "volume_per_year": 1000,
            "contract_months": 12,
            "index_clause": None,
            "incoterm": "FCA",
            "tooling_eur": 0,
            "effective_date": "2027-04-01",
        },
        "term_options": {"payment_days": [14, 30, 60, 90]},
        "buyer": {
            "need_per_year": 1000,
            "horizon_years": 1,
            "current_unit_price": 126.53,
            "fallback_unit_price": 150.0,
            "interest_rate": 0.08,
            "reference_payment_days": 60,
            "need_lead_time_days": 42,
            "category_goal": "leverage",
            "fallback_risk_pct": 3,
            "index_risk_pct": 1,
            "late_cost_per_day": 200,
            "cost_per_defect": 50,
            "freight_eur_per_unit": {"EXW": 0.48, "FCA": 0.32, "DAP": 0.0},
            "index_paths": {"LCI-C": 0.027},
            "must_haves": [],
            "alternative": {"kind": "none", "ref": None, "terms": {}},
        },
        "round_limit": 10,
        "refs": [],
    }
    case.update(overrides)
    return case


@pytest.fixture
def case():
    return make_case()


@pytest.fixture(scope="session")
def facts():
    return Facts.load(FACTS_PATH)


@pytest.fixture
def sim():
    """arena-sim (the kit's simulator) on a free local port: (base_url, state, clock)."""
    pytest.importorskip("fastapi")
    import uvicorn
    from arena_kit.data import DataPackage
    from arena_kit.sim import Sim, create_app, load_cases

    class Clock:
        now = 1_000_000.0

        def __call__(self):
            return self.now

    clock = Clock()
    # the simulator checks cited IDs against the data package, as the arena does
    state = Sim(load_cases(), DataPackage(KIT / "data").facts, clock=clock)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(create_app(state), port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.01)
    yield f"http://127.0.0.1:{port}", state, clock
    server.should_exit = True
    thread.join()

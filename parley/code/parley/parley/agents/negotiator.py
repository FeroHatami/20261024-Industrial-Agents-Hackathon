"""The buyer agent: implements the kit's `decide(case, threads) -> {"supplier_id", "message"}`, so it runs
under the kit's `play` / `play_waves` unchanged.

Each decision, in order:
  1. Read the standing term sheets: C for each (kit cost function), must-haves, and the alternative.
  2. Pick the cheapest eligible sheet (must-haves kept, C below the alternative).
  3. Accept it when the supplier is `agreed` / `final_offer`, when we are at the last round, or when
     no further package can be priced above the supplier's floor.
  4. Otherwise answer the oldest pending thread with up to three equal-value packages (code prices
     them), citing verified claims, and keep every RFQ thread alive.
Every step writes an event with a one-line why.
"""

import time
from pathlib import Path

from arena_kit.docs import standard_terms

from ..core import claims as claim_lib
from ..core.claims import Facts
from ..core.cost import must_haves_ok
from ..core.guard import guard
from ..core.pricing import SupplierModel, alternative_cost, cost, default_standard, first_packages
from ..core.strategy import DEFAULT as CFG
from ..core.threads import latest, live_threads, moves_left, standing
from ..knowledge.dossier import build_dossier
from ..runtime.events import EventLog
from .writer import compose, llm_rewrite

DECIDE_BUDGET_S = CFG.decide_budget_s  # our own budget for one decision (the arena allows 60 s per message)
PRIORITY = {
    "price_increase": ("index", "should_cost", "notice", "scorecard"),
    "raw_material": ("index", "should_cost", "scorecard"),
    "renewal": ("notice", "should_cost", "scorecard"),
    "quality": ("scorecard", "should_cost", "notice"),
    "capacity": ("scorecard", "should_cost"),
}


def _buyer_count(events):
    return sum(m.get("from") == "buyer" for m in events)


def _supplier_status_count(events, status):
    return sum(m.get("from") != "buyer" and m.get("status") == status for m in events)


class Negotiator:
    def __init__(self, facts, *, run_dir=None, bus=None, db_path=None, provider=None):
        """`facts`: a claims.Facts (or a path to facts.json). `run_dir`: where each case's JSONL goes."""
        self.facts = facts if isinstance(facts, Facts) else Facts.load(facts)
        self.run_dir = Path(run_dir) if run_dir else None
        self.bus = bus
        self.db_path = db_path
        self.provider = provider  # optional LLM provider: it may rephrase our e-mails, never change a number
        self._logs, self._dossiers, self._seen = {}, {}, {}

    # -- bookkeeping ------------------------------------------------------------------------------

    def log(self, case):
        cid = case["case_id"]
        if cid not in self._logs:
            path = self.run_dir / f"{cid.split(':')[-1]}.jsonl" if self.run_dir else None
            self._logs[cid] = EventLog(path, self.bus)
        return self._logs[cid]

    def _model(self, case, sid, events, offer_price):
        key = (case["case_id"], sid)
        if key not in self._dossiers:
            d = build_dossier(case, sid, offer_price, self.facts, self.db_path)
            self._dossiers[key] = d
            self.log(case).emit("dossier_ready", case["case_id"], "; ".join(d.evidence), supplier=sid, tags=d.tags)
        d = self._dossiers[key]
        quoted = standard_terms(events)
        return d, SupplierModel(
            full_cost=d.full_cost,
            standard={**default_standard(case), **quoted},
            interest_rate=d.interest_rate,
            estimated=d.full_cost_estimated,
        )

    def _note_replies(self, case, threads):
        """Log each new supplier reply once, and any claim results the arena sent back."""
        log = self.log(case)
        for sid, events in threads.items():
            last = latest(events)
            mid = last.get("message_id")
            if mid and (case["case_id"], mid) not in self._seen:
                self._seen[(case["case_id"], mid)] = True
                sheet = (last.get("term_sheets") or [{}])[0].get("terms", {})
                log.emit(
                    "reply_received",
                    case["case_id"],
                    f"{sid} replied, status {last.get('status')}; standing EUR {sheet.get('unit_price')}",
                    supplier=sid,
                    status=last.get("status"),
                )
                if last.get("claim_results"):
                    log.emit(
                        "claim_results",
                        case["case_id"],
                        f"{sid} checked our claims: {', '.join(r['result'] for r in last['claim_results'])}",
                        supplier=sid,
                        results=last["claim_results"],
                    )

    # -- the decision -----------------------------------------------------------------------------

    def decide(self, case, threads):
        t0 = time.monotonic()
        decision = self._decide(case, threads)
        if (took := time.monotonic() - t0) > DECIDE_BUDGET_S:
            self.log(case).emit(
                "note", case["case_id"], f"decision took {took:.1f}s, over our {DECIDE_BUDGET_S}s budget"
            )
        return decision

    def _decide(self, case, threads):
        log, cid = self.log(case), case["case_id"]
        if not self._seen.get((cid, "_opened")):
            self._seen[(cid, "_opened")] = True
            log.emit(
                "case_opened",
                cid,
                f"{case.get('title')} ({case.get('type')}, goal {case['buyer'].get('category_goal')})",
            )
        self._note_replies(case, threads)

        alt_c = alternative_cost(case)
        live = live_threads(threads)
        quoting = [s for s in live if standing(threads[s])[1].get("unit_price") is not None]
        if not quoting:
            log.emit("walk_away", cid, "no supplier has a live price to work with")
            return {"supplier_id": live[0], "message": {"action": {"type": "walk_away"}}}

        state = {}  # sid -> (dossier, model, sheet_id, terms, c)
        for sid in quoting:
            sheet_id, terms = standing(threads[sid])
            d, model = self._model(case, sid, threads[sid], terms["unit_price"])
            state[sid] = (d, model, sheet_id, terms, cost(case, terms, model))
        eligible = {s: v for s, v in state.items() if v[4] < alt_c and self._must_haves(case, v[3], v[1])}
        cands = {s: round(v[4], 2) for s, v in state.items()}
        log.emit("candidates", cid, self._candidates_why(cands, eligible, alt_c), c_by_supplier=cands, c_alt=alt_c)

        best = min(eligible, key=lambda s: eligible[s][4]) if eligible else None
        if best:
            status = latest(threads[best]).get("status")
            # `final_offer` is its last word: take it. `agreed` only says it would take our terms, so we push
            # once more (the arena's own replays show the second round often lands lower); the second `agreed`
            # is taken. The last round always closes.
            agreed_twice = _supplier_status_count(threads[best], "agreed") >= 2
            if status == "final_offer" or (status == "agreed" and agreed_twice) or moves_left(case, threads[best]) <= 1:
                reason = {
                    "final_offer": "its last word (final offer)",
                    "agreed": "it agreed to our terms twice",
                }.get(status, "we are at the last round")
                return self._accept(case, threads, best, state, reason)

        # Oldest pending thread first: fewest of our messages so far, then the cheapest offer.
        order = sorted(quoting, key=lambda s: (_buyer_count(threads[s]), state[s][4]))
        for sid in order:
            if moves_left(case, threads[sid]) <= 0:
                continue
            d, model, sheet_id, terms, c_offer = state[sid]
            start = min(_buyer_count(threads[sid]), 3)
            _, pk = first_packages(case, terms, model, alt_c, start)
            if pk:
                return self._counter(case, threads, sid, pk, state)
        if best:
            return self._accept(case, threads, best, state, "no further package beats the supplier's floor")
        log.emit("walk_away", cid, "no offer is eligible and no package is left to price above the supplier's floor")
        return {"supplier_id": live[0], "message": {"action": {"type": "walk_away"}}}

    # -- pieces -----------------------------------------------------------------------------------

    @staticmethod
    def _must_haves(case, terms, model):
        return must_haves_ok(case, terms, model.standard)

    @staticmethod
    def _candidates_why(cands, eligible, alt_c):
        cheapest = min(cands, key=cands.get) if cands else None
        if not eligible:
            return f"no standing offer is eligible (alternative C {alt_c:,.0f} EUR)"
        return f"cheapest eligible offer {cheapest} at C {cands[cheapest]:,.0f} EUR (alternative {alt_c:,.0f})"

    def _accept(self, case, threads, sid, state, reason):
        sheet_id, terms = state[sid][2], state[sid][3]
        self.log(case).emit(
            "accept",
            case["case_id"],
            f"accept {sid} at C {state[sid][4]:,.0f} EUR: {reason}",
            supplier=sid,
            c=round(state[sid][4], 2),
            unit_price=terms.get("unit_price"),
        )
        return {"supplier_id": sid, "message": {"action": {"type": "accept", "term_sheet_id": sheet_id}}}

    def _counter(self, case, threads, sid, pk, state):
        cid = case["case_id"]
        claims = self._claims_for(case, threads, sid, state)
        mail = compose(pk, claims)
        mail["subject"] = _reply_subject(case, threads[sid])
        known = self._known_ids(case, threads)
        guard(mail["body"], known, mail["subject"])
        source = "template"
        if self.provider is not None:
            mail, source = llm_rewrite(self.provider, mail, pk, known, mail["subject"])
        message = {
            "subject": mail["subject"],
            "body": mail["body"],
            "term_sheets": [{"terms": p.terms} for p in pk],
            "refs": mail["refs"],
        }
        prices = ", ".join(f"{p.terms['unit_price']:.2f}" for p in pk)
        self.log(case).emit(
            "email_sent",
            cid,
            f"to {sid}: {len(pk)} equal-value packages (step {pk[0].step:.2f}), prices {prices}; "
            f"{len(claims)} verified claim(s); text by {source}",
            supplier=sid,
            writer=source,
            packages=[{"terms": p.terms, "c": round(p.c, 2), "value": p.value} for p in pk],
            claims=[{"sentence": c.sentence, "refs": list(c.refs)} for c in claims],
        )
        return {"supplier_id": sid, "message": message}

    def _claims_for(self, case, threads, sid, state):
        ptype = case.get("type", "")
        # Each data ID counts once per case; a rival's offer may be cited once to each bidder.
        used = {
            r
            for events in threads.values()
            for m in events
            if m.get("from") == "buyer"
            for r in m.get("refs") or []
            if not r.startswith("offer:")
        }
        used_rivals = {r for m in threads[sid] if m.get("from") == "buyer" for r in m.get("refs") or []}
        found = claim_lib.library(
            self.facts,
            case,
            sid,
            cost_fact_id=state[sid][0].cost_fact_id,
            used=used,
            priority=PRIORITY.get(ptype, ()),
        )
        rivals = self._rival_claims(case, sid, state)
        out = [c for c in found + rivals if not (set(c.refs) & used_rivals)]
        return claim_lib.limit(out)

    def _rival_claims(self, case, sid, state):
        """In an RFQ: a rival's standing quote, cited to a bidder whose offer is dearer (once per bidder)."""
        if case.get("type") != "rfq":
            return []
        mine = state[sid][3]["unit_price"]
        rivals = sorted(
            (v[3]["unit_price"], v[2], s) for s, v in state.items() if s != sid and v[3]["unit_price"] < mine
        )
        return [claim_lib.rival_offer(sheet, price, case["title"]) for price, sheet, _ in rivals[:1]]

    def _known_ids(self, case, threads):
        known = set(self.facts.with_case(case).f)
        for events in threads.values():
            for m in events:
                for sheet in m.get("term_sheets") or []:
                    if sheet.get("term_sheet_id"):
                        known.add(sheet["term_sheet_id"])
        return known


def _reply_subject(case, events):
    subject = latest(events).get("subject") or f"Re: {case.get('title', '')}"
    return subject[:300]


__all__ = ["Negotiator", "DECIDE_BUDGET_S"]

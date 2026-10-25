"""SimEnv: an in-process persona supplier per thread, built from the same world data as the dossier but with a
hidden floor (ADR-0003). It speaks the arena's message shape, so the negotiator runs against it unchanged.

Per thread: full cost = the dossier's should-cost x seeded noise (±4 %); floor value = full cost x (1 + persona
margin); the supplier's cost of money is 8 %, or 15-20 % when the dossier says `cash_squeeze`.
Rules: it never goes below its floor; it concedes nothing without a buyer term sheet; how much it concedes per
round depends on its persona, on how good our offer is and on verified claims its persona respects; it holds
firmer in early rounds, sends `final_offer` from round 5 and `walked_away` if pushed after that; it answers
`agreed` (our exact terms) once our sheet is worth at least its floor plus the share it still holds.
"""

import itertools
import math
import random
import re

from ..core.claims import month_index, months_apart
from ..core.cost import (
    closing_terms,
    complete_offer,
    cost_breakdown,
    must_haves_ok,
    score,
    supplier_value,
    total_cost,
)
from ..knowledge.cases import get_case
from ..knowledge.dossier import build_world_dossier
from ..knowledge.world import World
from . import sim_text
from .personas import PERSONAS, persona_for_tags

FINAL_ROUND = 5  # from this buyer message on the supplier sends its final offer
NOISE = 0.04
ID_RE = re.compile(r"\b(?:idx|quote|offer|sc|qn|po|cost|fc|news|doc|ctr):[\w.:@#/-]*\w")
PCT_RE = re.compile(r"([-+−]?\d+(?:[.,]\d+)?)\s?%")
KIND = {
    "idx": "index",
    "cost": "should_cost",
    "sc": "scorecard",
    "qn": "scorecard",
    "doc": "notice",
    "ctr": "notice",
    "quote": "rival_offer",
    "offer": "rival_offer",
    "po": "orders",
    "news": "news",
    "fc": "orders",
}
GRID = 25  # prices tried per option combination when estimating the best C a supplier would accept


class SimError(Exception):
    """A request the arena would refuse (422/409)."""


def _clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


class _Thread:
    """The hidden state of one simulated supplier."""

    def __init__(self, sid, key, name, persona, full_cost, rate, standard):
        self.sid, self.key, self.name, self.persona = sid, key, name, persona
        self.full_cost, self.rate, self.standard = full_cost, rate, standard
        self.floor = full_cost * (1 + persona.margin)
        self.kit = {
            "standard": standard,
            "interest_rate": rate,
            "usual_rate": 0.08,
            "full_cost": full_cost,
            "ppm": standard.get("ppm_commitment") or 0,
        }
        self.round = 0  # our messages so far
        self.n = 0  # supplier messages so far
        self.status = "open"
        self.closed = None
        self.offer_id = None
        self.stated = {}
        self.value = 0.0
        self.opening = {}
        self.opening_value = 0.0
        self.last_buyer_value = None
        self.messages = []


class SimEnv:
    """Environment over simulated suppliers. `case_ref` is a case id (built from the world) or a case dict."""

    def __init__(self, world=None, facts=None, seed=0, personas=None, voice=None):
        self.world = world or World()
        self.base_facts = facts or self.world.facts
        self.facts = self.base_facts
        self.seed = seed
        self.persona_override = personas or {}  # supplier id -> persona name
        self.voice = voice  # optional callable(text, persona) -> text; numbers are re-checked by the caller
        self.case = None
        self._threads = {}
        self._files = {}
        self._used = set()
        self.result = None

    # -- Environment protocol ---------------------------------------------------------------------

    def open(self, case_ref):
        case = case_ref if isinstance(case_ref, dict) else get_case(case_ref, self.world)
        self.case, self._threads, self._files, self._used, self.result = case, {}, {}, set(), None
        self.facts = self.base_facts.with_case(case)
        for i, sid in enumerate(case["suppliers"]):
            self._threads[sid] = self._start(case, sid, i)
        return case, self.threads()

    def threads(self):
        return {sid: [dict(m) for m in th.messages] for sid, th in self._threads.items()}

    def attachment(self, attachment_id):
        return self._files[attachment_id]["bytes"]

    def send(self, thread_id, message):
        self._assert_open()
        th = self._thread(thread_id)
        if message.get("action"):
            raise SimError("closing actions go through close()")
        if th.closed:
            raise SimError(f"the thread with {thread_id} has ended: {th.closed}")
        if th.round >= self.case.get("round_limit", 10):
            raise SimError("round limit reached: accept the standing offer or walk away")
        if len(message.get("body", "")) > 8000 or len(message.get("refs", [])) > 20:
            raise SimError("at most 8,000 characters and 20 refs")
        sheets = [self._check_sheet(th, ts.get("terms", {})) for ts in message.get("term_sheets") or []]
        if len(sheets) > 3:
            raise SimError("at most 3 term sheets")
        th.round += 1
        th.messages.append({**message, "from": "buyer", "thread_id": self._tid(th)})
        results, kinds = self._check_claims(th, message)
        reply = self._respond(th, sheets, results, kinds)
        if th.status == "walked_away":
            th.closed = "walked_away"
        if all(t.closed for t in self._threads.values()):
            self._end(None, "no_deal")
        return dict(reply)

    def close(self, thread_id, action):
        self._assert_open()
        if action.get("type") == "walk_away":
            self._end(None, "walked_away")
            return self.result
        if action.get("type") != "accept":
            raise SimError("action is {'type': 'accept', 'term_sheet_id': ...} or 'walk_away'")
        owner = next(
            (s for s, t in self._threads.items() if t.offer_id == action.get("term_sheet_id") and not t.closed),
            None,
        )
        if owner is None:
            raise SimError("not a standing offer in this session")
        th = self._threads[owner]
        self._mail(
            th,
            "agreed",
            th.stated,
            "Thank you for your order. Our order confirmation is attached.\n\n" + sim_text.signature(th.name),
            files=["order-confirmation.md"],
        )
        self._end(owner, "accepted")
        return self.result

    # -- hidden truth (bench / tests only) --------------------------------------------------------

    def reveal(self):
        """What the buyer cannot see: persona, true cost and floor per supplier."""
        return {
            sid: {
                "persona": th.persona.name,
                "full_cost": round(th.full_cost, 2),
                "floor_value": round(th.floor, 2),
                "interest_rate": round(th.rate, 3),
            }
            for sid, th in self._threads.items()
        }

    # -- setup ------------------------------------------------------------------------------------

    def _thread(self, sid):
        if sid not in self._threads:
            raise SimError(f"{sid} is not a supplier in this case")
        return self._threads[sid]

    def _assert_open(self):
        if self.case is None:
            raise SimError("no case is open")
        if self.result is not None:
            raise SimError("the session has ended")

    def _tid(self, th):
        return f"thread:{self.case['case_id'].split(':')[-1]}:{th.key}"

    def _standard(self, case, sid, persona):
        """The supplier's standard terms: its master data (payment, Incoterm, lead time), else the buyer's plan."""
        plan = closing_terms(case, {"unit_price": None})
        sup = self.world.supplier(sid) or {}
        freight = case["buyer"]["freight_eur_per_unit"]
        pay = sup.get("payment_days") or plan["payment_days"]
        if persona.pay_days:
            pay = min(pay, persona.pay_days)
        opts = case.get("term_options", {})
        negotiable = set(case["negotiable"])
        std = {
            "payment_days": pay,
            "incoterm": sup.get("incoterm") if sup.get("incoterm") in freight else plan["incoterm"],
            "lead_time_days": sup.get("standard_lead_time_days") or plan["lead_time_days"],
            "tooling_eur": 0,
            "ppm_commitment": max(opts["ppm_commitment"]) if "ppm_commitment" in negotiable else 0,
            "chargeback_eur_per_complaint": 0,
        }
        for f in ("payment_days", "lead_time_days", "incoterm"):
            if f in negotiable and opts.get(f) and std[f] not in opts[f]:
                std[f] = complete_offer(case, {"unit_price": 1.0, f: std[f]})[f]  # snapped to an allowed value
        return std

    def _start(self, case, sid, index):
        rng = random.Random(f"{self.seed}|{case['case_id']}|{sid}")
        d = build_world_dossier(self.world, case, sid, case["buyer"]["current_unit_price"], self.facts)
        persona = PERSONAS.get(self.persona_override.get(sid, ""), None) or persona_for_tags(d.tags)
        full_cost = d.full_cost * (1 + rng.uniform(-NOISE, NOISE))
        rate = rng.uniform(0.15, 0.20) if "cash_squeeze" in d.tags else 0.08
        name = (self.world.supplier(sid) or {}).get("name") or sid
        th = _Thread(sid, sid.split(":", 1)[1], name, persona, full_cost, rate, self._standard(case, sid, persona))
        th.dossier_tags = d.tags
        ref = case["buyer"].get("current_unit_price") or case["buyer"]["fallback_unit_price"] / 1.15
        asked = _asked_price(case) if case.get("type") == "price_increase" else None
        price = (asked or ref * (1 + persona.open_up)) * (1 + 0.02 * index)
        base = {f: th.standard[f] for f in case["negotiable"] if f in th.standard}
        terms = complete_offer(case, {**base, "unit_price": price})
        target = th.floor * 1.08  # it never opens with less than 8 % over its floor
        if self._value(case, th, terms) < target:
            terms["unit_price"] = self._price_for(case, th, terms, target)
        th.opening, th.opening_value = dict(terms), self._value(case, th, terms)
        th.value = th.opening_value
        th.stated = terms
        self._mail(
            th,
            "open",
            terms,
            sim_text.opening(name, terms, persona),
            files=["quote.md"],
            in_reply_to=None,
        )
        return th

    # -- supplier maths ---------------------------------------------------------------------------

    def _value(self, case, th, terms):
        return supplier_value(case, complete_offer(case, terms), th.kit)

    def _price_for(self, case, th, terms, target):
        """Unit price (rounded up to the cent) at which the supplier's value of the sheet is `target`."""
        terms = complete_offer(case, terms)
        p0 = terms["unit_price"]
        f0 = self._value(case, th, terms)
        slope = self._value(case, th, {**terms, "unit_price": p0 + 1.0}) - f0
        price = p0 + (target - f0) / slope
        return math.ceil(price * 100 - 1e-6) / 100

    def _check_sheet(self, th, terms):
        case = self.case
        if set(terms) != set(case["negotiable"]) or not (terms.get("unit_price") or 0) > 0:
            raise SimError(f"a term sheet carries exactly the negotiable fields {case['negotiable']}")
        for f, v in terms.items():
            options = case["term_options"].get(f)
            if f != "unit_price" and options and v not in options and v != th.standard.get(f):
                raise SimError(f"{f}={v!r} is not one of {options}")
        return terms

    # -- claims (the arena's rules, from brief/api.md "What counts") --------------------------------

    def _groups(self, message):
        ids = list(dict.fromkeys([*message.get("refs", []), *ID_RE.findall(message.get("body", ""))]))
        groups = {}
        for ref in ids:
            prefix = ref.split(":", 1)[0]
            if prefix == "idx":
                key = ("idx", ref.split(":", 1)[1].split("@")[0])
            elif prefix in ("sc", "qn"):
                key = ("sc",)
            elif prefix in ("doc", "ctr"):
                key = ("notice",)
            elif prefix == "po":
                key = ("po",)
            else:
                key = (ref,)
            groups.setdefault(key, []).append(ref)
        return list(groups.items())[:3]  # the arena checks at most three per message

    def _check_claims(self, th, message):
        results, kinds = [], []
        for i, (key, refs) in enumerate(self._groups(message)):
            kind = KIND[refs[0].split(":", 1)[0]]
            result = self._judge(th, key, refs, message.get("body", ""))
            if result == "verified":
                used_key = (th.key, tuple(refs)) if kind == "rival_offer" else tuple(refs)
                result = "duplicate" if used_key in self._used else "verified"
                self._used.add(used_key)
            results.append({"index": i, "result": result})
            kinds.append(kind)
        return results, kinds

    def _known(self, ref):
        if ref in self.facts.f:
            return True
        return ref.startswith("offer:") and any(t.offer_id == ref for t in self._threads.values())

    def _judge(self, th, key, refs, body):
        if not all(self._known(r) for r in refs):
            return "contradicted"
        facts = self.facts
        kind = key[0]
        if kind == "idx":
            return self._judge_index(refs, body)
        if kind == "sc":
            return "verified" if all(facts.get(r).get("supplier") == th.sid for r in refs) else "irrelevant"
        if kind == "notice":
            return "verified" if all(facts.get(r).get("supplier") == th.sid for r in refs) else "irrelevant"
        if kind == "po":
            parts = {facts.get(r).get("part") for r in refs}
            return (
                "verified" if len(refs) >= 2 and len(parts) == 1 and parts <= set(self.case["parts"]) else "irrelevant"
            )
        ref = refs[0]
        if ref.startswith("offer:"):
            return "irrelevant" if ref.startswith(f"offer:{th.key}-") else "verified"
        if ref.startswith("quote:"):
            return "verified" if ref in self.case.get("refs", []) else "irrelevant"
        row = facts.get(ref)
        if ref.startswith("cost:"):
            return "verified" if f"part:{ref.split(':')[1]}" in self.case["parts"] else "irrelevant"
        if ref.startswith("news:"):
            return "verified" if row.get("supplier") == th.sid else "irrelevant"
        return "verified" if row.get("part") in self.case["parts"] else "irrelevant"

    def _judge_index(self, refs, body):
        rows = sorted((self.facts.get(r) for r in refs), key=lambda r: r["month"])
        if len(rows) < 2:
            return "irrelevant"
        a, b = rows[0], rows[-1]
        data_end = self.facts.data_end()
        if months_apart(a["month"], b["month"]) > 12 or month_index(data_end) - month_index(b["month"]) > 12:
            return "irrelevant"
        true = (b["value"] / a["value"] - 1) * 100
        sentence = next((s for s in re.split(r"(?<=[.!?])\s+|\n", body) if refs[0] in s), "")
        m = PCT_RE.search(sentence.replace(refs[0], "").replace(refs[-1], ""))
        if m and abs(float(m.group(1).replace("−", "-").replace(",", ".")) - true) > 0.5:
            return "contradicted"
        return "verified"

    # -- the supplier's answer ----------------------------------------------------------------------

    def _respond(self, th, sheets, results, kinds):
        case, p = self.case, th.persona
        refused = False
        if not sheets:
            return self._answer(th, th.status, th.stated, results, kinds, kept=True)
        scored = sorted(((self._value(case, th, s), s) for s in sheets), key=lambda x: -x[0])
        v_best, best = scored[0]
        room = max(th.value - th.floor, 0.0)
        hold = p.hold * max(0.0, 1 - th.round / FINAL_ROUND)
        previous, th.last_buyer_value = th.last_buyer_value, v_best
        if v_best >= th.floor + hold * room - 1e-9 or v_best >= th.value - 1e-9:
            th.value = v_best
            return self._answer(th, "agreed", dict(best), results, kinds)
        if th.status == "final_offer":
            return self._answer(th, "walked_away", {}, results, kinds)
        room0 = max(th.opening_value - th.floor, 1e-6)
        edge = th.floor - 0.5 * room0
        q = _clamp((v_best - edge) / max(th.value - edge, 1e-6))
        bonus = 0.0
        for r, kind in zip(results, kinds, strict=False):
            if r["result"] == "verified":
                if kind == "index" and p.refuses_index:
                    refused = True
                    continue
                bonus += p.claims.get(kind, 0.0)
        if p.commit_bonus and any(
            (s.get("contract_months") or 0) > closing_terms(case, {}, th.standard)["contract_months"] for s in sheets
        ):
            bonus += p.commit_bonus
        conc = (p.rate * (0.4 + 0.6 * q) + min(bonus, 0.5)) * room
        if previous is not None and v_best <= previous + 1e-9:
            conc *= 0.25  # the same offer again: hardly a move
        final = th.round >= FINAL_ROUND
        target = th.floor if final else max(th.floor, th.value - conc)
        terms = {**best, "unit_price": self._price_for(case, th, best, target)}
        th.value = self._value(case, th, terms)
        return self._answer(th, "final_offer" if final else "open", terms, results, kinds, refused)

    def _answer(self, th, status, terms, results, kinds, refused=False, kept=False):
        shown = {} if kept or status == "walked_away" else terms
        text = sim_text.reply(th.name, status, shown, th.persona, results, kinds, refused)
        if self.voice:
            text = self.voice(text, th.persona)
        th.status = status
        if status != "walked_away":
            th.stated = dict(terms)
        files = ["quote.md"] if status in ("agreed", "final_offer") else []
        reply = self._mail(th, status, terms, text, files=files, results=results)
        return reply

    def _mail(self, th, status, terms, body, files=(), results=(), in_reply_to="__last__"):
        th.n += 1
        th.status = status
        sheets = []
        if status != "walked_away":
            th.offer_id = f"offer:{th.key}-{th.round}-{th.n}"
            sheets = [{"term_sheet_id": th.offer_id, "terms": dict(terms)}]
        prior = [m for m in th.messages if m.get("from") == "buyer"]
        msg = {
            "thread_id": self._tid(th),
            "message_id": f"msg:{th.key}-{th.round}-{th.n}",
            "in_reply_to": prior[-1].get("message_id") if prior and in_reply_to == "__last__" else None,
            "from": f"sales@{th.key}",
            "subject": f"Re: {self.case['title']}",
            "body": body,
            "refs": [],
            "action": None,
            "term_sheets": sheets,
            "status": status,
            "signals": {"reply_delay_days": 1, "validity_days": 14 if th.persona.name == "refocus" else 30},
            "claim_results": list(results),
            "missing_fields": sorted(set(self.case["negotiable"]) - set(terms)) if sheets else [],
            "attachments": [],
        }
        for fname in files:
            att = f"att:{th.key}-{th.round}-{th.n}-{fname.split('.')[0]}"
            title = self.case["title"]
            if fname.startswith("order"):
                text = sim_text.order_text(title, closing_terms(self.case, terms, th.standard))
            else:
                text = sim_text.quote_text(title, terms, th.standard, _fixed(self.case))
            self._files[att] = {"bytes": text.encode(), "text": text}
            msg["attachments"].append({"attachment_id": att, "name": fname, "type": "md", "text": text})
        th.messages.append(msg)
        return msg

    # -- the end ------------------------------------------------------------------------------------

    def _best_c(self, th):
        """The lowest C any package would reach if the supplier accepted at its floor value or above."""
        case = self.case
        fields = [f for f in case["negotiable"] if f != "unit_price"]
        options = [case["term_options"].get(f) or [th.opening.get(f)] for f in fields]
        best = math.inf
        for combo in itertools.islice(itertools.product(*options), 600):
            terms = {**th.opening, **dict(zip(fields, combo, strict=True))}
            if not must_haves_ok(case, terms, th.standard):
                continue
            lo = self._price_for(case, th, terms, th.floor)
            for i in range(GRID):
                price = round(lo * (1 + 0.02 * i), 2)
                best = min(best, total_cost(case, {**terms, "unit_price": price}, th.standard, th.kit))
        return best

    def _end(self, sup, reason):
        case, ths = self.case, self._threads
        c_open = min(total_cost(case, th.opening, th.standard, th.kit) for th in ths.values())
        c_best = min(self._best_c(th) for th in ths.values())
        alt = case["buyer"].get("alternative") or {}
        c_alt = total_cost(case, alt["terms"]) if alt.get("terms", {}).get("unit_price") else None
        r = {
            "ended": True,
            "deal": False,
            "end_reason": reason,
            "supplier_id": None,
            "offer_id": None,
            "terms": None,
            "c_open": c_open,
            "c_deal": None,
            "c_alt": c_alt,
            "c_best": c_best,
            "score": score(c_open, c_alt, c_best) if c_alt else 0.0,
            "must_haves_ok": None,
            "cost_breakdown": None,
        }
        if sup:
            th = ths[sup]
            t = closing_terms(case, th.stated, th.standard)
            r.update(
                deal=True,
                supplier_id=sup,
                offer_id=th.offer_id,
                terms=t,
                c_deal=total_cost(case, t, th.standard, th.kit),
                must_haves_ok=must_haves_ok(case, t),
                cost_breakdown=cost_breakdown(case, t, th.standard, th.kit),
            )
            r["score"] = score(c_open, r["c_deal"], c_best) if r["must_haves_ok"] else 0.0
        for th in ths.values():
            th.closed = th.closed or reason
        self.result = r


def _fixed(case):
    return {k: v for k, v in case.get("fixed_terms", {}).items() if v is not None}


def _asked_price(case):
    m = re.search(r"asks \+?[\d.]+ % \(EUR ([\d.]+)\)", case.get("briefing", ""))
    return float(m.group(1)) if m else None

"""The case builder. Case files are not in the data package, so we build them from the 19 trigger documents
(`documents` rows ending `-P01` ... `-P19`) and the world data, in the arena's case-file schema (brief/api.md), so
the kit's cost function runs on them unchanged. The kit's three simulator cases (S01-S03) are kept as they are.

Assumptions beyond the data (written down, not hidden):
  * fallback price = current price x 1.15 (the pattern of the kit's sim cases S01-S03)
  * freight per unit: EXW 3 %, FCA 2 %, DAP 0 of the current price (same pattern)
  * fallback and index risk follow the category goal; strategic/bottleneck goals carry a sustainable margin of 8 %
    and a relationship charge of 0.4 % of a year's spend per margin point (the brief gives no number)
"""

import json
import re
from pathlib import Path

from ..core.domain import Case
from .world import SNAPSHOT, World, canonical

KIT_SIM_CASES = (
    Path(__file__).resolve().parents[4] / "resources" / "tacto-arena-kit" / "starter-kit" / "arena_kit" / "sim_cases"
)
PAYMENT_OPTIONS = [14, 30, 45, 60, 90]
FALLBACK_FACTOR = 1.15
CATEGORY_GOAL = {
    "castings": "stabilise",
    "machined parts": "leverage",
    "sheet metal": "leverage",
    "seals": "secure_supply",
    "electrical": "stabilise",
    "C-parts": "routine",
    "raw material": "leverage",
}
RATES = {  # goal -> (fallback_risk_pct, index_risk_pct)
    "leverage": (3, 1),
    "routine": (5, 2),
    "quality_first": (4, 1),
    "secure_supply": (8, 2),
    "stabilise": (6, 2),
}
RELATIONSHIP_GOALS = {"stabilise", "secure_supply"}
TYPE_GOAL = {"quality": "quality_first", "capacity": "secure_supply", "bundling": "routine"}
TYPE_LABEL = {
    "price_increase": "price increase",
    "renewal": "framework renewal",
    "rfq": "RFQ",
    "quality": "quality escalation",
    "raw_material": "raw-material pricing",
    "capacity": "capacity squeeze",
    "bundling": "bundle",
}


def case_type(doc):
    subject = (doc.get("subject") or "").lower()
    if doc["kind"] == "rfq":
        return "rfq"
    if doc.get("asked_pct") is not None:
        return "price_increase"
    for key, t in (
        ("price basis and surcharge", "raw_material"),
        ("renewal", "renewal"),
        ("escalation", "quality"),
        ("capacity", "capacity"),
        ("one supplier for the kit", "bundling"),
    ):
        if key in subject:
            return t
    return "price_increase"


def _short(doc_id):
    return doc_id.rsplit("-", 1)[-1]  # P01


def _supplier_by_name(world, name):
    r = world.one("select id from suppliers where name = ? or name like ? order by id", name, f"{name}%")
    return canonical(r["id"]) if r else None


def _freight(price):
    return {"EXW": round(price * 0.03, 2), "FCA": round(price * 0.02, 2), "DAP": 0.0}


def _round10(x):
    return int(round(x, -1))


def _date_options(asked):
    opts = [asked, "2027-01-01", "2027-04-01", "2027-07-01"]
    return sorted({o for o in opts if o >= asked})


def _index_clause_options(world, part_id, base_month):
    drivers = sorted(world.cost_drivers(part_id), key=lambda d: -d["weight"])
    opts = [None]
    if drivers:
        d = drivers[0]
        opts.append(
            {
                "series": d["series_id"],
                "material_share": round(min(d["weight"] + 0.3, 0.9), 2),
                "deadband_pct": 2,
                "base_month": base_month,
            }
        )
    return opts


def _reference_price(world, pid):
    """What a part costs us when there is no price yet: the standard price, else the mean quote, else the
    should-cost (the category team's full cost) plus an assumed 12 % margin."""
    part = world.part(pid) or {}
    if part.get("standard_price"):
        return part["standard_price"]
    quotes = [q["unit_price_norm"] for q in world.quotes(pid) if q["unit_price_norm"]]
    if quotes:
        return round(sum(quotes) / len(quotes), 2)
    rows = world.should_cost(pid)
    if rows:
        return round(rows[0]["unit_cost"] / (rows[0]["price_unit"] or 1) * 1.12, 2)
    raise ValueError(f"no reference price for {pid}")


def build_case(world, doc_id):
    """The case for one trigger document (full id or `P01`)."""
    doc = (
        world.document(doc_id)
        if doc_id.startswith("doc:")
        else world.one("select * from documents where id like ?", f"%-{doc_id.split(':')[-1]}")
    )
    if not doc:
        raise KeyError(f"no trigger document {doc_id!r}")
    return build_case_from_doc(world, doc)


def build_case_from_doc(world, doc, text=None):
    """The case for a document row (a trigger letter, or a pasted e-mail turned into a row by `intake`)."""
    ctype = case_type(doc)
    short = _short(doc["id"])
    sid = canonical(doc["supplier_id"])
    parts = [p for p in (doc.get("part_ids") or "").split(";") if p]
    pid = parts[0]
    sup = world.supplier(sid)
    part = world.part(pid)
    text = text if text is not None else world.trigger_text(doc)
    category = part["category"]
    goal = TYPE_GOAL.get(ctype) or CATEGORY_GOAL.get(category, "leverage")
    suppliers = [sid]
    if ctype == "rfq":
        m = re.search(r"Invited:\s*(.+)", text)
        names = [n.strip() for n in (m.group(1).split(",") if m else [])]
        suppliers += [s for s in (_supplier_by_name(world, n) for n in names) if s and s not in suppliers]

    # -- the buyer's need and prices -------------------------------------------------------------------
    if ctype == "bundling":
        needs = [world.need_per_year(p, sid) for p in parts]
        need = sorted(needs)[len(needs) // 2]
        current = round(
            sum(world.current_price(p, sid) or (world.part(p) or {}).get("standard_price") or 0 for p in parts), 2
        )
    elif ctype == "rfq":
        m = re.search(r"Annual volume:\s*([\d.,]+)", text)
        need = int(re.sub(r"\D", "", m.group(1))) if m else world.need_per_year(pid)
        current = _reference_price(world, pid)
    else:
        need = world.need_per_year(pid, sid)
        current = world.current_price(pid, sid) or _reference_price(world, pid)
    horizon = 2 if ctype in ("rfq", "renewal", "raw_material", "capacity", "bundling") else 1
    lead = part["planned_lead_time_days"] or 42
    fb_risk, idx_risk = RATES[goal]
    contract = world.contract(sid)
    incoterm = "DAP" if ctype == "rfq" else ((contract or {}).get("incoterm") or (sup or {}).get("incoterm") or "FCA")

    # alternatives: the cheapest quote of another qualified source
    alt = {"kind": "none", "ref": None, "terms": {}}
    if ctype != "rfq":
        best = []  # the cheapest quote of another source, per part (a bundle needs one for every part)
        for p in parts if ctype == "bundling" else [pid]:
            quoted = [
                a for a in world.alternatives(p, exclude=suppliers) if a["quote"] and a["quote"]["unit_price_norm"]
            ]
            if quoted:
                best.append(min(quoted, key=lambda a: a["quote"]["unit_price_norm"])["quote"])
        if best and len(best) == (len(parts) if ctype == "bundling" else 1):
            q = best[0]
            alt = {
                "kind": "quote",
                "ref": q["id"],
                "terms": {
                    "unit_price": round(sum(b["unit_price_norm"] for b in best), 4),
                    "payment_days": q["payment_days"] or 30,
                    "lead_time_days": q["lead_time_days"] or lead,
                    "incoterm": q["incoterm"] or "DAP",
                },
            }

    buyer = {
        "need_per_year": need,
        "horizon_years": horizon,
        "current_unit_price": round(current, 2),
        "fallback_unit_price": round(current * FALLBACK_FACTOR, 2),
        "interest_rate": 0.08,
        "reference_payment_days": 60,
        "need_lead_time_days": lead,
        "category_goal": goal,
        "fallback_risk_pct": fb_risk,
        "index_risk_pct": idx_risk,
        "late_cost_per_day": 200,
        "cost_per_defect": 50,
        "freight_eur_per_unit": _freight(current),
        "index_paths": {},
        "must_haves": [],
        "alternative": alt,
    }
    if goal in RELATIONSHIP_GOALS:
        buyer["sustainable_margin_pct"] = 8
        buyer["relationship_eur_per_point"] = round(need * current * 0.004)

    # -- terms by case type -----------------------------------------------------------------------------
    fixed = {
        "lead_time_days": lead,
        "volume_per_year": need,
        "contract_months": round(12 * horizon),
        "index_clause": None,
        "incoterm": incoterm,
        "tooling_eur": 0,
    }
    options = {"payment_days": PAYMENT_OPTIONS}
    negotiable = ["unit_price", "payment_days"]
    base_month = None
    if ctype == "price_increase":
        eff = doc.get("effective_date") or "2027-01-01"
        negotiable.append("effective_date")
        options["effective_date"] = _date_options(eff)
    elif ctype == "renewal":
        negotiable += ["contract_months", "volume_per_year"]
        options["contract_months"] = [12, 24, 36]
        options["volume_per_year"] = sorted({_round10(need * 0.9), need, _round10(need * 1.1)})
    elif ctype == "rfq":
        negotiable += ["lead_time_days", "incoterm"]
        options["lead_time_days"] = sorted({max(7, lead - 21), lead - 14, lead - 7, lead, lead + 7})
        options["incoterm"] = ["EXW", "FCA", "DAP"]
    elif ctype == "quality":
        sc = world.scorecards(sid)
        ppm = sc[0]["ppm"] if sc else 1000
        negotiable += ["ppm_commitment", "chargeback_eur_per_complaint"]
        options["ppm_commitment"] = [250, 500, 1000, 2000]
        options["chargeback_eur_per_complaint"] = [0, 150, 300, 500]
        buyer["must_haves"] = [{"field": "ppm_commitment", "op": "<=", "value": 1000 if ppm > 1000 else 2000}]
    elif ctype == "raw_material":
        negotiable += ["index_clause", "contract_months"]
        base_month = (
            world.latest_index((world.cost_drivers(pid) or [{"series_id": "LCI-C"}])[0]["series_id"]) or (SNAPSHOT,)
        )[0]
        options["index_clause"] = _index_clause_options(world, pid, base_month)
        options["contract_months"] = [12, 24]
        for d in world.cost_drivers(pid):
            ch = world.index_change(d["series_id"])
            if ch:
                buyer["index_paths"][d["series_id"]] = round(ch["pct"] / 100, 3)
    elif ctype == "capacity":
        negotiable += ["lead_time_days", "contract_months"]
        options["lead_time_days"] = [lead - 7, lead, lead + 7, lead + 14]
        options["contract_months"] = [12, 24]
        buyer["must_haves"] = [{"field": "lead_time_days", "op": "<=", "value": lead + 14}]
    elif ctype == "bundling":
        negotiable += ["contract_months"]
        options["contract_months"] = [12, 24, 36]
    for f in negotiable:
        fixed.pop(f, None)

    title = f"{part['description']}: {TYPE_LABEL[ctype]}"
    if ctype == "bundling":
        title = f"{sup['name']}: one supplier for the kit"
    names = ", ".join((world.supplier(s) or {}).get("name", s) for s in suppliers)
    parts_txt = ", ".join(parts)
    briefing = (
        f"{(doc.get('subject') or '').strip()}. You buy {parts_txt} for Hollerau Pumpenwerke from {names}. "
        f"Need: {need} pc a year for {horizon} year(s). Category goal: {goal} ({category}). "
        f"Trigger: {doc['id']} ({doc['kind']}, {doc['date']})."
    )
    if doc.get("asked_pct") is not None:
        briefing += f" The supplier asks +{doc['asked_pct']} % (EUR {doc['asked_price']}) from {doc['effective_date']}."
    refs = (
        [f"sc:{sid.split(':')[-1]}@2026Q3", doc["id"]]
        + ([contract["id"]] if contract else [])
        + ([alt["ref"]] if alt["ref"] else [])
    )
    for d in world.cost_drivers(pid)[:3]:
        li = world.latest_index(d["series_id"])
        if li:
            refs.append(f"idx:{d['series_id']}@{li[0]}")
    case = {
        "case_id": f"case:{short}",
        "set": "practice",
        "type": ctype,
        "title": title,
        "briefing": briefing,
        "trigger_doc": doc["id"],
        "parts": parts,
        "suppliers": suppliers,
        "negotiable": negotiable,
        "fixed_terms": fixed,
        "term_options": options,
        "buyer": buyer,
        "round_limit": 10,
        "refs": refs,
    }
    return Case.from_kit(case).to_kit()


def kit_cases():
    out = []
    for p in sorted(KIT_SIM_CASES.glob("S0*.json")):
        out.append(Case.from_kit(json.loads(p.read_text())).to_kit())
    return out


def all_cases(world=None):
    world = world or World()
    return [build_case(world, d["id"]) for d in world.trigger_documents()] + kit_cases()


def write_cases(out_dir, world=None):
    """Write every case to `<out_dir>/<id>.json`; returns the paths."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for c in all_cases(world):
        p = out / f"{c['case_id'].split(':')[-1]}.json"
        p.write_text(json.dumps(c, indent=2, ensure_ascii=False))
        paths.append(p)
    return paths


def get_case(ref, world=None, cases_dir=None):
    """A case by `P01`, `case:P01`, `S01`... from the written files if present, else built on the fly."""
    short = ref.split(":")[-1]
    if cases_dir and (p := Path(cases_dir) / f"{short}.json").is_file():
        return json.loads(p.read_text())
    if short.startswith("S"):
        for c in kit_cases():
            if c["case_id"] == f"case:{short}":
                return c
        raise KeyError(ref)
    return build_case(world or World(), short)

"""Read-only access to the world: `world.sqlite`, `facts.json`, the letters and contracts.

Hygiene baked in (data/KNOWN_ISSUES.md): prices are normalised by `price_unit`; `sup:71999` is the old record of
`sup:70210`; an index series' latest value is its own latest month (series end in different months); both OTD
figures are kept (`otd_pct` against the requested date, `otd_confirmed_pct` against the first confirmed date).
"""

import sqlite3
import threading
from functools import cached_property
from pathlib import Path

from ..core.claims import Facts, month_index

REPO = Path(__file__).resolve().parents[4]
DATA = REPO / "resources" / "tacto-arena-kit" / "data"
SUPPLIER_ALIASES = {"sup:71999": "sup:70210"}
SNAPSHOT = "2026-09"  # the forecast snapshot the cases are built on


def canonical(supplier_id):
    return SUPPLIER_ALIASES.get(supplier_id, supplier_id)


class World:
    def __init__(self, data_dir=DATA):
        self.dir = Path(data_dir)
        self._local = threading.local()

    # -- plumbing ---------------------------------------------------------------------------------

    @property
    def db(self):
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(f"file:{self.dir / 'world.sqlite'}?mode=ro", uri=True)
            conn.row_factory = sqlite3.Row
            self._local.conn = conn
        return conn

    @cached_property
    def facts(self):
        return Facts.load(self.dir / "facts.json")

    def q(self, sql, *args):
        return [dict(r) for r in self.db.execute(sql, args).fetchall()]

    def one(self, sql, *args):
        r = self.db.execute(sql, args).fetchone()
        return dict(r) if r else None

    def read_text(self, rel):
        p = self.dir / rel
        return p.read_text(encoding="utf-8") if p.is_file() else ""

    # -- master data ------------------------------------------------------------------------------

    def supplier(self, sid):
        return self.one("select * from suppliers where id = ?", canonical(sid))

    def supplier_ids(self, sid):
        """The supplier's ids in the vendor master: the canonical one and its duplicates."""
        c = canonical(sid)
        return [c] + [a for a, t in SUPPLIER_ALIASES.items() if t == c]

    def part(self, pid):
        return self.one("select * from parts where id = ?", pid)

    def price_unit(self, pid):
        return (self.part(pid) or {}).get("price_unit") or 1

    def intel(self, sid):
        return self.one("select * from supplier_intel where supplier_id = ?", canonical(sid))

    def trigger_documents(self):
        return self.q("select * from documents where id glob '*-P[0-9][0-9]' order by substr(id, -3)")

    def document(self, doc_id):
        return self.one("select * from documents where id = ?", doc_id)

    # -- prices and demand ------------------------------------------------------------------------

    def current_price(self, pid, sid):
        """EUR per unit now: the latest price condition of this supplier and part, per price_unit."""
        r = self.one(
            "select price, price_unit, valid_from from price_conditions where part_id = ? and supplier_id = ? "
            "order by valid_from desc limit 1",
            pid,
            canonical(sid),
        )
        return round(r["price"] / (r["price_unit"] or 1), 4) if r else None

    def price_history(self, pid, sid):
        rows = self.q(
            "select valid_from, price, price_unit, basis from price_conditions where part_id = ? and supplier_id = ? "
            "order by valid_from",
            pid,
            canonical(sid),
        )
        return [{**r, "unit_price": round(r["price"] / (r["price_unit"] or 1), 4)} for r in rows]

    def need_per_year(self, pid, sid=None):
        """Forecast of the next 12 months at the snapshot, times the supplier's quota (all of it without one)."""
        f = self.one(
            "select qty_next_12m from forecasts where part_id = ? and snapshot_month = ?",
            pid,
            SNAPSHOT,
        ) or self.one("select qty_next_12m from forecasts where part_id = ? order by snapshot_month desc", pid)
        qty = f["qty_next_12m"] if f else 0
        quota = 100
        if sid:
            s = self.one("select quota_pct from sourcing where part_id = ? and supplier_id = ?", pid, canonical(sid))
            quota = s["quota_pct"] if s and s["quota_pct"] else 100
        return round(qty * quota / 100)

    def alternatives(self, pid, exclude=()):
        """Qualified or active sources of a part other than `exclude`, with their latest quote (per unit)."""
        out = []
        for s in self.q("select * from sourcing where part_id = ? order by status, supplier_id", pid):
            sid = canonical(s["supplier_id"])
            if sid in map(canonical, exclude):
                continue
            quote = self.latest_quote(pid, sid)
            out.append({**s, "supplier_id": sid, "quote": quote})
        return out

    def quotes(self, pid, sid=None):
        """Every quote of a part, including those without an RFQ (`rfq_id IS NULL`), newest first."""
        sql = "select * from quotes where part_id = ?"
        args = [pid]
        if sid:
            sql += " and supplier_id in (%s)" % ",".join("?" * len(self.supplier_ids(sid)))
            args += self.supplier_ids(sid)
        rows = self.q(sql + " order by quote_date desc, id desc", *args)
        for r in rows:
            r["unit_price_norm"] = round(r["unit_price"] / (r["price_unit"] or 1), 4) if r["unit_price"] else None
        return rows

    def quotes_by_supplier_without_part(self, sid):
        """Quotes of this supplier on any part that carry a remark (the situation hints sit there)."""
        ids = self.supplier_ids(sid)
        return self.q(
            "select * from quotes where supplier_id in (%s) and remarks != '' and remarks is not null"
            % ",".join("?" * len(ids)),
            *ids,
        )

    def latest_quote(self, pid, sid):
        qs = self.quotes(pid, sid)
        return qs[0] if qs else None

    # -- indices ----------------------------------------------------------------------------------

    def index_series(self, series):
        return {
            r["month"]: r["value"] for r in self.q("select month, value from index_values where series_id = ?", series)
        }

    def latest_index(self, series):
        """(month, value) of a series' own latest month."""
        v = self.index_series(series)
        if not v:
            return None
        m = max(v)
        return m, v[m]

    def index_change(self, series, since_month=None):
        """% change from `since_month` (or 12 months before the latest) to the series' latest month."""
        v = self.index_series(series)
        if not v:
            return None
        later = max(v)
        if since_month is None or since_month not in v:
            cands = [m for m in v if 0 < month_index(later) - month_index(m) <= 12]
            if not cands:
                return None
            since_month = min(cands)
        return {
            "series": series,
            "from": since_month,
            "to": later,
            "pct": (v[later] / v[since_month] - 1) * 100,
            "ids": (f"idx:{series}@{since_month}", f"idx:{series}@{later}"),
        }

    def cost_drivers(self, pid):
        return self.q("select series_id, weight from cost_drivers where part_id = ?", pid)

    # -- supplier situation -----------------------------------------------------------------------

    def contract(self, sid):
        ids = self.supplier_ids(sid)
        c = self.one(
            "select * from contracts where supplier_id in (%s) order by valid_to desc" % ",".join("?" * len(ids)),
            *ids,
        )
        if not c:
            return None
        c["clauses"] = self.q("select * from contract_clauses where contract_id = ? order by id", c["id"])
        return c

    def scorecards(self, sid):
        """Rolling scorecards, newest first, with both OTD figures."""
        ids = self.supplier_ids(sid)
        return self.q(
            "select * from scorecards where supplier_id in (%s) order by quarter desc" % ",".join("?" * len(ids)), *ids
        )

    def quality_notifications(self, sid, pid=None):
        ids = self.supplier_ids(sid)
        sql = "select * from quality_notifications where supplier_id in (%s)" % ",".join("?" * len(ids))
        args = list(ids)
        if pid:
            sql += " and part_id = ?"
            args.append(pid)
        return self.q(sql + " order by qn_date desc", *args)

    def late_payments(self, sid):
        """Our invoices to this supplier that were paid after the due date (or are still open past it)."""
        ids = self.supplier_ids(sid)
        marks = ",".join("?" * len(ids))
        rows = self.q(
            f"select count(*) n, sum(case when paid_date > due_date then 1 else 0 end) late, "
            f"avg(case when paid_date > due_date then julianday(paid_date) - julianday(due_date) end) avg_days "
            f"from invoices where supplier_id in ({marks}) and paid_date is not null",
            *ids,
        )[0]
        return {"invoices": rows["n"], "late": rows["late"] or 0, "avg_days_late": round(rows["avg_days"] or 0, 1)}

    def negotiation_history(self, sid, pid=None):
        ids = self.supplier_ids(sid)
        sql = "select * from negotiation_history where supplier_id in (%s)" % ",".join("?" * len(ids))
        args = list(ids)
        if pid:
            sql += " and part_id = ?"
            args.append(pid)
        return self.q(sql + " order by date desc", *args)

    def should_cost(self, pid):
        return self.q("select * from should_cost where part_id = ? order by id", pid)

    def news(self, sid):
        ids = self.supplier_ids(sid)
        return self.q(
            "select * from news where supplier_id in (%s) and topic != 'noise' order by date desc"
            % ",".join("?" * len(ids)),
            *ids,
        )

    def notes(self, sid):
        """The situation notes (`-M1..-M6`) and the trigger letter of a supplier, as (file, text)."""
        num = canonical(sid).split(":")[-1]
        out = []
        for p in sorted((self.dir / "correspondence").glob(f"*-{num}-M[0-9].md")):
            out.append((p.name, p.read_text(encoding="utf-8")))
        return out

    def trigger_text(self, doc):
        return self.read_text(doc["file"]) if doc and doc.get("file") else ""

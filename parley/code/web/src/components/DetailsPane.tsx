import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { History, PlayCircle, X } from "lucide-react";
import { api } from "../api";
import type { CaseDetail, ThreadChat } from "../types";
import { eur, eurUnit, FIELD_LABELS, fieldValue, titleCase } from "../lib/format";
import { Card, Chip, Skeleton } from "./ui";
import { CostBar } from "./TermSheetCard";

const TAG_TONE: Record<string, "red" | "amber" | "green" | "blue" | "violet" | "slate"> = {
  cash_squeeze: "red",
  below_cost_already: "red",
  we_pay_late: "amber",
  price_freeze: "violet",
  hedged_inputs: "violet",
  refocus: "slate",
  naive_costing: "green",
  full_capacity: "amber",
  free_capacity: "green",
  open_book: "blue",
};

const TAG_HELP: Record<string, string> = {
  cash_squeeze: "Supplier is short of cash — payment days are worth a lot to them.",
  hedged_inputs: "Supplier hedged its inputs — index arguments won't land.",
  price_freeze: "Group policy freezes prices; look at payment, lead time, call-offs.",
  refocus: "Supplier is refocusing; expect minimal movement.",
  naive_costing: "Supplier costs with a spreadsheet — data arguments move them.",
  full_capacity: "Order book is full; they want a commitment.",
  free_capacity: "Spare capacity; they trade price for volume.",
  open_book: "Supplier is willing to open its books.",
  we_pay_late: "We pay this supplier late — expect it to come up.",
  below_cost_already: "Our current price is already below their estimated full cost.",
};

export function SavingsCard({ d }: { d: CaseDetail }) {
  const f = d.figures;
  const rows: [string, number | null, string?][] = [
    ["Opening C (their first offer)", f.c_open],
    ["Standing / deal C", f.c_now],
    ["Our alternative", f.c_alt],
    ["Best estimate (sim)", f.c_best],
  ];
  const score = f.score;
  return (
    <Card title="Savings" className="space-y-3">
      <div>
        <div className="text-3xl font-bold tabular-nums text-emerald-600" data-testid="saved">
          {f.saved_eur != null ? eur(f.saved_eur) : "–"}
        </div>
        <div className="text-xs text-slate-500">
          saved vs their opening offer{f.saved_pct != null ? ` (${f.saved_pct.toFixed(1)} %)` : ""}
        </div>
      </div>
      <dl className="space-y-1.5 text-sm">
        {rows.map(([k, v]) => (
          <div key={k} className="flex items-center justify-between">
            <dt className="text-slate-500">{k}</dt>
            <dd className="font-medium tabular-nums text-slate-900">{v != null ? eur(v) : "–"}</dd>
          </div>
        ))}
      </dl>
      {score != null && (
        <div>
          <div className="mb-1 flex justify-between text-xs text-slate-500">
            <span>Score</span>
            <span className="font-semibold text-slate-800">{(score * 100).toFixed(0)} / 100</span>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-slate-100">
            <div className="h-full rounded-full bg-emerald-500" style={{ width: `${Math.max(0, Math.min(1, score)) * 100}%` }} />
          </div>
        </div>
      )}
    </Card>
  );
}

function CaseFileCard({ d }: { d: CaseDetail }) {
  const cf = d.case_file;
  const b = cf.buyer;
  const alt = b.alternative;
  const rows: [string, string][] = [
    ["Need", `${b.need_per_year.toLocaleString("en-IE")} pc / year`],
    ["Horizon", `${b.horizon_years} year${b.horizon_years > 1 ? "s" : ""}`],
    ["Current price", eurUnit(b.current_unit_price)],
    ["Fallback price", eurUnit(b.fallback_unit_price)],
    ["Category goal", titleCase(b.category_goal)],
    ["Alternative", alt?.kind === "none" ? "none" : `${alt?.kind ?? "–"}${alt?.terms?.unit_price ? ` @ ${eurUnit(alt.terms.unit_price as number)}` : ""}`],
  ];
  return (
    <Card title="Case file">
      <dl className="space-y-1.5 text-sm">
        {rows.map(([k, v]) => (
          <div key={k} className="flex justify-between gap-3">
            <dt className="text-slate-500">{k}</dt>
            <dd className="text-right font-medium text-slate-900">{v}</dd>
          </div>
        ))}
      </dl>
      <div className="mt-3 text-xs text-slate-500">Negotiable</div>
      <div className="mt-1 flex flex-wrap gap-1">
        {cf.negotiable.map((n) => (
          <Chip key={n}>{FIELD_LABELS[n] ?? n}</Chip>
        ))}
      </div>
      {Object.keys(cf.term_options ?? {}).length > 0 && (
        <div className="mt-3 space-y-0.5 text-xs text-slate-500">
          {Object.entries(cf.term_options).map(([k, v]) => (
            <div key={k}>
              <span className="font-medium text-slate-600">{FIELD_LABELS[k] ?? k}:</span> {v.map((x) => fieldValue(k, x)).join(" · ")}
            </div>
          ))}
        </div>
      )}
      <div className="mt-3 text-xs text-slate-500">Must-haves</div>
      <div className="mt-1 text-sm text-slate-800">
        {b.must_haves.length === 0 ? "None" : <code className="text-xs">{JSON.stringify(b.must_haves)}</code>}
      </div>
    </Card>
  );
}

function DossierCard({ d }: { d: CaseDetail }) {
  const ds = d.dossier;
  if (!ds) return null;
  return (
    <Card title="Dossier">
      <div className="flex flex-wrap gap-1.5" data-testid="dossier-tags">
        {ds.tags.length === 0 && <span className="text-sm text-slate-500">No situation tags</span>}
        {ds.tags.map((t) => (
          <Chip key={t} tone={TAG_TONE[t] ?? "slate"} title={`${TAG_HELP[t] ?? ""}\n${ds.tag_evidence?.[t] ?? ""}`.trim()}>
            {t.replace(/_/g, " ")}
          </Chip>
        ))}
      </div>
      {ds.full_cost != null && (
        <p className="mt-3 text-sm text-slate-700">
          Estimated full cost <b>{eurUnit(ds.full_cost)}</b> / unit
          {ds.justified_index_pct != null && (
            <>
              , index-justified change <b>{ds.justified_index_pct > 0 ? "+" : ""}{ds.justified_index_pct.toFixed(1)} %</b>
            </>
          )}
        </p>
      )}
      <ul className="mt-3 space-y-1.5">
        {ds.evidence.slice(0, 8).map((e, i) => (
          <li key={i} className="rounded-lg bg-slate-50 px-2.5 py-1.5 text-xs leading-snug text-slate-700">
            {e}
          </li>
        ))}
      </ul>
    </Card>
  );
}

function MemoryCard({ supplierId }: { supplierId: string }) {
  const q = useQuery({ queryKey: ["memory", supplierId], queryFn: () => api.memory(supplierId) });
  return (
    <Card title="Supplier memory">
      {q.isLoading ? (
        <Skeleton className="h-8 w-full" />
      ) : (q.data ?? []).length === 0 ? (
        <p className="text-sm text-slate-500">No earlier cases with this supplier.</p>
      ) : (
        <ul className="space-y-2">
          {(q.data ?? []).map((m, i) => (
            <li key={i} className="flex items-start gap-2 text-sm">
              <History size={14} className="mt-0.5 text-slate-400" />
              <span>
                <b>{m.case_id.replace("case:", "")}</b> · {m.outcome}
                <span className="block text-xs text-slate-500">{m.summary}</span>
              </span>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

export function DetailsPane({ thread, onClose }: { thread: ThreadChat; onClose: () => void }) {
  const q = useQuery({ queryKey: ["case", thread.case_id], queryFn: () => api.caseDetail(thread.case_id) });
  const d = q.data;
  return (
    <aside className="flex h-full w-[360px] shrink-0 flex-col border-l border-line bg-sidebar" aria-label="Details">
      <header className="flex items-center justify-between border-b border-line bg-white px-4 py-3">
        <h3 className="text-sm font-semibold text-slate-900">Details</h3>
        <button aria-label="Close details" onClick={onClose} className="rounded-lg p-1 text-slate-500 hover:bg-slate-100">
          <X size={18} />
        </button>
      </header>
      <div className="scroll-thin flex-1 space-y-3 overflow-y-auto p-3">
        {!d ? (
          <>
            <Skeleton className="h-40 w-full" />
            <Skeleton className="h-52 w-full" />
          </>
        ) : (
          <>
            <SavingsCard d={d} />
            {d.figures.breakdown && Object.keys(d.figures.breakdown).length > 0 && (
              <Card title="Standing offer — where the cost comes from">
                <CostBar breakdown={d.figures.breakdown} />
              </Card>
            )}
            <DossierCard d={d} />
            <CaseFileCard d={d} />
            <MemoryCard supplierId={thread.supplier_id} />
            {d.run_id && (
              <Link
                to={`/replay/${d.run_id}`}
                className="flex items-center justify-center gap-2 rounded-xl border border-line bg-white py-2.5 text-sm font-semibold text-brand-700 shadow-card hover:bg-brand-50"
              >
                <PlayCircle size={16} /> Replay this run
              </Link>
            )}
          </>
        )}
      </div>
    </aside>
  );
}

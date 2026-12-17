import { useState } from "react";
import { ChevronDown, ChevronUp } from "lucide-react";
import type { TermSheet } from "../types";
import { BREAKDOWN_LABELS, eur, FIELD_LABELS, fieldValue } from "../lib/format";

const SEGMENT_COLORS = [
  "bg-indigo-400",
  "bg-sky-400",
  "bg-emerald-400",
  "bg-amber-400",
  "bg-rose-400",
  "bg-violet-400",
  "bg-teal-400",
  "bg-orange-400",
];

export function CostBar({ breakdown }: { breakdown: Record<string, number> }) {
  const parts = Object.entries(breakdown).filter(([, v]) => v > 0);
  const total = parts.reduce((a, [, v]) => a + v, 0) || 1;
  return (
    <div>
      <div className="flex h-2.5 w-full overflow-hidden rounded-full bg-slate-100" role="img" aria-label="Cost breakdown">
        {parts.map(([k, v], i) => (
          <div
            key={k}
            className={SEGMENT_COLORS[i % SEGMENT_COLORS.length]}
            style={{ width: `${(v / total) * 100}%` }}
            title={`${BREAKDOWN_LABELS[k] ?? k}: ${eur(v)}`}
          />
        ))}
      </div>
      <ul className="mt-2 space-y-1">
        {parts.map(([k, v], i) => (
          <li key={k} className="flex items-center justify-between text-xs text-slate-600">
            <span className="flex items-center gap-1.5">
              <span className={`h-2 w-2 rounded-full ${SEGMENT_COLORS[i % SEGMENT_COLORS.length]}`} />
              {BREAKDOWN_LABELS[k] ?? k}
            </span>
            <span className="tabular-nums">{eur(v)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function TermSheetCard({
  sheet,
  label,
  highlight,
  compact,
}: {
  sheet: TermSheet;
  label?: string;
  highlight?: boolean;
  compact?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const rows = Object.entries(sheet.terms);
  const hasBreakdown = Object.keys(sheet.breakdown ?? {}).length > 0;
  return (
    <div
      data-testid="term-sheet-card"
      className={`rounded-xl border bg-white text-left shadow-card ${highlight ? "border-brand-500 ring-2 ring-brand-100" : "border-line"} ${compact ? "p-2.5" : "p-3"}`}
    >
      <div className="mb-2 flex items-center justify-between gap-2">
        <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label ?? "Term sheet"}</span>
        {highlight && (
          <span className="rounded-full bg-brand-50 px-2 py-0.5 text-[11px] font-semibold text-brand-700">Standing offer</span>
        )}
      </div>
      <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
        {rows.map(([k, v]) => (
          <div key={k} className="contents">
            <dt className="text-slate-500">{FIELD_LABELS[k] ?? k.replace(/_/g, " ")}</dt>
            <dd className={`text-right tabular-nums ${k === "unit_price" ? "font-semibold text-slate-900" : "text-slate-800"}`}>
              {fieldValue(k, v)}
            </dd>
          </div>
        ))}
      </dl>
      {sheet.c != null && (
        <div className="mt-3 flex items-end justify-between border-t border-line pt-2">
          <span className="text-xs text-slate-500">Total cost C</span>
          <span className="text-xl font-bold tabular-nums text-slate-900">{eur(sheet.c)}</span>
        </div>
      )}
      {hasBreakdown && sheet.c != null && (
        <>
          <button
            onClick={(e) => {
              e.stopPropagation();
              setOpen((o) => !o);
            }}
            className="mt-1 inline-flex items-center gap-1 text-xs font-medium text-brand-600 hover:text-brand-700"
            aria-expanded={open}
          >
            {open ? <ChevronUp size={14} /> : <ChevronDown size={14} />} Cost breakdown
          </button>
          {open && (
            <div className="mt-2">
              <CostBar breakdown={sheet.breakdown} />
            </div>
          )}
        </>
      )}
    </div>
  );
}

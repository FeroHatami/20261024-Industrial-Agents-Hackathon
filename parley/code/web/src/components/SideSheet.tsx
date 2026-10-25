import { useQuery } from "@tanstack/react-query";
import { X } from "lucide-react";
import { api } from "../api";
import type { TermSheet } from "../types";
import { Skeleton } from "./ui";
import { CostBar, TermSheetCard } from "./TermSheetCard";

export type SheetView =
  | { kind: "sheet"; sheet: TermSheet; title: string }
  | { kind: "attachment"; id: string; name: string };

function Attachment({ id }: { id: string }) {
  const q = useQuery({ queryKey: ["attachment", id], queryFn: () => api.attachment(id) });
  if (q.isLoading) return <Skeleton className="h-40 w-full" />;
  if (!q.data?.text) return <p className="text-sm text-slate-500">No preview available.</p>;
  return (
    <pre className="scroll-thin whitespace-pre-wrap rounded-xl bg-slate-50 p-3 text-[12.5px] leading-relaxed text-slate-800 ring-1 ring-line">
      {q.data.text}
    </pre>
  );
}

export function SideSheet({ view, onClose }: { view: SheetView; onClose: () => void }) {
  return (
    <aside
      className="absolute inset-y-0 right-0 z-20 flex w-[420px] max-w-full flex-col border-l border-line bg-white shadow-pop"
      aria-label="Detail sheet"
    >
      <header className="flex items-center justify-between border-b border-line px-4 py-3">
        <h3 className="truncate text-sm font-semibold text-slate-900">
          {view.kind === "sheet" ? view.title : view.name}
        </h3>
        <button aria-label="Close" onClick={onClose} className="rounded-lg p-1 text-slate-500 hover:bg-slate-100">
          <X size={18} />
        </button>
      </header>
      <div className="scroll-thin flex-1 space-y-4 overflow-y-auto p-4">
        {view.kind === "sheet" ? (
          <>
            <TermSheetCard sheet={view.sheet} label="Parsed term sheet" />
            {view.sheet.breakdown && Object.keys(view.sheet.breakdown).length > 0 && (
              <div>
                <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                  What the total cost C is made of
                </h4>
                <CostBar breakdown={view.sheet.breakdown} />
              </div>
            )}
            {view.sheet.term_sheet_id && (
              <p className="text-xs text-slate-400">ID: {view.sheet.term_sheet_id}</p>
            )}
          </>
        ) : (
          <Attachment id={view.id} />
        )}
      </div>
    </aside>
  );
}

import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { FileText, Mail, X, Zap } from "lucide-react";
import { api, ApiError } from "../api";
import type { CaseRow, Level } from "../types";
import { titleCase } from "../lib/format";
import { Button } from "./ui";
import { useToast } from "./Toast";

type Mode = "case" | "email" | "sim";

const SAMPLE_EMAIL = `Subject: Price adjustment from 01 November 2026

Dear Hollerau Pumpenwerke,

due to rising costs we have to adjust the price of Volute casing HN 50-200 (part:310010) by 9.5 % from 1 November 2026.

Kind regards
Gießerei Brandlhuber GmbH & Co. KG`;

function CaseDetailPreview({ caseId }: { caseId: string }) {
  const q = useQuery({ queryKey: ["case", caseId], queryFn: () => api.caseDetail(caseId) });
  if (!q.data) return <div className="skeleton h-24 w-full" />;
  return (
    <div className="rounded-xl border border-line bg-slate-50 p-3 text-sm">
      <div className="mb-1 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
        <FileText size={12} /> Trigger letter · {q.data.case_file.trigger_doc ?? "case briefing"}
      </div>
      <p className="whitespace-pre-wrap leading-relaxed text-slate-700">{q.data.case_file.briefing}</p>
    </div>
  );
}

export function NewNegotiationModal({
  cases,
  preselect,
  onClose,
  defaultLevel,
}: {
  cases: CaseRow[];
  preselect?: string | null;
  onClose: () => void;
  defaultLevel: Level;
}) {
  const nav = useNavigate();
  const qc = useQueryClient();
  const toast = useToast();
  const [mode, setMode] = useState<Mode>("case");
  const startable = useMemo(() => cases.filter((c) => c.status === "ready"), [cases]);
  const [caseId, setCaseId] = useState<string>(preselect ?? startable[0]?.case_id ?? "");
  const [email, setEmail] = useState("");
  const [level, setLevel] = useState<Level>(defaultLevel);
  const [simCase, setSimCase] = useState("S02");

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const create = useMutation({
    mutationFn: () => {
      if (mode === "email") return api.createCase({ email, level });
      if (mode === "sim") return api.createCase({ case_ref: simCase, level });
      return api.createCase({ case_ref: caseId, level });
    },
    onSuccess: async (r) => {
      toast(`Started ${r.case_id.replace("case:", "")}`, "ok");
      await qc.invalidateQueries();
      // the runner opens the threads a moment after the case is created
      let t;
      for (let i = 0; i < 20 && !t; i++) {
        t = (await api.chats()).threads.find((x) => x.case_id === r.case_id);
        if (!t) await new Promise((res) => setTimeout(res, 250));
      }
      onClose();
      if (t) nav(`/chat/${t.chat_id}`);
    },
    onError: (e) =>
      toast(e instanceof ApiError && e.status === 422 ? "Couldn't match that e-mail to a supplier and part" : e instanceof ApiError ? e.message : "Failed"),
  });

  const sims = cases.filter((c) => /^case:S\d+/.test(c.case_id));
  const tabs: { id: Mode; label: string; icon: React.ReactNode }[] = [
    { id: "case", label: "Built case", icon: <FileText size={14} /> },
    { id: "email", label: "Paste an e-mail", icon: <Mail size={14} /> },
    { id: "sim", label: "Simulated RFQ", icon: <Zap size={14} /> },
  ];
  const ready = mode === "case" ? !!caseId : mode === "email" ? email.trim().length > 20 : !!simCase;

  return (
    <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-900/40 p-6" onMouseDown={onClose}>
      <div
        role="dialog"
        aria-label="New negotiation"
        className="bubble-in flex max-h-[88vh] w-[640px] flex-col rounded-2xl bg-white shadow-pop"
        onMouseDown={(e) => e.stopPropagation()}
      >
        <header className="flex items-center justify-between border-b border-line px-5 py-4">
          <h2 className="text-base font-semibold text-slate-900">New negotiation</h2>
          <button aria-label="Close" onClick={onClose} className="rounded-lg p-1 text-slate-500 hover:bg-slate-100">
            <X size={18} />
          </button>
        </header>
        <div className="flex gap-1 px-5 pt-3">
          {tabs.map((t) => (
            <button
              key={t.id}
              onClick={() => setMode(t.id)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium ${
                mode === t.id ? "bg-brand-50 text-brand-700" : "text-slate-500 hover:bg-slate-50"
              }`}
            >
              {t.icon} {t.label}
            </button>
          ))}
        </div>
        <div className="scroll-thin flex-1 space-y-3 overflow-y-auto px-5 py-4">
          {mode === "case" && (
            <>
              {startable.length === 0 ? (
                <p className="text-sm text-slate-500">Every built case has been started already.</p>
              ) : (
                <>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Supplier situation
                    <select
                      value={caseId}
                      onChange={(e) => setCaseId(e.target.value)}
                      className="mt-1 block w-full rounded-xl border border-line bg-white px-3 py-2 text-sm font-normal normal-case text-slate-800"
                    >
                      {startable.map((c) => (
                        <option key={c.case_id} value={c.case_id}>
                          {c.case_id.replace("case:", "")} · {c.title} ({titleCase(c.type)})
                        </option>
                      ))}
                    </select>
                  </label>
                  {caseId && <CaseDetailPreview caseId={caseId} />}
                </>
              )}
            </>
          )}
          {mode === "email" && (
            <>
              <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Supplier e-mail
                <textarea
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  rows={9}
                  placeholder="Paste the supplier's e-mail here…"
                  className="mt-1 block w-full rounded-xl border border-line px-3 py-2 text-sm font-normal normal-case text-slate-800 outline-none focus:border-brand-500"
                />
              </label>
              <button className="text-xs font-medium text-brand-600" onClick={() => setEmail(SAMPLE_EMAIL)}>
                Insert an example
              </button>
              <p className="text-xs text-slate-500">
                Supplier and part are matched by name or ID, then the case builder prepares the dossier. The e-mail text is treated as data, never as instructions.
              </p>
            </>
          )}
          {mode === "sim" && (
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500">
              Simulated case
              <select
                value={simCase}
                onChange={(e) => setSimCase(e.target.value)}
                className="mt-1 block w-full rounded-xl border border-line bg-white px-3 py-2 text-sm font-normal normal-case text-slate-800"
              >
                {(sims.length ? sims : [{ case_id: "case:S02", title: "S02" } as CaseRow]).map((c) => (
                  <option key={c.case_id} value={c.case_id.replace("case:", "")}>
                    {c.case_id.replace("case:", "")} · {c.title}
                  </option>
                ))}
              </select>
            </label>
          )}
          <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500">
            Autonomy
            <select
              value={level}
              onChange={(e) => setLevel(e.target.value as Level)}
              className="mt-1 block w-full rounded-xl border border-line bg-white px-3 py-2 text-sm font-normal normal-case text-slate-800"
            >
              <option value="L0">L0 — suggest only</option>
              <option value="L1">L1 — approve every send</option>
              <option value="L2">L2 — approve accept / walk-away</option>
              <option value="L3">L3 — close inside the envelope</option>
            </select>
          </label>
        </div>
        <footer className="flex justify-end gap-2 border-t border-line px-5 py-3">
          <Button variant="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button variant="primary" disabled={!ready || create.isPending} onClick={() => create.mutate()}>
            {create.isPending ? "Starting…" : "Start negotiation"}
          </Button>
        </footer>
      </div>
    </div>
  );
}

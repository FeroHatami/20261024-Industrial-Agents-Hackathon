import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { CheckCircle2, Inbox } from "lucide-react";
import { api } from "../api";
import { eurUnit } from "../lib/format";
import { Button, Empty, Skeleton } from "../components/ui";
import { useDecide } from "../components/ChatPane";

export function ApprovalsView() {
  const nav = useNavigate();
  const q = useQuery({ queryKey: ["approvals", "all"], queryFn: () => api.approvals("all"), refetchInterval: 5000 });
  const decide = useDecide();
  const rows = q.data ?? [];
  const pending = rows.filter((r) => r.status === "pending");
  const done = rows.filter((r) => r.status !== "pending");
  const verb = { accept: "Accept offer", walk: "Walk away", send: "Send e-mail" } as Record<string, string>;
  return (
    <div className="scroll-thin flex-1 overflow-y-auto bg-canvas p-8">
      <h1 className="text-xl font-bold text-slate-900">Approvals</h1>
      <p className="mb-6 text-sm text-slate-500">Moves the agent holds until a person decides — enforced by the policy envelope, not by the UI.</p>
      {q.isLoading ? (
        <Skeleton className="h-32 w-full max-w-3xl" />
      ) : pending.length === 0 ? (
        <div className="max-w-3xl rounded-xl border border-line bg-white shadow-card">
          <Empty icon={<CheckCircle2 size={40} />} title="Nothing waiting" hint="When the agent needs your OK, the request lands here." />
        </div>
      ) : (
        <div className="max-w-3xl space-y-3">
          {pending.map((a) => (
            <div key={a.id} data-testid="approval-row" className="rounded-xl border border-violet-200 bg-white p-4 shadow-card">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="text-sm font-semibold text-slate-900">
                    {verb[a.kind] ?? a.kind}
                    {typeof a.payload.terms?.unit_price === "number" ? ` at ${eurUnit(a.payload.terms.unit_price)}` : ""}
                  </div>
                  <button
                    className="text-xs font-medium text-brand-600 hover:underline"
                    onClick={async () => {
                      const chats = await api.chats();
                      const t = chats.threads.find((x) => x.case_id === a.case_id);
                      if (t) nav(`/chat/${t.chat_id}`);
                    }}
                  >
                    {a.case_title ?? a.case_id}
                  </button>
                  <p className="mt-1 text-sm text-slate-600">{a.reason}</p>
                  {a.approver && <p className="mt-0.5 text-xs text-slate-400">Approver: {a.approver}</p>}
                </div>
                <div className="flex shrink-0 gap-2">
                  <Button variant="success" disabled={decide.isPending} onClick={() => decide.mutate({ id: a.id, decision: "approve" })}>
                    Approve
                  </Button>
                  <Button variant="danger" disabled={decide.isPending} onClick={() => decide.mutate({ id: a.id, decision: "reject" })}>
                    Reject
                  </Button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
      {done.length > 0 && (
        <>
          <h2 className="mb-2 mt-8 text-sm font-semibold text-slate-700">Decided</h2>
          <div className="max-w-3xl divide-y divide-line rounded-xl border border-line bg-white shadow-card">
            {done.map((a) => (
              <div key={a.id} className="flex items-center justify-between px-4 py-2.5 text-sm">
                <span className="text-slate-700">
                  <Inbox size={13} className="mr-1.5 inline text-slate-400" />
                  {verb[a.kind] ?? a.kind} · {a.case_title ?? a.case_id}
                </span>
                <span className={a.status === "approved" ? "text-emerald-600" : "text-slate-500"}>{a.status}</span>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

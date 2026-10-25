import { useState, type ReactNode } from "react";
import { Bot, Brain, CheckCheck, ChevronDown, ChevronUp, FileText, Search, Sparkles, UserCheck } from "lucide-react";
import type { ApprovalItem, EmailItem, NoteItem, ReasoningItem, SystemItem, TermSheet } from "../types";
import { clock, eurUnit } from "../lib/format";
import { TermSheetCard } from "./TermSheetCard";
import { ClaimChips } from "./ClaimChips";
import { Button } from "./ui";

export type Opener = (view: { kind: "sheet"; sheet: TermSheet; title: string } | { kind: "attachment"; id: string; name: string }) => void;

export function EmailBubble({ item, supplier, onOpen }: { item: EmailItem; supplier: string; onOpen: Opener }) {
  const mine = item.direction === "out";
  const [expanded, setExpanded] = useState(false);
  const longBody = item.body.length > 520;
  const body = !longBody || expanded ? item.body : item.body.slice(0, 520) + "…";
  const lastSheetIdx = item.term_sheets.length - 1;
  return (
    <div className={`bubble-in flex ${mine ? "justify-end" : "justify-start"}`} data-testid={`email-${item.direction}`}>
      <div
        className={`max-w-[78%] min-w-[260px] rounded-2xl border px-3.5 py-2.5 shadow-card ${
          mine ? "rounded-br-md border-mine-line bg-mine" : "rounded-bl-md border-line bg-white"
        }`}
      >
        <div className="mb-1 flex items-center justify-between gap-3 text-[11px] text-slate-500">
          <span className="font-medium">{mine ? "Parley (buyer)" : supplier}</span>
          <span>{item.status === "final_offer" ? "Final offer" : ""}</span>
        </div>
        <div className="mb-1 text-sm font-semibold text-slate-900">{item.subject}</div>
        <div className="whitespace-pre-wrap text-[13.5px] leading-relaxed text-slate-800">{body}</div>
        {longBody && (
          <button className="mt-1 text-xs font-medium text-brand-600" onClick={() => setExpanded((e) => !e)}>
            {expanded ? "Show less" : "Show full e-mail"}
          </button>
        )}
        {item.term_sheets.length > 0 && (
          <div className={`mt-3 grid gap-2 ${item.term_sheets.length > 1 ? "grid-cols-1 lg:grid-cols-2" : ""}`}>
            {item.term_sheets.map((s, i) => (
              <div
                key={i}
                role="button"
                tabIndex={0}
                className="cursor-pointer"
                onClick={() =>
                  onOpen({
                    kind: "sheet",
                    sheet: s,
                    title: item.term_sheets.length > 1 ? `Option ${i + 1} · ${item.subject}` : item.subject,
                  })
                }
                onKeyDown={(e) => e.key === "Enter" && onOpen({ kind: "sheet", sheet: s, title: item.subject })}
              >
                <TermSheetCard
                  sheet={s}
                  label={item.term_sheets.length > 1 ? `Option ${i + 1}` : mine ? "Our proposal" : "Their offer"}
                  highlight={!mine && !!s.standing && i === lastSheetIdx}
                  compact
                />
              </div>
            ))}
          </div>
        )}
        {item.attachments.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-2">
            {item.attachments.map((a) => (
              <button
                key={a.id}
                onClick={() => onOpen({ kind: "attachment", id: a.id, name: a.name })}
                className="inline-flex items-center gap-2 rounded-lg border border-line bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
              >
                <FileText size={14} className="text-brand-600" />
                {a.name}
                <span className="uppercase text-slate-400">{a.type}</span>
              </button>
            ))}
          </div>
        )}
        {mine && <ClaimChips claims={item.claims} />}
        <div className="mt-1.5 flex items-center justify-end gap-1 text-[11px] text-slate-400">
          {clock(item.ts)}
          {mine && <CheckCheck size={14} className={item.status ? "text-sky-500" : "text-slate-300"} />}
        </div>
      </div>
    </div>
  );
}

const AGENT_ICON: Record<string, ReactNode> = {
  Analyst: <Search size={12} />,
  Researcher: <Sparkles size={12} />,
  Strategist: <Brain size={12} />,
  Writer: <Bot size={12} />,
};

export function ReasoningBubble({ item }: { item: ReasoningItem }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="bubble-in flex justify-center">
      <div className="max-w-[80%] rounded-2xl bg-slate-200/70 px-3 py-1.5 text-center text-xs text-slate-600" data-testid="reasoning">
        <button className="inline-flex items-center gap-1.5 text-left" onClick={() => setOpen((o) => !o)} aria-expanded={open}>
          <span className="inline-flex items-center gap-1 font-semibold text-slate-700">
            {AGENT_ICON[item.agent]} {item.agent}
          </span>
          <span className={open ? "" : "line-clamp-2"}>{item.text.replace(/^(Analyst|Strategist|Researcher|Writer):\s*/, "")}</span>
          {open ? <ChevronUp size={12} className="shrink-0" /> : <ChevronDown size={12} className="shrink-0" />}
        </button>
        {open && (
          <pre className="scroll-thin mt-1.5 max-h-56 overflow-auto rounded-lg bg-white/70 p-2 text-left text-[11px] leading-snug text-slate-700">
            {JSON.stringify(item.data, null, 2)}
          </pre>
        )}
      </div>
    </div>
  );
}

export function SystemNote({ item }: { item: SystemItem | NoteItem }) {
  const isNote = item.type === "note";
  return (
    <div className="bubble-in flex justify-center">
      <span
        className={`rounded-full px-3 py-1 text-[11px] font-medium shadow-card ${isNote ? "bg-amber-50 text-amber-800" : "bg-white/90 text-slate-500"}`}
      >
        {isNote ? "Note to agent: " : ""}
        {item.text}
      </span>
    </div>
  );
}

const KIND_TITLE = { accept: "Accept offer", walk: "Walk away", send: "Send e-mail" } as const;

export function ApprovalCard({
  item,
  onDecide,
  busy,
}: {
  item: ApprovalItem;
  onDecide: (id: number, decision: "approve" | "reject") => void;
  busy?: boolean;
}) {
  const t = item.summary.terms ?? {};
  const price = typeof t.unit_price === "number" ? eurUnit(t.unit_price) : null;
  const pending = item.status === "pending";
  return (
    <div className="bubble-in flex justify-center">
      <div
        data-testid="approval-card"
        className={`w-[min(520px,90%)] rounded-2xl border bg-white p-4 shadow-card ${pending ? "border-violet-300 ring-2 ring-violet-100" : "border-line"}`}
      >
        <div className="mb-1 flex items-center gap-2 text-sm font-semibold text-slate-900">
          <UserCheck size={16} className="text-violet-600" />
          {KIND_TITLE[item.kind]}
          {price ? ` at ${price}` : ""} — {pending ? "needs approval" : item.status}
        </div>
        <p className="text-sm text-slate-600">{item.reason}</p>
        {item.summary.subject && <p className="mt-1 text-xs text-slate-500">Subject: {item.summary.subject}</p>}
        {item.approver && pending && (
          <p className="mt-1 text-xs text-slate-500">Approver: {item.approver}</p>
        )}
        {pending ? (
          <div className="mt-3 flex gap-2">
            <Button variant="success" disabled={busy} onClick={() => onDecide(item.approval_id, "approve")}>
              Approve
            </Button>
            <Button variant="danger" disabled={busy} onClick={() => onDecide(item.approval_id, "reject")}>
              Reject
            </Button>
          </div>
        ) : (
          <p className="mt-2 text-xs text-slate-500">
            {item.status === "approved" ? "Approved" : "Rejected"}
            {item.decided_by ? ` by ${item.decided_by}` : ""}
            {item.note ? ` — ${item.note}` : ""}
          </p>
        )}
      </div>
    </div>
  );
}

export function TypingIndicator({ label }: { label: string }) {
  return (
    <div className="flex justify-center" data-testid="typing">
      <div className="inline-flex items-center gap-2 rounded-full bg-white/90 px-3 py-1.5 text-xs text-slate-500 shadow-card">
        <span className="flex gap-0.5">
          <span className="typing-dot h-1.5 w-1.5 rounded-full bg-slate-500" />
          <span className="typing-dot h-1.5 w-1.5 rounded-full bg-slate-500" />
          <span className="typing-dot h-1.5 w-1.5 rounded-full bg-slate-500" />
        </span>
        {label}
      </div>
    </div>
  );
}

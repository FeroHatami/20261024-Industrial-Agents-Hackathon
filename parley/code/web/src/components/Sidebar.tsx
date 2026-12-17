import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import {
  BarChart3,
  Bot,
  ChevronDown,
  ChevronRight,
  Inbox,
  Play,
  Plus,
  Search,
  Settings as SettingsIcon,
  Sparkles,
} from "lucide-react";
import { api } from "../api";
import type { CaseRow, Chats, Level } from "../types";
import { titleCase } from "../lib/format";
import { ChatList } from "./ChatList";
import { Skeleton } from "./ui";
import { useToast } from "./Toast";

export const LEVELS: { id: Level; label: string; hint: string }[] = [
  { id: "L0", label: "L0 · Suggest", hint: "Agent only suggests; nothing is sent" },
  { id: "L1", label: "L1 · Draft", hint: "A person approves every send" },
  { id: "L2", label: "L2 · Envelope", hint: "Sends inside the envelope; accept/walk needs approval" },
  { id: "L3", label: "L3 · Closes", hint: "Closes inside the envelope (big deals still need approval)" },
];

function LevelChip() {
  const [open, setOpen] = useState(false);
  const qc = useQueryClient();
  const toast = useToast();
  const settings = useQuery({ queryKey: ["settings"], queryFn: api.settings });
  const set = useMutation({
    mutationFn: (autonomy: Level) => api.putSettings({ autonomy }),
    onSuccess: (s) => {
      qc.setQueryData(["settings"], s);
      toast(`Autonomy level set to ${s.autonomy} (applies to new negotiations)`, "ok");
      setOpen(false);
    },
  });
  const level = settings.data?.autonomy ?? "L2";
  return (
    <div className="relative">
      <button
        data-testid="level-chip"
        onClick={() => setOpen((o) => !o)}
        title="Autonomy level"
        className="inline-flex items-center gap-1 rounded-full bg-brand-50 px-2.5 py-1 text-xs font-semibold text-brand-700 ring-1 ring-brand-100 hover:bg-brand-100"
      >
        {level} <ChevronDown size={12} />
      </button>
      {open && (
        <div className="absolute right-0 top-9 z-30 w-72 rounded-xl border border-line bg-white p-1.5 shadow-pop">
          {LEVELS.map((l) => (
            <button
              key={l.id}
              onClick={() => set.mutate(l.id)}
              className={`block w-full rounded-lg px-3 py-2 text-left hover:bg-slate-50 ${l.id === level ? "bg-brand-50" : ""}`}
            >
              <div className="text-sm font-semibold text-slate-800">{l.label}</div>
              <div className="text-xs text-slate-500">{l.hint}</div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function NavRow({
  icon,
  label,
  badge,
  active,
  onClick,
  sub,
}: {
  icon: React.ReactNode;
  label: string;
  badge?: number;
  active?: boolean;
  onClick: () => void;
  sub?: string;
}) {
  return (
    <button
      onClick={onClick}
      className={`flex w-full items-center gap-3 rounded-xl px-3 py-2 text-left transition ${
        active ? "bg-white shadow-card ring-1 ring-brand-100" : "hover:bg-white/70"
      }`}
    >
      <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-white text-brand-600 ring-1 ring-line">{icon}</span>
      <span className="min-w-0 flex-1">
        <span className="block truncate text-sm font-semibold text-slate-800">{label}</span>
        {sub && <span className="block truncate text-xs text-slate-500">{sub}</span>}
      </span>
      {!!badge && (
        <span data-testid="badge" className="flex h-5 min-w-5 items-center justify-center rounded-full bg-violet-600 px-1.5 text-[11px] font-bold text-white">
          {badge}
        </span>
      )}
    </button>
  );
}

function SectionLabel({ children, action }: { children: React.ReactNode; action?: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between px-3 pb-1 pt-4">
      <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">{children}</span>
      {action}
    </div>
  );
}

export function Sidebar({
  chats,
  loading,
  cases,
  selectedId,
  path,
  onNew,
  onPickCase,
}: {
  chats?: Chats;
  loading: boolean;
  cases: CaseRow[];
  selectedId: string | null;
  path: string;
  onNew: () => void;
  onPickCase: (caseId: string) => void;
}) {
  const nav = useNavigate();
  const [q, setQ] = useState("");
  const [agentsOpen, setAgentsOpen] = useState(true);
  const [readyOpen, setReadyOpen] = useState(false);
  const threads = useMemo(() => {
    const all = chats?.threads ?? [];
    const s = q.trim().toLowerCase();
    return s ? all.filter((t) => `${t.supplier_name} ${t.case_title} ${t.case_id}`.toLowerCase().includes(s)) : all;
  }, [chats, q]);
  const ready = cases.filter((c) => c.status === "ready");
  const select = (id: string) => nav(`/chat/${id}`);

  // ↑/↓ moves through the chat list
  useEffect(() => {
    const ids = ["copilot", ...threads.map((t) => t.chat_id)];
    const onKey = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || (e.key !== "ArrowDown" && e.key !== "ArrowUp")) return;
      e.preventDefault();
      const i = selectedId ? ids.indexOf(selectedId) : -1;
      const next = ids[Math.min(ids.length - 1, Math.max(0, i + (e.key === "ArrowDown" ? 1 : -1)))];
      if (next) select(next);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [threads, selectedId]);

  return (
    <aside className="flex h-full w-[340px] shrink-0 flex-col border-r border-line bg-sidebar" aria-label="Chats">
      <div className="flex items-center justify-between px-4 pb-2 pt-4">
        <button onClick={() => nav("/")} className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-lg font-extrabold text-white shadow-card">
            P
          </span>
          <span className="text-lg font-bold tracking-tight text-slate-900">Parley</span>
        </button>
        <LevelChip />
      </div>
      <div className="px-4 pb-2">
        <div className="flex items-center gap-2 rounded-xl border border-line bg-white px-3 py-2 text-slate-400 focus-within:border-brand-500">
          <Search size={15} />
          <input
            aria-label="Search chats"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search negotiations"
            className="w-full bg-transparent text-sm text-slate-800 outline-none placeholder:text-slate-400"
          />
        </div>
      </div>

      <div className="scroll-thin flex-1 overflow-y-auto px-2 pb-3">
        <NavRow
          icon={<Sparkles size={18} />}
          label="Buyer Copilot"
          sub="Ask, explain, start negotiations"
          active={selectedId === "copilot"}
          onClick={() => select("copilot")}
        />

        <SectionLabel>Negotiations</SectionLabel>
        {loading ? (
          <div className="space-y-3 px-3">
            <Skeleton className="h-14 w-full" />
            <Skeleton className="h-14 w-full" />
            <Skeleton className="h-14 w-full" />
          </div>
        ) : threads.length === 0 ? (
          <p className="px-4 py-3 text-sm text-slate-500">
            {q ? "No negotiation matches your search." : "No negotiations yet. Start one with the button below."}
          </p>
        ) : (
          <ChatList threads={threads} selectedId={selectedId} onSelect={select} />
        )}

        {ready.length > 0 && (
          <>
            <SectionLabel
              action={
                <button onClick={() => setReadyOpen((o) => !o)} className="text-slate-400 hover:text-slate-600" aria-label="Toggle ready cases">
                  {readyOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                </button>
              }
            >
              Ready to start ({ready.length})
            </SectionLabel>
            {readyOpen &&
              ready.map((c) => (
                <button
                  key={c.case_id}
                  onClick={() => onPickCase(c.case_id)}
                  className="flex w-full items-center gap-2 rounded-lg px-3 py-1.5 text-left text-xs text-slate-600 hover:bg-white/70"
                >
                  <Play size={12} className="text-brand-600" />
                  <span className="truncate">
                    <b>{c.case_id.replace("case:", "")}</b> · {c.title}
                  </span>
                  <span className="ml-auto shrink-0 text-slate-400">{titleCase(c.type)}</span>
                </button>
              ))}
          </>
        )}

        <SectionLabel
          action={
            <button onClick={() => setAgentsOpen((o) => !o)} className="text-slate-400 hover:text-slate-600" aria-label="Toggle agents">
              {agentsOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
            </button>
          }
        >
          Agents
        </SectionLabel>
        {agentsOpen &&
          (chats?.agents ?? []).map((a) => (
            <NavRow
              key={a.chat_id}
              icon={<Bot size={17} />}
              label={a.name}
              sub={a.blurb}
              active={selectedId === a.chat_id}
              onClick={() => select(a.chat_id)}
            />
          ))}

        <SectionLabel>Workspace</SectionLabel>
        <NavRow
          icon={<Inbox size={17} />}
          label="Approvals"
          sub="Moves held for a person"
          badge={chats?.approvals}
          active={path.startsWith("/approvals")}
          onClick={() => nav("/approvals")}
        />
        <NavRow
          icon={<BarChart3 size={17} />}
          label="Benchmark"
          sub="Simulated suppliers"
          active={path.startsWith("/bench")}
          onClick={() => nav("/bench")}
        />
        <NavRow
          icon={<SettingsIcon size={17} />}
          label="Settings"
          sub="Autonomy, LLM, mail"
          active={path.startsWith("/settings")}
          onClick={() => nav("/settings")}
        />
      </div>

      <div className="border-t border-line p-3">
        <button
          onClick={onNew}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-brand-600 py-2.5 text-sm font-semibold text-white shadow-card hover:bg-brand-700"
        >
          <Plus size={16} /> New negotiation
        </button>
      </div>
    </aside>
  );
}

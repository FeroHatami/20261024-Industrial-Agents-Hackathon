import type { ThreadChat } from "../types";
import { eurCompact, relTime } from "../lib/format";
import { Avatar, Chip, StatusDot } from "./ui";

const TYPE_TONE: Record<string, "blue" | "violet" | "amber" | "green" | "slate" | "red"> = {
  price_increase: "amber",
  renewal: "blue",
  rfq: "violet",
  bundle: "green",
  raw_material: "slate",
  capacity: "blue",
  quality: "red",
};

export function ThreadRow({
  thread,
  selected,
  onSelect,
  showBadge,
}: {
  thread: ThreadChat;
  selected: boolean;
  onSelect: (id: string) => void;
  showBadge?: boolean;
}) {
  return (
    <button
      data-testid="thread-row"
      data-chat-id={thread.chat_id}
      aria-current={selected ? "true" : undefined}
      onClick={() => onSelect(thread.chat_id)}
      className={`flex w-full items-start gap-3 rounded-xl px-3 py-2.5 text-left transition ${
        selected ? "bg-white shadow-card ring-1 ring-brand-100" : "hover:bg-white/70"
      }`}
    >
      <div className="relative">
        <Avatar name={thread.supplier_name} category={thread.category} />
        <span className="absolute -bottom-0.5 -right-0.5 rounded-full bg-white p-0.5">
          <StatusDot status={thread.status} />
        </span>
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex items-center justify-between gap-2">
          <span className={`truncate text-sm ${thread.unread ? "font-bold text-slate-900" : "font-semibold text-slate-800"}`}>
            {thread.supplier_name}
          </span>
          <span className="shrink-0 text-[11px] text-slate-400">{relTime(thread.last_ts)}</span>
        </div>
        <div className="mt-0.5 flex items-center justify-between gap-2">
          <span className="line-clamp-1 text-xs text-slate-500">{thread.preview || "No messages yet"}</span>
          {thread.unread > 0 && (
            <span
              data-testid="unread"
              className="flex h-5 min-w-5 shrink-0 items-center justify-center rounded-full bg-brand-600 px-1.5 text-[11px] font-bold text-white"
            >
              {thread.unread}
            </span>
          )}
        </div>
        <div className="mt-1 flex items-center gap-1.5">
          {showBadge && <Chip tone={TYPE_TONE[thread.case_type] ?? "slate"}>{thread.type_label}</Chip>}
          {thread.saved_eur != null && thread.saved_eur > 0 && (
            <span className="text-[11px] font-semibold text-emerald-600">saved {eurCompact(thread.saved_eur)}</span>
          )}
        </div>
      </div>
    </button>
  );
}

export function ChatList({
  threads,
  selectedId,
  onSelect,
}: {
  threads: ThreadChat[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  const groups = new Map<string, ThreadChat[]>();
  for (const t of threads) groups.set(t.case_id, [...(groups.get(t.case_id) ?? []), t]);
  return (
    <div className="space-y-2" data-testid="chat-list">
      {[...groups.entries()].map(([caseId, ts]) => (
        <div key={caseId}>
          <div className="flex items-center justify-between px-3 pb-1 pt-1.5">
            <span className="truncate text-[11px] font-semibold uppercase tracking-wide text-slate-400">
              {caseId.replace("case:", "")} · {ts[0].case_title.replace(/:.*$/, "")}
            </span>
            {ts.length > 1 && <span className="text-[11px] text-slate-400">{ts.length} bidders</span>}
          </div>
          {ts.map((t) => (
            <ThreadRow key={t.chat_id} thread={t} selected={t.chat_id === selectedId} onSelect={onSelect} showBadge />
          ))}
        </div>
      ))}
    </div>
  );
}

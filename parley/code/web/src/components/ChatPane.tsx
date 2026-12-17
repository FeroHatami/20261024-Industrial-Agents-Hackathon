import { useEffect, useMemo, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Info, Pause, Play, Send, Square, Lock, PanelRightOpen, PanelRightClose } from "lucide-react";
import { api, ApiError } from "../api";
import type { CaseDetail, ThreadChat, TimelineItem } from "../types";
import { eur } from "../lib/format";
import { Avatar, Button, Empty, Skeleton, StatusBadge } from "./ui";
import { ApprovalCard, EmailBubble, ReasoningBubble, SystemNote, TypingIndicator, type Opener } from "./Bubbles";
import { SideSheet, type SheetView } from "./SideSheet";
import { useToast } from "./Toast";

function useAutoScroll(dep: unknown) {
  const ref = useRef<HTMLDivElement>(null);
  const stick = useRef(true);
  useEffect(() => {
    const el = ref.current;
    if (el && stick.current) el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  }, [dep]);
  const onScroll = () => {
    const el = ref.current;
    if (el) stick.current = el.scrollHeight - el.scrollTop - el.clientHeight < 120;
  };
  return { ref, onScroll };
}

export function Timeline({
  items,
  supplier,
  onOpen,
  onDecide,
  deciding,
  typing,
}: {
  items: TimelineItem[];
  supplier: string;
  onOpen: Opener;
  onDecide: (id: number, d: "approve" | "reject") => void;
  deciding: boolean;
  typing?: string | null;
}) {
  const { ref, onScroll } = useAutoScroll(items.length + (typing ? 1 : 0));
  return (
    <div ref={ref} onScroll={onScroll} className="scroll-thin chat-bg flex-1 space-y-3 overflow-y-auto px-6 py-5">
      {items.map((it) => {
        switch (it.type) {
          case "email":
            return <EmailBubble key={it.key} item={it} supplier={supplier} onOpen={onOpen} />;
          case "reasoning":
            return <ReasoningBubble key={it.key} item={it} />;
          case "approval":
            return <ApprovalCard key={it.key} item={it} onDecide={onDecide} busy={deciding} />;
          default:
            return <SystemNote key={it.key} item={it} />;
        }
      })}
      {typing && <TypingIndicator label={typing} />}
    </div>
  );
}

export function useDecide() {
  const qc = useQueryClient();
  const toast = useToast();
  return useMutation({
    mutationFn: ({ id, decision }: { id: number; decision: "approve" | "reject" }) => api.decide(id, decision),
    onSuccess: (_d, v) => {
      toast(v.decision === "approve" ? "Approved — the agent continues" : "Rejected", "ok");
      qc.invalidateQueries();
    },
    onError: (e) => toast(e instanceof ApiError ? e.message : "Failed"),
  });
}

export function ThreadHeader({
  thread,
  detail,
  roundCount,
  detailsOpen,
  onToggleDetails,
}: {
  thread: ThreadChat;
  detail?: CaseDetail;
  roundCount: number;
  detailsOpen: boolean;
  onToggleDetails: () => void;
}) {
  const qc = useQueryClient();
  const toast = useToast();
  const act = useMutation({
    mutationFn: (a: "pause" | "resume" | "kill") => api.caseAction(thread.case_id, a),
    onSuccess: () => qc.invalidateQueries(),
    onError: (e) => toast(e instanceof ApiError ? e.message : "Action failed"),
  });
  const status = thread.case_status;
  const live = status === "running";
  const maxRounds = detail?.policy.max_rounds ?? 10;
  return (
    <header className="flex items-center gap-3 border-b border-line bg-white px-5 py-3">
      <Avatar name={thread.supplier_name} category={thread.category} />
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <h2 className="min-w-0 truncate text-[15px] font-semibold text-slate-900">{thread.supplier_name}</h2>
          <StatusBadge status={thread.status === "open" && status !== "running" ? status : thread.status} />
        </div>
        <p className="truncate text-xs text-slate-500">
          {thread.case_title}
          {thread.category_goal ? ` · goal: ${thread.category_goal}` : ""}
          {` · round ${roundCount}/${maxRounds}`}
          {detail?.policy ? ` · ${detail.policy.level}` : ""}
          {thread.saved_eur ? ` · saved ${eur(thread.saved_eur)}` : ""}
        </p>
      </div>
      {live && (
        <Button small onClick={() => act.mutate("pause")}>
          <Pause size={14} /> Pause
        </Button>
      )}
      {status === "paused" && (
        <Button small variant="primary" onClick={() => act.mutate("resume")}>
          <Play size={14} /> Resume
        </Button>
      )}
      {["running", "paused", "waiting_approval"].includes(status) && (
        <Button small variant="danger" onClick={() => act.mutate("kill")}>
          <Square size={14} /> Kill
        </Button>
      )}
      <Button small variant="ghost" onClick={onToggleDetails} title="Details">
        {detailsOpen ? <PanelRightClose size={16} /> : <PanelRightOpen size={16} />} Details
      </Button>
    </header>
  );
}

export function NoteComposer({ level, disabledReason, chatId }: { level?: string; disabledReason?: string; chatId: string }) {
  const [text, setText] = useState("");
  const qc = useQueryClient();
  const toast = useToast();
  const send = useMutation({
    mutationFn: (t: string) => api.instruction(chatId, t),
    onSuccess: () => {
      setText("");
      toast("Note saved for our agent (never sent to the supplier)", "ok");
      qc.invalidateQueries({ queryKey: ["messages"] });
    },
    onError: (e) => toast(e instanceof ApiError ? e.message : "Failed"),
  });
  const allowed = (level === "L1" || level === "L2") && !disabledReason;
  const why = disabledReason ?? (allowed ? null : `Notes to the agent are available at L1 and L2 (this case runs at ${level ?? "?"}).`);
  return (
    <form
      className="border-t border-line bg-white px-5 py-3"
      onSubmit={(e) => {
        e.preventDefault();
        if (text.trim() && allowed) send.mutate(text.trim());
      }}
    >
      <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-slate-500">
        <Lock size={11} /> Note to our agent — never sent to the supplier
      </div>
      <div className="flex items-center gap-2">
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          disabled={!allowed}
          placeholder={allowed ? "e.g. “Don't go below 60 days payment.”" : (why ?? "")}
          className="flex-1 rounded-xl border border-line bg-slate-50 px-3.5 py-2.5 text-sm outline-none focus:border-brand-500 focus:bg-white disabled:cursor-not-allowed disabled:text-slate-400"
          aria-label="Note to agent"
        />
        <Button type="submit" variant="primary" disabled={!allowed || !text.trim()}>
          <Send size={15} />
        </Button>
      </div>
    </form>
  );
}

export function ThreadChatPane({
  thread,
  detailsOpen,
  onToggleDetails,
  busy,
}: {
  thread: ThreadChat;
  detailsOpen: boolean;
  onToggleDetails: () => void;
  busy: Record<string, number>;
}) {
  const [sheet, setSheet] = useState<SheetView | null>(null);
  const messages = useQuery({
    queryKey: ["messages", thread.chat_id, thread.case_id],
    queryFn: () => api.messages(thread.chat_id, thread.case_id),
    refetchInterval: 5000,
  });
  const detail = useQuery({ queryKey: ["case", thread.case_id], queryFn: () => api.caseDetail(thread.case_id) });
  const decide = useDecide();
  const items = useMemo(() => messages.data ?? [], [messages.data]);
  const rounds = items.filter((i) => i.type === "email" && i.direction === "out").length;
  const typing =
    thread.case_status === "running" && busy[thread.case_id] ? "Parley is working…" : null;
  const level = detail.data?.policy.level;
  // reset the side sheet when switching chats
  useEffect(() => setSheet(null), [thread.chat_id]);

  return (
    <div className="relative flex min-w-0 flex-1 flex-col">
      <ThreadHeader
        thread={thread}
        detail={detail.data}
        roundCount={rounds}
        detailsOpen={detailsOpen}
        onToggleDetails={onToggleDetails}
      />
      {messages.isLoading ? (
        <div className="chat-bg flex-1 space-y-3 p-6">
          <Skeleton className="h-24 w-2/3" />
          <Skeleton className="ml-auto h-32 w-2/3" />
          <Skeleton className="h-20 w-1/2" />
        </div>
      ) : items.length === 0 ? (
        <div className="chat-bg flex-1">
          <Empty icon={<Info size={40} />} title="Nothing here yet" hint="Start the negotiation to see the e-mail conversation." />
        </div>
      ) : (
        <Timeline
          items={items}
          supplier={thread.supplier_name}
          onOpen={setSheet as Opener}
          onDecide={(id, d) => decide.mutate({ id, decision: d })}
          deciding={decide.isPending}
          typing={typing}
        />
      )}
      <NoteComposer level={level} chatId={thread.chat_id} />
      {sheet && <SideSheet view={sheet} onClose={() => setSheet(null)} />}
    </div>
  );
}

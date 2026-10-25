import { useQuery } from "@tanstack/react-query";
import { Bot } from "lucide-react";
import { api } from "../api";
import type { AgentChat } from "../types";
import { Empty, Skeleton } from "./ui";
import { Timeline } from "./ChatPane";

export function AgentPane({ agent, caseId }: { agent: AgentChat; caseId: string | null }) {
  const q = useQuery({
    queryKey: ["messages", agent.chat_id, caseId],
    queryFn: () => api.messages(agent.chat_id, caseId ?? undefined),
    enabled: !!caseId,
    refetchInterval: 5000,
  });
  return (
    <div className="flex min-w-0 flex-1 flex-col">
      <header className="flex items-center gap-3 border-b border-line bg-white px-5 py-3">
        <div className="flex h-11 w-11 items-center justify-center rounded-full bg-brand-50 text-brand-600">
          <Bot size={22} />
        </div>
        <div>
          <h2 className="text-[15px] font-semibold text-slate-900">{agent.name}</h2>
          <p className="text-xs text-slate-500">
            {agent.blurb}
            {caseId ? ` · log for ${caseId.replace("case:", "")}` : ""}
          </p>
        </div>
      </header>
      {!caseId ? (
        <div className="chat-bg flex-1">
          <Empty title="No case selected" hint="Open a negotiation, then come back here to see this agent's log for it." />
        </div>
      ) : q.isLoading ? (
        <div className="chat-bg flex-1 space-y-3 p-6">
          <Skeleton className="mx-auto h-8 w-1/2" />
          <Skeleton className="mx-auto h-8 w-2/3" />
        </div>
      ) : (q.data ?? []).length === 0 ? (
        <div className="chat-bg flex-1">
          <Empty title="No activity yet" hint="This agent hasn't done anything on this case yet." />
        </div>
      ) : (
        <Timeline
          items={q.data ?? []}
          supplier=""
          onOpen={() => {}}
          onDecide={() => {}}
          deciding={false}
        />
      )}
    </div>
  );
}

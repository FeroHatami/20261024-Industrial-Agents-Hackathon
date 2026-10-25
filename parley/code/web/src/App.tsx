import { useEffect, useMemo, useState } from "react";
import { Navigate, Route, Routes, useLocation, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { MessageSquare } from "lucide-react";
import { api } from "./api";
import { useStream } from "./hooks/useStream";
import { Sidebar } from "./components/Sidebar";
import { ThreadChatPane } from "./components/ChatPane";
import { AgentPane } from "./components/AgentPane";
import { CopilotPane } from "./components/CopilotPane";
import { DetailsPane } from "./components/DetailsPane";
import { NewNegotiationModal } from "./components/NewNegotiation";
import { Empty } from "./components/ui";
import { ApprovalsView } from "./views/ApprovalsView";
import { BenchView } from "./views/BenchView";
import { SettingsView } from "./views/SettingsView";
import { ReplayView } from "./views/ReplayView";
import type { Chats } from "./types";

function ChatRoute({
  chats,
  busy,
  detailsOpen,
  setDetailsOpen,
  onContext,
  contextCase,
}: {
  chats?: Chats;
  busy: Record<string, number>;
  detailsOpen: boolean;
  setDetailsOpen: (v: boolean) => void;
  onContext: (caseId: string | null) => void;
  contextCase: string | null;
}) {
  const { chatId = "" } = useParams();
  const thread = chats?.threads.find((t) => t.chat_id === chatId);
  const agent = chats?.agents.find((a) => a.chat_id === chatId);
  const caseId = thread?.case_id ?? null;
  useEffect(() => {
    if (caseId) onContext(caseId);
  }, [caseId, onContext]);
  if (chatId === "copilot") return <CopilotPane contextCase={contextCase} />;
  if (agent) return <AgentPane agent={agent} caseId={contextCase} />;
  if (thread)
    return (
      <>
        <ThreadChatPane
          key={thread.chat_id}
          thread={thread}
          detailsOpen={detailsOpen}
          onToggleDetails={() => setDetailsOpen(!detailsOpen)}
          busy={busy}
        />
        {detailsOpen && <DetailsPane thread={thread} onClose={() => setDetailsOpen(false)} />}
      </>
    );
  return (
    <div className="chat-bg flex-1">
      <Empty icon={<MessageSquare size={40} />} title={chats ? "Opening conversation…" : "Loading…"} hint="If this stays, pick a negotiation on the left." />
    </div>
  );
}

function Welcome({ onNew, hasThreads }: { onNew: () => void; hasThreads: boolean }) {
  return (
    <div className="chat-bg flex flex-1 flex-col items-center justify-center">
      <div className="h-[260px]">
        <Empty
          icon={<MessageSquare size={48} />}
          title={hasThreads ? "Pick a negotiation" : "No negotiations yet"}
          hint={
            hasThreads
              ? "Select a conversation on the left, or ask the Buyer Copilot."
              : "Start your first negotiation: pick a built case, paste a supplier e-mail, or run a simulated RFQ."
          }
        />
      </div>
      {!hasThreads && (
        <button onClick={onNew} className="rounded-xl bg-brand-600 px-4 py-2 text-sm font-semibold text-white shadow-card">
          Start a negotiation
        </button>
      )}
    </div>
  );
}

export default function App() {
  const loc = useLocation();
  const { busy, connected } = useStream();
  const chats = useQuery({ queryKey: ["chats"], queryFn: api.chats, refetchInterval: 6000 });
  const cases = useQuery({ queryKey: ["cases"], queryFn: api.cases, refetchInterval: 8000 });
  const settings = useQuery({ queryKey: ["settings"], queryFn: api.settings });
  const [detailsOpen, setDetailsOpen] = useState(() => window.innerWidth >= 1400);
  const [modal, setModal] = useState<{ preselect: string | null } | null>(null);
  const [contextCase, setContextCase] = useState<string | null>(null);
  const selectedId = loc.pathname.startsWith("/chat/") ? decodeURIComponent(loc.pathname.slice(6)) : null;
  const caseRows = useMemo(() => cases.data ?? [], [cases.data]);

  return (
    <div className="flex h-full overflow-hidden bg-white">
      <Sidebar
        chats={chats.data}
        loading={chats.isLoading}
        cases={caseRows}
        selectedId={selectedId}
        path={loc.pathname}
        onNew={() => setModal({ preselect: null })}
        onPickCase={(id) => setModal({ preselect: id })}
      />
      <main className="relative flex min-w-0 flex-1" data-connected={connected}>
        <Routes>
          <Route path="/" element={<Welcome onNew={() => setModal({ preselect: null })} hasThreads={(chats.data?.threads.length ?? 0) > 0} />} />
          <Route
            path="/chat/:chatId"
            element={
              <ChatRoute
                chats={chats.data}
                busy={busy}
                detailsOpen={detailsOpen}
                setDetailsOpen={setDetailsOpen}
                onContext={setContextCase}
                contextCase={contextCase}
              />
            }
          />
          <Route path="/approvals" element={<ApprovalsView />} />
          <Route path="/bench" element={<BenchView />} />
          <Route path="/settings" element={<SettingsView />} />
          <Route path="/replay/:runId" element={<ReplayView />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      {modal && (
        <NewNegotiationModal
          cases={caseRows}
          preselect={modal.preselect}
          defaultLevel={settings.data?.autonomy ?? "L2"}
          onClose={() => setModal(null)}
        />
      )}
    </div>
  );
}

import { useEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";

export interface LiveEvent {
  kind: string;
  case_id: string | null;
  thread_id: string | null;
  why: string;
  data: Record<string, unknown>;
  t: number;
}

const KINDS = [
  "case_opened",
  "dossier_ready",
  "analysis",
  "candidates",
  "email_sent",
  "reply_received",
  "claim_results",
  "accept",
  "walk_away",
  "result",
  "note",
  "status",
  "approval_requested",
  "approval_decided",
];

/** One SSE connection for the whole app: invalidates cached queries when events arrive and tracks "thinking" cases. */
export function useStream() {
  const qc = useQueryClient();
  const [connected, setConnected] = useState(false);
  const [lastEvent, setLastEvent] = useState<LiveEvent | null>(null);
  const [busy, setBusy] = useState<Record<string, number>>({});
  const timer = useRef<number | null>(null);

  useEffect(() => {
    const es = new EventSource("/api/stream");
    const refresh = (ev: LiveEvent) => {
      if (timer.current) return;
      timer.current = window.setTimeout(() => {
        timer.current = null;
        qc.invalidateQueries({ queryKey: ["chats"] });
        qc.invalidateQueries({ queryKey: ["cases"] });
        qc.invalidateQueries({ queryKey: ["approvals"] });
        qc.invalidateQueries({ queryKey: ["messages"] });
        qc.invalidateQueries({ queryKey: ["case"] });
      }, 120);
      void ev;
    };
    const onEvent = (m: MessageEvent) => {
      let ev: LiveEvent;
      try {
        ev = JSON.parse(m.data) as LiveEvent;
      } catch {
        return;
      }
      setLastEvent(ev);
      if (ev.case_id) {
        const id = ev.case_id;
        const done = ["result", "approval_requested", "walk_away", "error"].includes(ev.kind) ||
          (ev.kind === "status" && ev.data?.status !== "running");
        setBusy((b) => {
          const next = { ...b };
          if (done) delete next[id];
          else next[id] = Date.now();
          return next;
        });
      }
      refresh(ev);
    };
    es.onopen = () => setConnected(true);
    es.onerror = () => setConnected(false);
    KINDS.forEach((k) => es.addEventListener(k, onEvent as EventListener));
    es.onmessage = onEvent;
    return () => es.close();
  }, [qc]);

  // a case that stays silent for 20 s is no longer "thinking"
  useEffect(() => {
    const t = setInterval(() => {
      setBusy((b) => {
        const now = Date.now();
        const keep = Object.fromEntries(Object.entries(b).filter(([, ts]) => now - ts < 20000));
        return Object.keys(keep).length === Object.keys(b).length ? b : keep;
      });
    }, 4000);
    return () => clearInterval(t);
  }, []);

  return { connected, lastEvent, busy };
}

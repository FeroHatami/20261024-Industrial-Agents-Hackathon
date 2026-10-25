import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useParams } from "react-router-dom";
import { Pause, Play } from "lucide-react";
import { api } from "../api";
import { clock } from "../lib/format";
import { Button, Empty, Skeleton } from "../components/ui";

const SPEEDS = [1, 2, 5, 10];

export function ReplayView() {
  const { runId = "" } = useParams();
  const q = useQuery({ queryKey: ["run", runId], queryFn: () => api.run(runId) });
  const events = useMemo(
    () =>
      Object.entries(q.data ?? {})
        .flatMap(([c, evs]) => evs.map((e) => ({ ...e, c })))
        .sort((a, b) => a.t - b.t),
    [q.data],
  );
  const [n, setN] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(2);

  useEffect(() => {
    if (!playing) return;
    const id = setInterval(() => {
      setN((x) => {
        if (x >= events.length) {
          setPlaying(false);
          return x;
        }
        return x + 1;
      });
    }, 700 / speed);
    return () => clearInterval(id);
  }, [playing, speed, events.length]);

  return (
    <div className="flex min-w-0 flex-1 flex-col bg-canvas">
      <header className="flex items-center gap-3 border-b border-line bg-white px-6 py-3">
        <div>
          <h1 className="text-base font-bold text-slate-900">Replay</h1>
          <p className="text-xs text-slate-500">
            {runId} · {n} / {events.length} events
          </p>
        </div>
        <div className="ml-auto flex items-center gap-2">
          <Button variant="primary" onClick={() => (n >= events.length ? (setN(0), setPlaying(true)) : setPlaying((p) => !p))}>
            {playing ? <Pause size={14} /> : <Play size={14} />} {playing ? "Pause" : n >= events.length ? "Restart" : "Play"}
          </Button>
          {SPEEDS.map((s) => (
            <Button key={s} small variant={s === speed ? "primary" : "secondary"} onClick={() => setSpeed(s)}>
              {s}×
            </Button>
          ))}
        </div>
      </header>
      <div className="scroll-thin flex-1 space-y-2 overflow-y-auto p-6">
        {q.isLoading ? (
          <Skeleton className="h-20 w-full" />
        ) : events.length === 0 ? (
          <Empty title="No events in this run" />
        ) : (
          events.slice(0, n).map((e, i) => (
            <div key={i} className="bubble-in flex max-w-3xl gap-3 rounded-xl border border-line bg-white px-4 py-2.5 shadow-card">
              <span className="w-16 shrink-0 text-xs tabular-nums text-slate-400">{clock(e.t)}</span>
              <span className="w-32 shrink-0 text-xs font-semibold uppercase tracking-wide text-brand-700">{e.kind.replace(/_/g, " ")}</span>
              <span className="text-sm text-slate-700">{e.why}</span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

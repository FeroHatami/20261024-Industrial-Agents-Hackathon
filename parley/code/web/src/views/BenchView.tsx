import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BarChart3, Play } from "lucide-react";
import { api } from "../api";
import { eur } from "../lib/format";
import { Button, Card, Empty, Skeleton } from "../components/ui";
import { ScoreChart } from "../components/ScoreChart";

export function BenchView() {
  const q = useQuery({ queryKey: ["bench"], queryFn: api.bench });
  const qc = useQueryClient();
  const run = useMutation({
    mutationFn: () => fetch("/api/bench/run", { method: "POST" }).then((r) => r.json()),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["bench"] }),
  });
  const b = q.data;
  return (
    <div className="scroll-thin flex-1 overflow-y-auto bg-canvas p-8">
      <div className="mb-6 flex items-end justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Benchmark</h1>
          <p className="text-sm text-slate-500">Parley against simulated suppliers with hidden cost floors. Score 1.0 = the best deal the supplier could have given.</p>
        </div>
        <Button variant="primary" onClick={() => run.mutate()} disabled={run.isPending}>
          <Play size={14} /> {run.isPending ? "Running…" : "Run again"}
        </Button>
      </div>
      {q.isLoading ? (
        <Skeleton className="h-64 w-full" />
      ) : !b ? (
        <div className="rounded-xl border border-line bg-white shadow-card">
          <Empty icon={<BarChart3 size={40} />} title="No benchmark yet" hint="Run the benchmark to see how Parley does across all built cases." />
        </div>
      ) : (
        <>
          <div className="mb-5 grid max-w-4xl grid-cols-4 gap-3">
            {[
              ["Average score", b.summary.avg_score.toFixed(2)],
              ["Naive baseline", b.summary.avg_naive_score.toFixed(2)],
              ["Deals", `${b.summary.deals} / ${b.summary.cases}`],
              ["Guard violations / contradicted", `${b.summary.guard_violations} / ${b.summary.contradicted}`],
            ].map(([k, v]) => (
              <Card key={k}>
                <div className="text-xs text-slate-500">{k}</div>
                <div className="mt-1 text-xl font-bold tabular-nums text-slate-900">{v}</div>
              </Card>
            ))}
          </div>
          <div className="mb-5">
            <ScoreChart rows={b.rows} avg={b.summary.avg_score} />
          </div>
          <div className="overflow-x-auto rounded-xl border border-line bg-white shadow-card">
            <table className="w-full text-sm" data-testid="bench-table">
              <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  {["Case", "Type", "Persona", "C open", "C deal", "C best est.", "Score", "Rounds", "Guard", "Contra."].map((h) => (
                    <th key={h} className="px-3 py-2 font-semibold">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-line tabular-nums">
                {b.rows.map((r) => (
                  <tr key={r.case}>
                    <td className="px-3 py-2 font-semibold">{r.case.replace("case:", "")}</td>
                    <td className="px-3 py-2 text-slate-500">{r.type.replace(/_/g, " ")}</td>
                    <td className="px-3 py-2 text-slate-500">{r.personas.join(", ")}</td>
                    <td className="px-3 py-2">{eur(r.c_open)}</td>
                    <td className="px-3 py-2">{eur(r.c_deal)}</td>
                    <td className="px-3 py-2">{eur(r.c_best)}</td>
                    <td className="px-3 py-2">
                      <span className="mr-2 inline-block h-1.5 w-12 overflow-hidden rounded-full bg-slate-100 align-middle">
                        <span className="block h-full bg-emerald-500" style={{ width: `${(r.score ?? 0) * 100}%` }} />
                      </span>
                      {r.score?.toFixed(2) ?? "–"}
                    </td>
                    <td className="px-3 py-2">{r.rounds}</td>
                    <td className="px-3 py-2">{r.guard_violations}</td>
                    <td className="px-3 py-2">{r.contradicted}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-xs text-slate-400">Run {b.stamp} · env {b.env}</p>
        </>
      )}
    </div>
  );
}

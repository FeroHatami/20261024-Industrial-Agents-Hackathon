import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import type { Level } from "../types";
import { Card, Chip, Skeleton } from "../components/ui";
import { LEVELS } from "../components/Sidebar";
import { useToast } from "../components/Toast";

export function SettingsView() {
  const q = useQuery({ queryKey: ["settings"], queryFn: api.settings });
  const qc = useQueryClient();
  const toast = useToast();
  const put = useMutation({
    mutationFn: (b: Partial<{ autonomy: Level; llm_enabled: boolean }>) => api.putSettings(b),
    onSuccess: (s) => {
      qc.setQueryData(["settings"], s);
      toast("Settings saved", "ok");
    },
    onError: () => toast("Could not save settings"),
  });
  const s = q.data;
  return (
    <div className="scroll-thin flex-1 overflow-y-auto bg-canvas p-8">
      <h1 className="text-xl font-bold text-slate-900">Settings</h1>
      <p className="mb-6 text-sm text-slate-500">Autonomy applies to negotiations you start from now on.</p>
      {!s ? (
        <Skeleton className="h-64 w-full max-w-2xl" />
      ) : (
        <div className="max-w-2xl space-y-4">
          <Card title="Autonomy level">
            <div className="space-y-2">
              {LEVELS.map((l) => (
                <label
                  key={l.id}
                  className={`flex cursor-pointer items-start gap-3 rounded-xl border p-3 ${s.autonomy === l.id ? "border-brand-500 bg-brand-50" : "border-line hover:bg-slate-50"}`}
                >
                  <input
                    type="radio"
                    name="level"
                    checked={s.autonomy === l.id}
                    disabled={s.read_only}
                    onChange={() => put.mutate({ autonomy: l.id })}
                    className="mt-1"
                  />
                  <span>
                    <span className="block text-sm font-semibold text-slate-900">{l.label}</span>
                    <span className="block text-xs text-slate-500">{l.hint}</span>
                  </span>
                </label>
              ))}
            </div>
            <p className="mt-3 text-xs text-slate-500">
              Deals above €{s.policy.approval_threshold_eur.toLocaleString("en-IE")} need the head of purchasing, above €
              {s.policy.md_threshold_eur.toLocaleString("en-IE")} the managing director — at any level.
            </p>
          </Card>
          <Card title="Language model">
            <label className="flex items-center justify-between">
              <span>
                <span className="block text-sm font-semibold text-slate-900">Use the LLM for e-mails and analysis</span>
                <span className="block text-xs text-slate-500">
                  Off: code-written templates only. On: richer prose, numbers still fixed by code and checked by a guard.
                </span>
              </span>
              <input
                type="checkbox"
                role="switch"
                checked={s.llm.enabled}
                disabled={s.read_only}
                onChange={(e) => put.mutate({ llm_enabled: e.target.checked })}
                className="h-5 w-5"
              />
            </label>
            <dl className="mt-4 grid grid-cols-3 gap-3 text-sm">
              <div>
                <dt className="text-xs text-slate-500">Model</dt>
                <dd className="font-medium">{s.llm.model}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Budget used</dt>
                <dd className="font-medium tabular-nums">
                  ${s.llm.used_usd.toFixed(2)} / ${s.llm.budget_usd.toFixed(2)}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Calls</dt>
                <dd className="font-medium tabular-nums">{s.llm.calls}</dd>
              </div>
            </dl>
          </Card>
          <Card title="E-mail transport">
            <div className="flex items-center gap-2 text-sm">
              <Chip tone={s.mail.transport === "local" ? "green" : "amber"}>{s.mail.transport}</Chip>
              <span className="text-slate-600">
                {s.mail.transport === "local"
                  ? "E-mails are written as .eml files to var/mail (nothing leaves this machine)."
                  : "SMTP/IMAP (localhost only unless explicitly allowed)."}
              </span>
            </div>
          </Card>
          {s.read_only && <p className="text-sm font-medium text-amber-700">The server runs in read-only mode.</p>}
        </div>
      )}
    </div>
  );
}

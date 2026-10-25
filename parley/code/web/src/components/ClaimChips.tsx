import { Check, Copy, Minus, X } from "lucide-react";
import type { Claim } from "../types";

const META = {
  verified: { cls: "bg-emerald-50 text-emerald-700 ring-emerald-200", icon: Check, label: "Verified" },
  contradicted: { cls: "bg-red-50 text-red-700 ring-red-200", icon: X, label: "Contradicted" },
  irrelevant: { cls: "bg-slate-100 text-slate-500 ring-slate-200", icon: Minus, label: "Irrelevant" },
  duplicate: { cls: "bg-amber-50 text-amber-700 ring-amber-200", icon: Copy, label: "Duplicate" },
} as const;

export function ClaimChips({ claims }: { claims: Claim[] }) {
  const shown = claims.filter((c) => c.refs.length > 0 || c.result);
  if (!shown.length) return null;
  return (
    <div className="mt-2 flex flex-wrap gap-1.5" data-testid="claim-chips">
      {shown.map((c, i) => {
        const m = c.result ? META[c.result] : null;
        const Icon = m?.icon;
        const ref = c.refs[c.refs.length - 1] ?? "claim";
        return (
          <span
            key={i}
            title={`${m?.label ?? "Pending check"}: ${c.sentence}`}
            className={`inline-flex max-w-[260px] items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium ring-1 ${m?.cls ?? "bg-slate-50 text-slate-500 ring-slate-200"}`}
          >
            {Icon && <Icon size={11} strokeWidth={3} />}
            <span className="truncate">{ref}</span>
          </span>
        );
      })}
    </div>
  );
}

export function eur(v: number | null | undefined, decimals = 0): string {
  if (v == null || Number.isNaN(v)) return "–";
  return new Intl.NumberFormat("en-IE", {
    style: "currency",
    currency: "EUR",
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(v);
}

export const eurUnit = (v: number | null | undefined) => eur(v, 2);

export function eurCompact(v: number | null | undefined): string {
  if (v == null) return "–";
  const a = Math.abs(v);
  if (a >= 1e6) return `€${(v / 1e6).toFixed(2)}M`;
  if (a >= 1e4) return `€${Math.round(v / 1e3)}k`;
  return eur(v);
}

export function relTime(ts: number | null | undefined, now = Date.now()): string {
  if (!ts) return "";
  const s = Math.max(0, Math.round((now - ts * 1000) / 1000));
  if (s < 45) return "now";
  if (s < 3600) return `${Math.round(s / 60)}m`;
  if (s < 86400) return new Date(ts * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  return new Date(ts * 1000).toLocaleDateString([], { day: "numeric", month: "short" });
}

export const clock = (ts: number) =>
  new Date(ts * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });

export function initials(name: string): string {
  const words = name
    .replace(/[&,.()]/g, " ")
    .split(/\s+/)
    .filter((w) => w && !/^(gmbh|co|kg|ag|ltd|inc|sa|srl|bv|oy|ab|llc|the|and|und)$/i.test(w));
  const [a, b] = words;
  return ((a?.[0] ?? "?") + (b?.[0] ?? "")).toUpperCase();
}

const PALETTE: Record<string, string> = {
  castings: "bg-amber-100 text-amber-800",
  electronics: "bg-sky-100 text-sky-800",
  motors: "bg-violet-100 text-violet-800",
  fasteners: "bg-slate-200 text-slate-700",
  plastics: "bg-pink-100 text-pink-800",
  machining: "bg-emerald-100 text-emerald-800",
  packaging: "bg-orange-100 text-orange-800",
};
const FALLBACKS = [
  "bg-indigo-100 text-indigo-800",
  "bg-teal-100 text-teal-800",
  "bg-rose-100 text-rose-800",
  "bg-lime-100 text-lime-800",
  "bg-cyan-100 text-cyan-800",
];
export function avatarColor(category: string | null | undefined, name = ""): string {
  if (category && PALETTE[category]) return PALETTE[category];
  let h = 0;
  for (const ch of category ?? name) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return FALLBACKS[h % FALLBACKS.length];
}

export const FIELD_LABELS: Record<string, string> = {
  unit_price: "Unit price",
  payment_days: "Payment",
  effective_date: "Valid from",
  lead_time_days: "Lead time",
  incoterm: "Incoterm",
  contract_months: "Contract",
  volume_per_year: "Volume / yr",
  ppm_commitment: "PPM commitment",
  chargeback_eur_per_complaint: "Chargeback / complaint",
  index_clause: "Index clause",
  tooling_eur: "Tooling",
};

export function fieldValue(key: string, v: string | number | null): string {
  if (v == null || v === "") return "–";
  if (key === "unit_price" && typeof v === "number") return eurUnit(v);
  if (key === "payment_days") return `${v} days`;
  if (key === "lead_time_days") return `${v} days`;
  if (key === "contract_months") return `${v} months`;
  if (key === "volume_per_year" && typeof v === "number") return `${v.toLocaleString("en-IE")} pc`;
  if (key === "chargeback_eur_per_complaint" && typeof v === "number") return eur(v);
  if (key === "tooling_eur" && typeof v === "number") return eur(v);
  return String(v);
}

export const BREAKDOWN_LABELS: Record<string, string> = {
  price: "Price",
  payment_terms: "Payment terms",
  freight: "Freight",
  uncovered_need: "Uncovered need",
  fallback_risk: "Fallback risk",
  late_delivery: "Late delivery",
  quality: "Quality",
  tooling: "Tooling",
  index_clause: "Index clause",
  index_risk: "Index risk",
  relationship: "Relationship",
};

export const STATUS_META: Record<string, { label: string; dot: string }> = {
  open: { label: "Open", dot: "bg-blue-500" },
  running: { label: "Running", dot: "bg-blue-500" },
  final_offer: { label: "Final offer", dot: "bg-amber-500" },
  agreed: { label: "Agreed", dot: "bg-emerald-500" },
  done: { label: "Done", dot: "bg-emerald-500" },
  walked_away: { label: "Walked away", dot: "bg-slate-400" },
  no_bid: { label: "No bid", dot: "bg-slate-400" },
  lost: { label: "Lost", dot: "bg-slate-400" },
  killed: { label: "Stopped", dot: "bg-slate-400" },
  paused: { label: "Paused", dot: "bg-slate-400" },
  waiting_approval: { label: "Needs approval", dot: "bg-violet-500" },
  suggest_only: { label: "Suggestions only", dot: "bg-violet-400" },
  ready: { label: "Ready", dot: "bg-slate-300" },
  error: { label: "Error", dot: "bg-red-500" },
};

export function titleCase(s: string): string {
  return s.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());
}

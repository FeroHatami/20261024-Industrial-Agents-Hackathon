export type Terms = Record<string, string | number | null>;
export type Breakdown = Record<string, number>;

export interface TermSheet {
  term_sheet_id: string | null;
  terms: Terms;
  c: number | null;
  breakdown: Breakdown;
  standing?: boolean;
}

export type ClaimResult = "verified" | "contradicted" | "irrelevant" | "duplicate" | null;
export interface Claim {
  sentence: string;
  refs: string[];
  result: ClaimResult;
}
export interface AttachmentRef {
  id: string;
  name: string;
  type: string;
}

export interface EmailItem {
  type: "email";
  key: string;
  id: number;
  direction: "in" | "out";
  from: string;
  subject: string;
  body: string;
  ts: number;
  status: string | null;
  message_id: string | null;
  refs: string[];
  term_sheets: TermSheet[];
  claims: Claim[];
  attachments: AttachmentRef[];
  unread: boolean;
}
export interface ReasoningItem {
  type: "reasoning";
  key: string;
  agent: string;
  kind: string;
  text: string;
  data: Record<string, unknown>;
  ts: number;
}
export interface ApprovalItem {
  type: "approval";
  key: string;
  approval_id: number;
  kind: "send" | "accept" | "walk";
  status: "pending" | "approved" | "rejected" | "suggested";
  reason: string;
  approver: string | null;
  note: string;
  decided_by: string | null;
  summary: { terms: Terms; subject: string | null; body: string | null };
  ts: number;
}
export interface SystemItem {
  type: "system";
  key: string;
  text: string;
  kind: string;
  ts: number;
  data?: Record<string, unknown>;
}
export interface NoteItem {
  type: "note";
  key: string;
  text: string;
  ts: number;
}
export type TimelineItem = EmailItem | ReasoningItem | ApprovalItem | SystemItem | NoteItem;

export interface CopilotItem {
  type: "user" | "assistant";
  key: string;
  text: string;
  intent?: string;
  actions?: { type: string; [k: string]: unknown }[];
  ts: number;
}

export interface ThreadChat {
  chat_id: string;
  case_id: string;
  case_title: string;
  case_type: string;
  type_label: string;
  case_status: string;
  supplier_id: string;
  supplier_name: string;
  category: string | null;
  status: string;
  preview: string;
  last_ts: number;
  unread: number;
  saved_eur: number | null;
  category_goal: string | null;
}
export interface AgentChat {
  chat_id: string;
  name: string;
  blurb: string;
}
export interface Chats {
  copilot: { chat_id: string; name: string };
  threads: ThreadChat[];
  agents: AgentChat[];
  approvals: number;
}

export interface CaseRow {
  case_id: string;
  title: string;
  type: string;
  status: string;
  env_kind: string;
  run_id: string | null;
  result: Record<string, unknown> | null;
  policy: Policy;
  pending_approvals: number;
}
export interface Policy {
  level: Level;
  approval_threshold_eur: number;
  md_threshold_eur: number;
  max_rounds: number;
}
export type Level = "L0" | "L1" | "L2" | "L3";

export interface Figures {
  c_open: number | null;
  c_now: number | null;
  c_alt: number | null;
  c_best: number | null;
  saved_eur: number | null;
  saved_pct: number | null;
  score: number | null;
  deal: boolean | null;
  breakdown: Breakdown | null;
}
export interface CaseFile {
  case_id: string;
  type: string;
  title: string;
  briefing: string;
  trigger_doc?: string;
  parts: string[];
  suppliers: string[];
  negotiable: string[];
  fixed_terms: Terms;
  term_options: Record<string, (string | number)[]>;
  buyer: {
    need_per_year: number;
    horizon_years: number;
    current_unit_price: number;
    fallback_unit_price: number;
    category_goal: string;
    reference_payment_days: number;
    must_haves: unknown[];
    alternative: { kind: string; ref?: string; terms?: Terms };
    [k: string]: unknown;
  };
}
export interface Dossier {
  supplier_id: string;
  part_id: string;
  tags: string[];
  full_cost: number | null;
  cost_source: string;
  justified_index_pct: number | null;
  evidence: string[];
  tag_evidence?: Record<string, string>;
  profile?: { name: string; country: string; category: string; part: string; payment_days: number; incoterm: string };
  [k: string]: unknown;
}
export interface CaseDetail {
  case_id: string;
  title: string;
  type: string;
  status: string;
  case_file: CaseFile;
  result: Record<string, unknown> | null;
  run_id: string | null;
  policy: Policy;
  threads: { id: number; thread_id: string; supplier_id: string; status: string; standing_c: number | null }[];
  approvals: ApprovalRow[];
  figures: Figures;
  dossier: Dossier | null;
}
export interface ApprovalRow {
  id: number;
  case_id: string;
  thread_id: string;
  kind: string;
  payload: { terms?: Terms; message?: { subject?: string; body?: string } };
  reason: string;
  approver: string | null;
  status: string;
  note: string;
  case_title?: string;
}
export interface Settings {
  autonomy: Level;
  policy: Policy;
  llm: { enabled: boolean; model: string; budget_usd: number; used_usd: number; calls: number };
  mail: { transport: string; external_allowed: boolean; enabled: boolean };
  read_only: boolean;
  demo_delay_s: number;
}
export interface BenchRow {
  case: string;
  type: string;
  personas: string[];
  deal: boolean;
  c_open: number;
  c_deal: number | null;
  c_alt: number | null;
  c_best: number | null;
  score: number | null;
  naive_score: number | null;
  rounds: number;
  guard_violations: number;
  contradicted: number;
}
export interface Bench {
  stamp: string;
  env: string;
  summary: {
    cases: number;
    avg_score: number;
    avg_naive_score: number;
    guard_violations: number;
    contradicted: number;
    deals: number;
  };
  rows: BenchRow[];
}
export interface RunEvent {
  kind: string;
  case_id: string;
  why: string;
  data: Record<string, unknown>;
  t: number;
}
export interface CopilotReply {
  reply: string;
  intent: string;
  actions: { type: string; [k: string]: unknown }[];
  suggestions: string[];
}

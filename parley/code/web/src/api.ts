import type {
  ApprovalRow,
  Bench,
  CaseDetail,
  CaseRow,
  Chats,
  CopilotItem,
  CopilotReply,
  Level,
  RunEvent,
  Settings,
  TimelineItem,
} from "./types";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

type Listener = (message: string) => void;
const errorListeners = new Set<Listener>();
export const onApiError = (fn: Listener) => {
  errorListeners.add(fn);
  return () => {
    errorListeners.delete(fn);
  };
};

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`/api${path}`, {
      headers: init?.body ? { "content-type": "application/json" } : undefined,
      ...init,
    });
  } catch {
    errorListeners.forEach((f) => f("Can't reach the Parley server. Is it running on :8000?"));
    throw new ApiError(0, "network error");
  }
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const j = await res.json();
      detail = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail ?? j);
    } catch {
      /* keep statusText */
    }
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

const post = <T>(path: string, body?: unknown) =>
  req<T>(path, { method: "POST", body: JSON.stringify(body ?? {}) });

const enc = encodeURIComponent;

export const api = {
  health: () => req<{ ok: boolean; read_only: boolean }>("/health"),
  chats: () => req<Chats>("/chats"),
  cases: () => req<CaseRow[]>("/cases"),
  caseDetail: (id: string) => req<CaseDetail>(`/cases/${enc(id)}`),
  createCase: (body: { case_ref?: string; email?: string; level?: Level; env_kind?: string }) =>
    post<{ case_id: string }>("/cases", body),
  caseAction: (id: string, action: "start" | "pause" | "resume" | "kill") =>
    post<{ ok?: boolean }>(`/cases/${enc(id)}/${action}`),
  messages: (chatId: string, caseId?: string) =>
    req<TimelineItem[]>(`/chats/${enc(chatId)}/messages?${caseId ? `case_id=${enc(caseId)}&` : ""}mark_read=true`),
  copilotMessages: () => req<CopilotItem[]>("/chats/copilot/messages"),
  instruction: (chatId: string, text: string) => post(`/chats/${enc(chatId)}/instruction`, { text }),
  copilot: (text: string, case_id?: string) => post<CopilotReply>("/copilot", { text, case_id }),
  approvals: (status: "pending" | "all" = "pending") => req<ApprovalRow[]>(`/approvals?status=${status}`),
  decide: (id: number, decision: "approve" | "reject", note = "") =>
    post(`/approvals/${id}`, { decision, note }),
  runs: () => req<{ run_id: string; files: string[] }[]>("/runs"),
  run: (id: string) => req<Record<string, RunEvent[]>>(`/runs/${enc(id)}`),
  bench: () => req<Partial<Bench>>("/bench/latest").then((b) => (b && b.rows ? (b as Bench) : null)),
  settings: () => req<Settings>("/settings"),
  putSettings: (body: Partial<{ autonomy: Level; llm_enabled: boolean }>) =>
    req<Settings>("/settings", { method: "PUT", body: JSON.stringify(body) }),
  attachment: (id: string) =>
    req<{ id: string; name: string; type: string; text?: string }>(`/attachments/${enc(id)}`),
  memory: (supplierId: string) => req<MemoryRow[]>(`/suppliers/${enc(supplierId)}/memory`),
};

export interface MemoryRow {
  supplier_id: string;
  case_id: string;
  outcome: string;
  summary: string;
  ts: number;
}

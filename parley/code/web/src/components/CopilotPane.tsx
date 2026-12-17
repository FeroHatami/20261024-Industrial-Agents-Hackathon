import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Send, Sparkles } from "lucide-react";
import { api, ApiError } from "../api";
import type { CopilotItem } from "../types";
import { Skeleton } from "./ui";
import { useToast } from "./Toast";

const DEFAULT_PROMPTS = ["Why this offer?", "Show dossier", "Start P01", "Run all sims", "What needs my approval?"];

export function CopilotPane({ contextCase }: { contextCase: string | null }) {
  const qc = useQueryClient();
  const toast = useToast();
  const [text, setText] = useState("");
  const [pending, setPending] = useState<string | null>(null);
  const [suggestions, setSuggestions] = useState<string[]>(DEFAULT_PROMPTS);
  const q = useQuery({ queryKey: ["messages", "copilot"], queryFn: api.copilotMessages, refetchInterval: 8000 });
  const bottom = useRef<HTMLDivElement>(null);
  const send = useMutation({
    mutationFn: (t: string) => api.copilot(t, contextCase ?? undefined),
    onMutate: (t) => setPending(t),
    onSuccess: (r) => {
      if (r.suggestions?.length) setSuggestions(r.suggestions);
      qc.invalidateQueries();
    },
    onError: (e) => toast(e instanceof ApiError ? e.message : "The copilot is unavailable"),
    onSettled: () => setPending(null),
  });
  const items: CopilotItem[] = q.data ?? [];
  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [items.length, pending]);
  const submit = (t: string) => {
    if (!t.trim() || send.isPending) return;
    setText("");
    send.mutate(t.trim());
  };
  return (
    <div className="flex min-w-0 flex-1 flex-col">
      <header className="flex items-center gap-3 border-b border-line bg-white px-5 py-3">
        <div className="flex h-11 w-11 items-center justify-center rounded-full bg-gradient-to-br from-brand-500 to-violet-500 text-white">
          <Sparkles size={20} />
        </div>
        <div>
          <h2 className="text-[15px] font-semibold text-slate-900">Buyer Copilot</h2>
          <p className="text-xs text-slate-500">
            Ask why we offered something, open dossiers, start or approve negotiations
            {contextCase ? ` · context: ${contextCase.replace("case:", "")}` : ""}
          </p>
        </div>
      </header>
      <div className="scroll-thin chat-bg flex-1 space-y-3 overflow-y-auto px-6 py-5">
        {q.isLoading && <Skeleton className="h-16 w-1/2" />}
        {!q.isLoading && items.length === 0 && !pending && (
          <div className="mx-auto mt-10 max-w-md rounded-2xl bg-white p-5 text-center shadow-card">
            <Sparkles className="mx-auto mb-2 text-brand-500" />
            <p className="text-sm font-semibold text-slate-800">Hi, I'm your buyer copilot.</p>
            <p className="mt-1 text-sm text-slate-500">
              I read the event log, so I can tell you exactly why each offer was made. Try one of the prompts below.
            </p>
          </div>
        )}
        {items.map((m) => (
          <Bubble key={m.key} mine={m.type === "user"} text={m.text} actions={m.actions} />
        ))}
        {pending && <Bubble mine text={pending} />}
        {send.isPending && (
          <div className="flex gap-1 pl-2" data-testid="typing">
            {[0, 1, 2].map((i) => (
              <span key={i} className="typing-dot h-2 w-2 rounded-full bg-slate-400" />
            ))}
          </div>
        )}
        <div ref={bottom} />
      </div>
      <div className="border-t border-line bg-white px-5 py-3">
        <div className="mb-2 flex flex-wrap gap-1.5">
          {suggestions.map((s) => (
            <button
              key={s}
              onClick={() => submit(s)}
              className="rounded-full border border-line bg-white px-3 py-1 text-xs font-medium text-slate-600 hover:border-brand-500 hover:text-brand-700"
            >
              {s}
            </button>
          ))}
        </div>
        <form
          className="flex items-center gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            submit(text);
          }}
        >
          <input
            aria-label="Message the copilot"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Ask the copilot…"
            className="flex-1 rounded-xl border border-line bg-slate-50 px-3.5 py-2.5 text-sm outline-none focus:border-brand-500 focus:bg-white"
          />
          <button
            type="submit"
            aria-label="Send"
            disabled={!text.trim() || send.isPending}
            className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600 text-white hover:bg-brand-700 disabled:opacity-50"
          >
            <Send size={16} />
          </button>
        </form>
      </div>
    </div>
  );
}

function Bubble({ mine, text, actions }: { mine: boolean; text: string; actions?: CopilotItem["actions"] }) {
  return (
    <div className={`bubble-in flex ${mine ? "justify-end" : "justify-start"}`} data-testid={mine ? "copilot-user" : "copilot-reply"}>
      <div
        className={`max-w-[72%] whitespace-pre-wrap rounded-2xl border px-3.5 py-2.5 text-[13.5px] leading-relaxed shadow-card ${
          mine ? "rounded-br-md border-mine-line bg-mine" : "rounded-bl-md border-line bg-white"
        }`}
      >
        {text}
        {!mine && actions && actions.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-1.5">
            {actions.map((a, i) => (
              <span key={i} className="rounded-full bg-brand-50 px-2 py-0.5 text-[11px] font-medium text-brand-700">
                {a.type}
                {typeof a.case_id === "string" ? ` · ${a.case_id.replace("case:", "")}` : ""}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

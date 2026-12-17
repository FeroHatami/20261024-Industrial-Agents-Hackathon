import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { AlertTriangle, CheckCircle2, X } from "lucide-react";
import { onApiError } from "../api";

interface ToastMsg {
  id: number;
  text: string;
  tone: "error" | "ok";
}
const Ctx = createContext<(text: string, tone?: "error" | "ok") => void>(() => {});
export const useToast = () => useContext(Ctx);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastMsg[]>([]);
  const nextId = useRef(1);
  const push = useCallback((text: string, tone: "error" | "ok" = "error") => {
    const id = nextId.current++;
    setToasts((t) => (t.some((x) => x.text === text) ? t : [...t, { id, text, tone }]));
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), tone === "ok" ? 2500 : 5000);
  }, []);
  useEffect(() => onApiError((m) => push(m, "error")), [push]);
  return (
    <Ctx.Provider value={push}>
      {children}
      <div className="pointer-events-none fixed bottom-5 left-1/2 z-50 flex -translate-x-1/2 flex-col gap-2">
        {toasts.map((t) => (
          <div
            key={t.id}
            role="alert"
            className="bubble-in pointer-events-auto flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2.5 text-sm text-white shadow-pop"
          >
            {t.tone === "error" ? (
              <AlertTriangle size={16} className="text-amber-400" />
            ) : (
              <CheckCircle2 size={16} className="text-emerald-400" />
            )}
            {t.text}
            <button
              aria-label="Dismiss"
              className="ml-2 text-slate-400 hover:text-white"
              onClick={() => setToasts((x) => x.filter((y) => y.id !== t.id))}
            >
              <X size={14} />
            </button>
          </div>
        ))}
      </div>
    </Ctx.Provider>
  );
}

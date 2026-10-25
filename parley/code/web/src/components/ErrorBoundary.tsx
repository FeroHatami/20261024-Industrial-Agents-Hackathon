import { Component, type ReactNode } from "react";

export class ErrorBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  state = { error: null as Error | null };
  static getDerivedStateFromError(error: Error) {
    return { error };
  }
  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div className="flex h-full flex-col items-center justify-center gap-3 p-8 text-center">
        <div className="text-lg font-semibold text-slate-800">Something went wrong in the cockpit</div>
        <pre className="max-w-xl whitespace-pre-wrap text-xs text-slate-500">{this.state.error.message}</pre>
        <button
          className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white"
          onClick={() => {
            this.setState({ error: null });
            window.location.assign("/");
          }}
        >
          Reload
        </button>
      </div>
    );
  }
}

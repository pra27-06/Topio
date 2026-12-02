"use client";

import { AlertTriangle, RotateCcw } from "lucide-react";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <html lang="en">
      <body
        className="flex min-h-screen items-center justify-center p-6 text-slate-900 antialiased"
        style={{
          background:
            "radial-gradient(at 10% 10%, #ede9fe 0px, transparent 50%), radial-gradient(at 90% 15%, #e0f2fe 0px, transparent 48%), #fafaff",
        }}
      >
        <div
          className="w-full max-w-md space-y-4 rounded-2xl border border-white/80 bg-white/85 p-6 text-center shadow-lg backdrop-blur-md"
        >
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-amber-100 text-amber-700">
            <AlertTriangle className="h-6 w-6" />
          </div>
          <div className="space-y-1">
            <h2 className="text-lg font-extrabold text-slate-900">
              Topio Workspace Interrupted
            </h2>
            <p className="text-xs leading-relaxed text-slate-600">
              {error?.message || "A critical application error occurred. Reload to recover."}
            </p>
          </div>
          <button
            type="button"
            onClick={() => {
              reset();
              window.location.reload();
            }}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-violet-600 px-4 py-2.5 text-sm font-bold text-white shadow-xs transition hover:bg-violet-700"
          >
            <RotateCcw className="h-4 w-4" />
            Reload Workspace
          </button>
        </div>
      </body>
    </html>
  );
}

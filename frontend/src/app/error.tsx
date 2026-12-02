"use client";

import { AlertTriangle, RotateCcw } from "lucide-react";
import { useEffect } from "react";

export default function AppError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error("Topio workspace error:", error);
  }, [error]);

  return (
    <div className="flex min-h-[75vh] items-center justify-center p-6">
      <div className="glass-card w-full max-w-md space-y-4 p-6 text-center">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-amber-100 text-amber-700">
          <AlertTriangle className="h-6 w-6" />
        </div>
        <div className="space-y-1">
          <h2 className="text-lg font-extrabold text-slate-900">
            Something went wrong in Topio
          </h2>
          <p className="text-xs leading-relaxed text-slate-600">
            {error?.message || "An unexpected client error occurred while rendering this view."}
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
    </div>
  );
}

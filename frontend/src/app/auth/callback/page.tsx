"use client";

import { ArrowLeft, Loader2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { createClient } from "@/lib/supabase/client";

export default function SupabaseAuthCallbackPage() {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function finalize() {
      try {
        const params = new URLSearchParams(window.location.search);
        const code = params.get("code");
        const errorDesc = params.get("error_description") || params.get("error");
        if (errorDesc) {
          throw new Error(errorDesc);
        }

        const pendingRole =
          params.get("role") || window.sessionStorage.getItem("topio_pending_oauth_role");
        window.sessionStorage.removeItem("topio_pending_oauth_role");

        const supabase = createClient();
        if (code) {
          const { error: exErr } = await supabase.auth.exchangeCodeForSession(code);
          if (exErr) throw new Error(exErr.message);
        }

        const { data: sessData } = await supabase.auth.getSession();
        const user = sessData.session?.user;
        if (!user) {
          throw new Error("Could not complete Google authentication.");
        }

        const meta = (user.user_metadata ?? {}) as Record<string, unknown>;
        if (
          (pendingRole === "student" || pendingRole === "teacher") &&
          !meta.account_role
        ) {
          await supabase.auth.updateUser({
            data: {
              account_role: pendingRole,
              role: pendingRole === "teacher" ? "institute_admin" : "student",
            },
          });
        }

        if (active) {
          router.replace("/studio");
        }
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : "Google sign-in failed.");
        }
      }
    }
    void finalize();
    return () => {
      active = false;
    };
  }, [router]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#FCFBF8] p-4 text-slate-900">
      <div className="w-full max-w-md rounded-2xl border border-violet-200 bg-white p-6 text-center shadow-xl">
        {error ? (
          <div className="space-y-4">
            <h1 className="text-lg font-extrabold text-slate-950">Google Sign-In Error</h1>
            <p className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700">
              {error}
            </p>
            <Link
              href="/"
              className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2 text-xs font-bold text-white hover:bg-slate-800"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Return to Login
            </Link>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-3 py-4">
            <Loader2 className="h-6 w-6 animate-spin text-violet-600" />
            <h1 className="text-base font-extrabold text-slate-950">
              Connecting Your Google Account...
            </h1>
            <p className="text-xs text-slate-500">Opening Topio Study Studio.</p>
          </div>
        )}
      </div>
    </div>
  );
}

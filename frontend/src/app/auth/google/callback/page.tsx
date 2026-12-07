"use client";

import { ArrowLeft, Loader2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { type AccountRole, useWorkspace } from "@/components/workspace/WorkspaceProvider";

function decodeJwtNonce(token: string): string | null {
  try {
    const parts = token.split(".");
    if (parts.length !== 3) return null;
    const json = atob(parts[1].replace(/-/g, "+").replace(/_/g, "/"));
    const payload = JSON.parse(json) as { nonce?: string };
    return typeof payload.nonce === "string" ? payload.nonce : null;
  } catch {
    return null;
  }
}

export default function GoogleOAuthCallbackPage() {
  const router = useRouter();
  const { completeGoogleIdToken } = useWorkspace();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function finalize() {
      try {
        const hash = window.location.hash.startsWith("#")
          ? window.location.hash.slice(1)
          : window.location.hash;
        const hashParams = new URLSearchParams(hash);
        const searchParams = new URLSearchParams(window.location.search);

        const oauthErr =
          hashParams.get("error_description") ||
          hashParams.get("error") ||
          searchParams.get("error");
        if (oauthErr) {
          throw new Error(oauthErr);
        }

        const idToken = hashParams.get("id_token");
        if (!idToken) {
          throw new Error("Google sign-in did not return an ID token.");
        }

        const expectedNonce = window.sessionStorage.getItem("topio_google_nonce");
        const tokenNonce = decodeJwtNonce(idToken);
        if (expectedNonce && tokenNonce !== expectedNonce) {
          throw new Error("Google sign-in security check (nonce mismatch) failed.");
        }

        const stateRole =
          hashParams.get("state") || window.sessionStorage.getItem("topio_pending_oauth_role");
        const role: AccountRole = stateRole === "teacher" ? "teacher" : "student";

        window.sessionStorage.removeItem("topio_google_nonce");
        window.sessionStorage.removeItem("topio_pending_oauth_role");

        await completeGoogleIdToken(idToken, role);
        if (active) {
          router.replace("/studio");
        }
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : "Google authentication failed.");
        }
      }
    }
    void finalize();
    return () => {
      active = false;
    };
  }, [completeGoogleIdToken, router]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#FCFBF8] p-4 text-slate-900">
      <div className="w-full max-w-md rounded-2xl border border-violet-200 bg-white p-6 text-center shadow-xl">
        {error ? (
          <div className="space-y-4">
            <h1 className="text-lg font-extrabold text-slate-950">Google Sign-In Failed</h1>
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
              Signing You In with Google...
            </h1>
            <p className="text-xs text-slate-500">Verifying your account and opening Studio.</p>
          </div>
        )}
      </div>
    </div>
  );
}

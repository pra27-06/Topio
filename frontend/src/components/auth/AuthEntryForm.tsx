"use client";

import {
  ArrowRight,
  CheckCircle2,
  GraduationCap,
  Lock,
  Mail,
  School,
  Sparkles,
  User,
} from "lucide-react";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import { type AccountRole, useWorkspace } from "@/components/workspace/WorkspaceProvider";

interface AuthEntryFormProps {
  defaultTab?: "signin" | "signup";
  defaultRole?: AccountRole;
  onSuccess?: () => void;
  compact?: boolean;
}

export function AuthEntryForm({
  defaultTab = "signup",
  defaultRole = "student",
  onSuccess,
  compact = false,
}: AuthEntryFormProps) {
  const router = useRouter();
  const { signIn, signUp, signInWithGoogle } = useWorkspace();

  const [tab, setTab] = useState<"signin" | "signup">(defaultTab);
  const [role, setRole] = useState<AccountRole>(defaultRole);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [googleLoading, setGoogleLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

  async function handleGoogleContinue() {
    setError(null);
    setInfo(null);
    setGoogleLoading(true);
    try {
      await signInWithGoogle({ role });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not launch Google sign-in.");
      setGoogleLoading(false);
    }
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setInfo(null);
    setSubmitting(true);
    try {
      if (tab === "signin") {
        await signIn(email.trim(), password);
        onSuccess?.();
        router.push("/studio");
      } else {
        const msg = await signUp(email.trim(), password, {
          role,
          fullName: fullName.trim(),
        });
        if (msg) {
          setInfo(msg);
        } else {
          onSuccess?.();
          router.push("/studio");
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-4">
      {/* Login vs Create Account Switch */}
      <div className="grid grid-cols-2 rounded-xl bg-slate-100/90 p-1 text-xs font-bold">
        <button
          type="button"
          onClick={() => {
            setTab("signin");
            setError(null);
            setInfo(null);
          }}
          className={`rounded-lg py-2 transition ${
            tab === "signin"
              ? "bg-white text-violet-800 shadow-xs"
              : "text-slate-600 hover:text-slate-900"
          }`}
        >
          Log In
        </button>
        <button
          type="button"
          onClick={() => {
            setTab("signup");
            setError(null);
            setInfo(null);
          }}
          className={`rounded-lg py-2 transition ${
            tab === "signup"
              ? "bg-white text-violet-800 shadow-xs"
              : "text-slate-600 hover:text-slate-900"
          }`}
        >
          Create Account
        </button>
      </div>

      {/* Role Selector (Required on Create Account) */}
      {tab === "signup" && (
        <div>
          <div className="mb-1.5 flex items-center justify-between">
            <span className="text-[11px] font-extrabold uppercase tracking-wide text-slate-600">
              Choose Account Type
            </span>
            <span className="text-[10px] font-semibold text-violet-700">
              Tailored tools coming per role
            </span>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => setRole("student")}
              className={`group relative rounded-xl border p-3 text-left transition ${
                role === "student"
                  ? "border-sky-400 bg-sky-50/95 ring-2 ring-sky-200"
                  : "border-slate-200 bg-white/80 hover:border-sky-300 hover:bg-sky-50/40"
              }`}
            >
              <div className="flex items-center justify-between">
                <span
                  className={`inline-flex h-7 w-7 items-center justify-center rounded-lg ${
                    role === "student"
                      ? "bg-sky-600 text-white"
                      : "bg-sky-100 text-sky-700"
                  }`}
                >
                  <GraduationCap className="h-4 w-4" />
                </span>
                {role === "student" && <CheckCircle2 className="h-4 w-4 text-sky-600" />}
              </div>
              <div className="mt-2 text-xs font-extrabold text-slate-900">Student Account</div>
              {!compact && (
                <p className="mt-0.5 text-[10px] leading-snug text-slate-500">
                  Notes, A4 sheets, syllabus tests &amp; important Qs
                </p>
              )}
            </button>

            <button
              type="button"
              onClick={() => setRole("teacher")}
              className={`group relative rounded-xl border p-3 text-left transition ${
                role === "teacher"
                  ? "border-violet-400 bg-violet-50/95 ring-2 ring-violet-200"
                  : "border-slate-200 bg-white/80 hover:border-violet-300 hover:bg-violet-50/40"
              }`}
            >
              <div className="flex items-center justify-between">
                <span
                  className={`inline-flex h-7 w-7 items-center justify-center rounded-lg ${
                    role === "teacher"
                      ? "bg-violet-600 text-white"
                      : "bg-violet-100 text-violet-700"
                  }`}
                >
                  <School className="h-4 w-4" />
                </span>
                {role === "teacher" && <CheckCircle2 className="h-4 w-4 text-violet-600" />}
              </div>
              <div className="mt-2 text-xs font-extrabold text-slate-900">Teacher Account</div>
              {!compact && (
                <p className="mt-0.5 text-[10px] leading-snug text-slate-500">
                  Custom-mark papers, answer keys, PPTX &amp; branding
                </p>
              )}
            </button>
          </div>
        </div>
      )}

      {/* Instant Google Sign-In / Google Account Creation */}
      <div>
        <button
          type="button"
          onClick={() => void handleGoogleContinue()}
          disabled={submitting || googleLoading}
          className="flex w-full items-center justify-center gap-2.5 rounded-xl border border-slate-300/90 bg-white py-2.5 text-xs font-extrabold text-slate-800 shadow-xs transition hover:border-slate-400 hover:bg-slate-50 disabled:opacity-50"
        >
          <svg
            aria-hidden="true"
            viewBox="0 0 24 24"
            className="h-4 w-4 shrink-0"
          >
            <path
              fill="#4285F4"
              d="M23.49 12.27c0-.79-.07-1.54-.2-2.27H12v4.3h6.45a5.52 5.52 0 0 1-2.39 3.62v3h3.87c2.26-2.08 3.56-5.15 3.56-8.65Z"
            />
            <path
              fill="#34A853"
              d="M12 24c3.24 0 5.95-1.07 7.93-2.91l-3.87-3c-1.07.72-2.44 1.15-4.06 1.15-3.12 0-5.77-2.11-6.72-4.96H1.28v3.1A12 12 0 0 0 12 24Z"
            />
            <path
              fill="#FBBC05"
              d="M5.28 14.28a7.21 7.21 0 0 1 0-4.56V6.62H1.28a12 12 0 0 0 0 10.76l4-3.1Z"
            />
            <path
              fill="#EA4335"
              d="M12 4.76c1.76 0 3.34.61 4.59 1.8l3.44-3.44C17.95 1.19 15.24 0 12 0A12 12 0 0 0 1.28 6.62l4 3.1c.95-2.85 3.6-4.96 6.72-4.96Z"
            />
          </svg>
          <span>
            {googleLoading
              ? "Opening Google..."
              : tab === "signin"
                ? "Continue with Google"
                : `Create ${role === "teacher" ? "Teacher" : "Student"} Account with Google`}
          </span>
        </button>

        <div className="relative mt-3 flex items-center gap-2">
          <span className="h-px flex-1 bg-slate-200" />
          <span className="shrink-0 whitespace-nowrap bg-white px-1 text-[10px] font-bold tracking-wider text-slate-400 uppercase">
            or use email
          </span>
          <span className="h-px flex-1 bg-slate-200" />
        </div>
      </div>

      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-2.5 text-xs">
        {tab === "signup" && (
          <div>
            <label className="mb-1 block font-bold text-slate-700">
              {role === "teacher" ? "Teacher / Institute Name" : "Full Name"}
            </label>
            <div className="relative">
              <User className="pointer-events-none absolute top-2.5 left-3 h-3.5 w-3.5 text-slate-400" />
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder={
                  role === "teacher" ? "e.g., Prof. Sharma / Apex Coaching" : "e.g., Aarav Patel"
                }
                className="w-full rounded-xl border border-slate-200 bg-white/95 py-2 pr-3 pl-8.5 text-xs font-medium text-slate-900 outline-none focus:border-violet-400 focus:ring-2 focus:ring-violet-100"
              />
            </div>
          </div>
        )}

        <div>
          <label className="mb-1 block font-bold text-slate-700">Email Address</label>
          <div className="relative">
            <Mail className="pointer-events-none absolute top-2.5 left-3 h-3.5 w-3.5 text-slate-400" />
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@school.in"
              className="w-full rounded-xl border border-slate-200 bg-white/95 py-2 pr-3 pl-8.5 text-xs font-medium text-slate-900 outline-none focus:border-violet-400 focus:ring-2 focus:ring-violet-100"
            />
          </div>
        </div>

        <div>
          <label className="mb-1 block font-bold text-slate-700">Password</label>
          <div className="relative">
            <Lock className="pointer-events-none absolute top-2.5 left-3 h-3.5 w-3.5 text-slate-400" />
            <input
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="At least 6 characters"
              className="w-full rounded-xl border border-slate-200 bg-white/95 py-2 pr-3 pl-8.5 text-xs font-medium text-slate-900 outline-none focus:border-violet-400 focus:ring-2 focus:ring-violet-100"
            />
          </div>
        </div>

        {error && (
          <p className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-[11px] font-semibold text-rose-700">
            {error}
          </p>
        )}
        {info && (
          <p className="rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-[11px] font-semibold text-emerald-700">
            {info}
          </p>
        )}

        <button
          type="submit"
          disabled={submitting}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 via-indigo-600 to-sky-600 py-2.5 text-xs font-extrabold text-white shadow-md transition hover:brightness-105 disabled:opacity-50"
        >
          {submitting ? (
            <span>Please wait...</span>
          ) : tab === "signin" ? (
            <>
              <span>Log In to Topio Studio</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </>
          ) : (
            <>
              <Sparkles className="h-3.5 w-3.5" />
              <span>
                Create {role === "teacher" ? "Teacher" : "Student"} Account
              </span>
            </>
          )}
        </button>
      </form>
    </div>
  );
}

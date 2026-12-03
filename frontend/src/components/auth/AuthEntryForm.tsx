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
  const { signIn, signUp, enterDemoRole, authConfigured } = useWorkspace();

  const [tab, setTab] = useState<"signin" | "signup">(defaultTab);
  const [role, setRole] = useState<AccountRole>(defaultRole);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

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

  function handleDemo(chosenRole: AccountRole) {
    enterDemoRole(chosenRole);
    onSuccess?.();
    router.push("/studio");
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
                  Notes, 9:16 sheets, syllabus tests &amp; important Qs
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

      {/* Instant One-Click Preview Entry */}
      <div className="border-t border-slate-200/80 pt-3">
        <div className="mb-1.5 text-center text-[10px] font-bold uppercase tracking-wider text-slate-400">
          {authConfigured ? "Or Instant Local Preview" : "Quick Instant Access (Local Studio)"}
        </div>
        <div className="grid grid-cols-2 gap-2">
          <button
            type="button"
            onClick={() => handleDemo("student")}
            className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-sky-200 bg-sky-50/80 px-2.5 py-2 text-[11px] font-bold text-sky-900 transition hover:bg-sky-100"
          >
            <GraduationCap className="h-3.5 w-3.5 text-sky-600" />
            Enter as Student
          </button>
          <button
            type="button"
            onClick={() => handleDemo("teacher")}
            className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-violet-200 bg-violet-50/80 px-2.5 py-2 text-[11px] font-bold text-violet-900 transition hover:bg-violet-100"
          >
            <School className="h-3.5 w-3.5 text-violet-600" />
            Enter as Teacher
          </button>
        </div>
      </div>
    </div>
  );
}

"use client";

import {
  Building2,
  Coins,
  FolderClock,
  GraduationCap,
  Lock,
  LogIn,
  LogOut,
  School,
  Sparkles,
  User,
  WifiOff,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState, type ReactNode } from "react";

import { AuthEntryForm } from "@/components/auth/AuthEntryForm";
import { useWorkspace } from "@/components/workspace/WorkspaceProvider";

function AuthModal({ onClose }: { onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-sm">
      <div className="glass-card animate-enter-up w-full max-w-md bg-white/95 p-6 shadow-xl">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-base font-extrabold text-slate-900">Account Access</h2>
            <p className="text-xs text-slate-500">
              Log in or create a Teacher / Student account
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <AuthEntryForm defaultTab="signin" onSuccess={onClose} compact />
      </div>
    </div>
  );
}

export default function DashboardLayout({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const {
    studioTrack,
    setStudioTrack,
    language,
    setLanguage,
    outputKind,
    quota,
    backendOnline,
    userEmail,
    userName,
    accountRole,
    signOut,
  } = useWorkspace();
  const [authModalOpen, setAuthModalOpen] = useState(false);

  const isCheatSheet = outputKind === "cheat_sheet";

  const navItems = [
    { href: "/studio", label: "Generate", icon: Sparkles },
    { href: "/history", label: "Library", icon: FolderClock },
    { href: "/branding", label: "Branding Studio", icon: Building2 },
  ];

  async function handleSignOut() {
    await signOut();
    if (typeof window !== "undefined") {
      window.sessionStorage.setItem("topio_skip_intro_once", "1");
    }
    router.push("/");
  }

  return (
    <div className="flex min-h-screen flex-col lg:flex-row">
      {authModalOpen && <AuthModal onClose={() => setAuthModalOpen(false)} />}

      {/* Slim Left Sidebar */}
      <aside className="flex w-full shrink-0 flex-row items-center justify-between border-b border-white/70 bg-white/65 px-4 py-3 backdrop-blur-md lg:w-60 lg:flex-col lg:items-stretch lg:border-r lg:border-b-0 lg:px-4 lg:py-6">
        <Link href="/" className="flex flex-col items-start gap-1 lg:mb-8">
          <img
            src="/topio-logo.png"
            alt="Topio"
            className="h-11 w-auto object-contain drop-shadow-xs"
          />
          <div className="hidden text-[11px] font-semibold text-slate-500 lg:block">
            Exam-Ready AI Studio
          </div>
        </Link>

        <nav className="flex flex-row gap-1.5 lg:flex-1 lg:flex-col">
          {navItems.map((item) => {
            const active = pathname === item.href;
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-semibold transition ${
                  active
                    ? "bg-violet-100/90 text-violet-800 shadow-xs"
                    : "text-slate-600 hover:bg-white/80 hover:text-slate-900"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span className="hidden sm:inline">{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="hidden rounded-xl border border-white/80 bg-white/75 p-3 lg:block">
          <div className="flex items-center justify-between gap-2">
            <span className="truncate text-xs font-bold text-slate-800">
              {userName || userEmail || (quota.is_dev_bypass ? "Dev Studio" : "Topio User")}
            </span>
            <span
              className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                accountRole === "teacher"
                  ? "bg-violet-100 text-violet-800"
                  : "bg-sky-100 text-sky-800"
              }`}
            >
              {accountRole === "teacher" ? "Teacher" : "Student"}
            </span>
          </div>
          <p className="mt-1 text-[11px] text-slate-500">
            Zero-prompt CBSE &amp; B.Tech material engine
          </p>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex flex-1 flex-col p-3 sm:p-5">
        {/* Top Floating Glass Navbar */}
        <header className="glass-nav mb-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl px-4 py-2.5">
          {/* Role-scoped Track Selector: Student -> School/College (2); Teacher -> Teacher (1) */}
          <div className="flex flex-wrap items-center gap-2">
            {accountRole === "teacher" ? (
              <div className="inline-flex flex-wrap rounded-xl bg-slate-100/90 p-1">
                <button
                  type="button"
                  onClick={() => setStudioTrack("teacher")}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-bold text-white shadow-xs transition"
                >
                  <Building2 className="h-3.5 w-3.5" />
                  Teacher (School / Coaching)
                </button>
              </div>
            ) : (
              <div className="inline-flex flex-wrap rounded-xl bg-slate-100/90 p-1">
                <button
                  type="button"
                  onClick={() => setStudioTrack("school_student")}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-bold transition ${
                    studioTrack === "school_student"
                      ? "bg-violet-600 text-white shadow-xs"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  <School className="h-3.5 w-3.5" />
                  School (6–12)
                </button>
                <button
                  type="button"
                  onClick={() => setStudioTrack("college_student")}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-bold transition ${
                    studioTrack === "college_student"
                      ? "bg-sky-600 text-white shadow-xs"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  <GraduationCap className="h-3.5 w-3.5" />
                  College
                </button>
              </div>
            )}

            {/* Segmented Language Toggle Pill */}
            {isCheatSheet ? (
              <div
                title="A4 Vertical Cheat Sheets are always generated in Simple English for maximum clarity."
                className="inline-flex items-center gap-1.5 rounded-xl border border-pink-200 bg-pink-50 px-3 py-1.5 text-xs font-bold text-pink-800"
              >
                <Lock className="h-3.5 w-3.5" />
                Simple English (Locked)
              </div>
            ) : (
              <div className="inline-flex rounded-xl bg-slate-100/90 p-1">
                <button
                  type="button"
                  onClick={() => setLanguage("Hinglish")}
                  className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                    language === "Hinglish"
                      ? "bg-white text-violet-700 shadow-xs"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  Hinglish
                </button>
                <button
                  type="button"
                  onClick={() => setLanguage("Formal English")}
                  className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                    language === "Formal English"
                      ? "bg-white text-slate-900 shadow-xs"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  English
                </button>
              </div>
            )}
          </div>

          {/* Right Status Badges, Branding & Role-Aware Auth Controls */}
          <div className="flex flex-wrap items-center gap-2">
            {!backendOnline && (
              <div className="inline-flex items-center gap-1.5 rounded-xl border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-[11px] font-bold text-amber-800">
                <WifiOff className="h-3.5 w-3.5" />
                Backend Reconnecting...
              </div>
            )}

            <div className="inline-flex items-center gap-1.5 rounded-xl border border-amber-200 bg-amber-100/90 px-3 py-1.5 text-xs font-bold text-amber-900">
              <Coins className="h-3.5 w-3.5 text-amber-700" />
              <span>
                {quota.remaining}/{quota.daily_limit} Daily Credits
              </span>
            </div>

            <Link
              href="/branding"
              className="inline-flex items-center gap-1.5 rounded-xl border border-violet-200 bg-violet-50/90 px-3 py-1.5 text-xs font-bold text-violet-800 transition hover:bg-violet-100"
            >
              <Building2 className="h-3.5 w-3.5" />
              Institute Branding
            </Link>

            {userEmail ? (
              <button
                type="button"
                onClick={() => void handleSignOut()}
                title="Sign Out and return to Entry Page"
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-bold text-slate-700 transition hover:bg-slate-50"
              >
                <User className="h-3.5 w-3.5 text-violet-600" />
                <span className="max-w-[115px] truncate">{userName || userEmail}</span>
                <span
                  className={`rounded-md px-1.5 py-0.5 text-[10px] font-extrabold ${
                    accountRole === "teacher"
                      ? "bg-violet-100 text-violet-800"
                      : "bg-sky-100 text-sky-800"
                  }`}
                >
                  {accountRole === "teacher" ? "Teacher" : "Student"}
                </span>
                <LogOut className="h-3 w-3 text-slate-400" />
              </button>
            ) : (
              <button
                type="button"
                onClick={() => setAuthModalOpen(true)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-3 py-1.5 text-xs font-bold text-white transition hover:bg-slate-800"
              >
                <LogIn className="h-3.5 w-3.5" />
                Log In / Sign Up
              </button>
            )}
          </div>
        </header>

        <main className="flex-1">{children}</main>
      </div>
    </div>
  );
}

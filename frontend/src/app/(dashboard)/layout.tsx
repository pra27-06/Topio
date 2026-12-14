"use client";

import {
  Building2,
  Crown,
  FolderClock,
  GraduationCap,
  LogIn,
  LogOut,
  MessageCircleQuestion,
  Search,
  Sparkles,
  User,
  WifiOff,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState, type ReactNode } from "react";

import { AuthEntryForm } from "@/components/auth/AuthEntryForm";
import { DoubtChatbot } from "@/components/workspace/DoubtChatbot";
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
    quota,
    backendOnline,
    userEmail,
    userName,
    accountRole,
    isAuthenticated,
    authReady,
    searchQuery,
    setSearchQuery,
    signOut,
  } = useWorkspace();
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [doubtChatOpen, setDoubtChatOpen] = useState(false);

  if (!authReady) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-[#F4F3FF] via-[#F9FAFF] to-[#EEF4FF] p-4">
        <div className="glass-card px-6 py-4 text-xs font-bold text-slate-600">
          Checking your Topio account session...
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-gradient-to-br from-[#F4F3FF] via-[#F9FAFF] to-[#EEF4FF] p-4">
        <div className="glass-card animate-enter-up w-full max-w-md border-white/95 bg-white/95 p-6 shadow-xl">
          <div className="mb-4 flex items-center justify-between gap-3 border-b border-slate-100 pb-3">
            <Link href="/" className="flex items-center gap-2">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src="/topio-logo.png" alt="Topio" className="h-9 w-auto object-contain" />
            </Link>
            <Link
              href="/"
              className="rounded-lg border border-slate-200 px-2.5 py-1 text-[11px] font-bold text-slate-600 transition hover:bg-slate-50"
            >
              Back to Home
            </Link>
          </div>
          <div className="mb-4">
            <h1 className="text-lg font-extrabold text-slate-900">Account Required</h1>
            <p className="mt-0.5 text-xs text-slate-600">
              Please log in or create your Student / Teacher account to access Topio Studio and generate notes, PPTs, cheat sheets, or question papers.
            </p>
          </div>
          <AuthEntryForm defaultTab="signin" compact />
        </div>
      </div>
    );
  }

  const navItems =
    accountRole === "teacher"
      ? [
          { href: "/studio", label: "Studio", icon: Sparkles },
          { href: "/history", label: "History", icon: FolderClock },
          { href: "/library", label: "Notes Vault", icon: GraduationCap },
          { href: "/branding", label: "Branding", icon: Building2 },
          { href: "/upgrade", label: "Upgrade", icon: Crown },
        ]
      : [
          { href: "/studio", label: "Studio", icon: Sparkles },
          { href: "/history", label: "History", icon: FolderClock },
          { href: "/library", label: "Notes Vault", icon: GraduationCap },
          { href: "/upgrade", label: "Upgrade", icon: Crown },
        ];

  const creditPct =
    quota.daily_limit > 0
      ? Math.min(100, Math.round((quota.remaining / quota.daily_limit) * 100))
      : 100;

  async function handleSignOut() {
    await signOut();
    router.push("/");
  }

  return (
    <div className="flex min-h-screen flex-col bg-gradient-to-br from-[#F4F3FF] via-[#F9FAFF] to-[#EEF4FF] lg:flex-row">
      {authModalOpen && <AuthModal onClose={() => setAuthModalOpen(false)} />}

      {/* Crisp Bento Left Sidebar */}
      <aside className="flex w-full shrink-0 flex-row items-center justify-between border-b border-slate-200/75 bg-white/90 px-4 py-3 backdrop-blur-md lg:w-56 lg:flex-col lg:items-stretch lg:border-r lg:border-b-0 lg:px-3.5 lg:py-5">
        {/* Topio Brand Logo */}
        <Link href="/" className="flex items-center justify-start gap-2 lg:mb-6 lg:justify-center">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/topio-logo.png"
            alt="Topio"
            className="h-10 w-auto object-contain drop-shadow-xs lg:h-11"
          />
        </Link>

        {/* Role-Scoped Navigation */}
        <nav className="flex flex-row gap-1 lg:flex-1 lg:flex-col lg:gap-1.5">
          {navItems.map((item) => {
            const active = pathname === item.href;
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-2.5 rounded-xl px-3 py-2 text-xs font-bold transition sm:text-sm ${
                  active
                    ? "bg-violet-100/90 text-violet-800 shadow-xs"
                    : "text-slate-600 hover:bg-slate-100/80 hover:text-slate-900"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span className="hidden sm:inline">{item.label}</span>
              </Link>
            );
          })}
        </nav>

        {/* Lower-Left Compact Credits Widget (Single Place Only, Ultra-Compact) */}
        <div className="hidden space-y-2 lg:block">
          <div className="rounded-xl border border-violet-100 bg-violet-50/55 px-2.5 py-2">
            <div className="flex items-center justify-between gap-1 text-[10px] font-bold">
              <span className="inline-flex items-center gap-1 text-slate-700 capitalize">
                <Crown className="h-3 w-3 text-amber-500" />
                {quota.tier || "free"} plan
              </span>
              <span className="text-violet-700">
                {quota.remaining}/{quota.daily_limit} left
              </span>
            </div>
            <div className="mt-1.5 h-1 w-full overflow-hidden rounded-full bg-slate-200/80">
              <div
                className="h-full rounded-full bg-gradient-to-r from-violet-500 to-indigo-500 transition-all"
                style={{ width: `${creditPct}%` }}
              />
            </div>
          </div>

          {/* Bottom User Row */}
          {userEmail ? (
            <button
              type="button"
              onClick={() => void handleSignOut()}
              title="Sign Out"
              className="flex w-full items-center justify-between gap-2 rounded-xl border border-slate-200/80 bg-white px-2.5 py-2 text-left transition hover:bg-slate-50"
            >
              <div className="flex min-w-0 items-center gap-2">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-violet-100 text-[11px] font-extrabold text-violet-700">
                  {(userName || userEmail).slice(0, 1).toUpperCase()}
                </span>
                <span className="truncate text-[11px] font-bold text-slate-800">
                  {userName || userEmail}
                </span>
              </div>
              <LogOut className="h-3.5 w-3.5 shrink-0 text-slate-400" />
            </button>
          ) : (
            <button
              type="button"
              onClick={() => setAuthModalOpen(true)}
              className="flex w-full items-center justify-center gap-1.5 rounded-xl bg-slate-900 px-3 py-2 text-[11px] font-bold text-white transition hover:bg-slate-800"
            >
              <LogIn className="h-3.5 w-3.5" />
              Log In / Sign Up
            </button>
          )}
        </div>
      </aside>

      {/* Right Main Area */}
      <div className="flex flex-1 flex-col p-2.5 sm:p-3.5">
        {/* Clean Minimal Top Bar (Search + Role Mode Pill — No Duplicate Credits) */}
        <header className="mb-3 flex flex-wrap items-center justify-between gap-2.5 rounded-2xl border border-white/80 bg-white/85 px-3 py-1.5 shadow-xs backdrop-blur-md">
          <div className="relative flex-1 min-w-[200px] max-w-md">
            <Search className="pointer-events-none absolute top-2.5 left-3 h-3.5 w-3.5 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search NCERT chapters, topics or syllabus..."
              className="w-full rounded-xl border border-slate-200/80 bg-slate-50/80 py-1.5 pr-3 pl-8 text-xs font-medium text-slate-800 placeholder:text-slate-400 outline-none focus:border-violet-400 focus:bg-white focus:ring-2 focus:ring-violet-100"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {!backendOnline && (
              <div className="inline-flex items-center gap-1.5 rounded-xl border border-amber-300 bg-amber-50 px-2.5 py-1 text-[11px] font-bold text-amber-800">
                <WifiOff className="h-3.5 w-3.5" />
                Reconnecting...
              </div>
            )}

            <button
              type="button"
              onClick={() => setDoubtChatOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-violet-200 bg-gradient-to-r from-violet-600 to-indigo-600 px-3 py-1.5 text-xs font-extrabold text-white shadow-xs transition hover:brightness-105"
            >
              <MessageCircleQuestion className="h-3.5 w-3.5" />
              <span>Ask Doubt AI</span>
            </button>

            <div
              className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-bold ${
                accountRole === "teacher"
                  ? "border border-indigo-200 bg-indigo-50 text-indigo-800"
                  : "border border-violet-200 bg-violet-50 text-violet-800"
              }`}
            >
              {accountRole === "teacher" ? (
                <>
                  <Building2 className="h-3.5 w-3.5" />
                  Teacher Mode
                </>
              ) : (
                <>
                  <GraduationCap className="h-3.5 w-3.5" />
                  Student Mode
                </>
              )}
            </div>

            {/* Compact mobile-only account button */}
            {userEmail ? (
              <button
                type="button"
                onClick={() => void handleSignOut()}
                className="inline-flex items-center gap-1 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-bold text-slate-700 lg:hidden"
              >
                <User className="h-3.5 w-3.5 text-violet-600" />
                <LogOut className="h-3 w-3 text-slate-400" />
              </button>
            ) : (
              <button
                type="button"
                onClick={() => setAuthModalOpen(true)}
                className="inline-flex items-center gap-1 rounded-xl bg-slate-900 px-2.5 py-1.5 text-xs font-bold text-white lg:hidden"
              >
                <LogIn className="h-3.5 w-3.5" />
                Log In
              </button>
            )}
          </div>
        </header>

        <main className="flex-1">{children}</main>
      </div>

      <DoubtChatbot
        open={doubtChatOpen}
        onOpen={() => setDoubtChatOpen(true)}
        onClose={() => setDoubtChatOpen(false)}
      />
    </div>
  );
}

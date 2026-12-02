"use client";

import {
  BookOpen,
  Building2,
  Coins,
  FolderClock,
  GraduationCap,
  Lock,
  School,
  Sparkles,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import {
  useWorkspace,
  WorkspaceProvider,
} from "@/components/workspace/WorkspaceProvider";

function DashboardShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const { mode, setMode, language, setLanguage, outputKind, quota } = useWorkspace();

  const isCheatSheet = outputKind === "cheat_sheet";

  const navItems = [
    { href: "/", label: "Generate", icon: Sparkles },
    { href: "/history", label: "Library", icon: FolderClock },
    { href: "/branding", label: "Branding Studio", icon: Building2 },
  ];

  return (
    <div className="flex min-h-screen flex-col lg:flex-row">
      {/* Slim Left Sidebar */}
      <aside className="flex w-full shrink-0 flex-row items-center justify-between border-b border-white/70 bg-white/65 px-4 py-3 backdrop-blur-md lg:w-60 lg:flex-col lg:items-stretch lg:border-r lg:border-b-0 lg:px-4 lg:py-6">
        <div className="flex items-center gap-2.5 lg:mb-8">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-violet-500 to-sky-500 text-white shadow-sm">
            <BookOpen className="h-5 w-5" />
          </div>
          <div>
            <div className="text-base font-extrabold tracking-tight text-slate-900">Topio</div>
            <div className="hidden text-[11px] font-medium text-slate-500 lg:block">
              Exam-Ready AI Studio
            </div>
          </div>
        </div>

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
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-800">
              {quota.is_dev_bypass ? "Dev Studio" : quota.tier === "institute_pro" ? "Institute Pro" : "Free Student"}
            </span>
            <span className="rounded-full bg-violet-100 px-2 py-0.5 text-[10px] font-bold text-violet-700">
              v1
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
          {/* Segmented Mode Switch Pill */}
          <div className="flex items-center gap-2">
            <div className="inline-flex rounded-xl bg-slate-100/90 p-1">
              <button
                type="button"
                onClick={() => setMode("school_cbse")}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                  mode === "school_cbse"
                    ? "bg-violet-600 text-white shadow-xs"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                <School className="h-3.5 w-3.5" />
                School CBSE
              </button>
              <button
                type="button"
                onClick={() => setMode("college_ug")}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                  mode === "college_ug"
                    ? "bg-sky-600 text-white shadow-xs"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                <GraduationCap className="h-3.5 w-3.5" />
                College
              </button>
            </div>

            {/* Segmented Language Toggle Pill */}
            {isCheatSheet ? (
              <div
                title="9:16 Cheat Sheets are always generated in Simple English for maximum clarity."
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

          {/* Right Status Badges & Branding Shortcut */}
          <div className="flex items-center gap-2.5">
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
          </div>
        </header>

        <main className="flex-1">{children}</main>
      </div>
    </div>
  );
}

export default function DashboardLayout({ children }: { children: ReactNode }) {
  return (
    <WorkspaceProvider>
      <DashboardShell>{children}</DashboardShell>
    </WorkspaceProvider>
  );
}

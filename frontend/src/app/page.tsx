"use client";

import { ArrowRight, FileCheck2, Layers, Presentation, Smartphone, Sparkles, UserCheck, X } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { AuthEntryForm } from "@/components/auth/AuthEntryForm";
import { StudyCanvasEngine } from "@/components/landing/StudyCanvasEngine";
import { TopioIntroSplash } from "@/components/landing/TopioIntroSplash";
import { type AccountRole, useWorkspace } from "@/components/workspace/WorkspaceProvider";

export default function EntryLandingPage() {
  const { isAuthenticated, userEmail, userName, accountRole, quota } = useWorkspace();

  const [showIntro, setShowIntro] = useState(true);
  const [introKey, setIntroKey] = useState(0);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [modalTab, setModalTab] = useState<"signin" | "signup">("signup");
  const [modalRole, setModalRole] = useState<AccountRole>("student");

  useEffect(() => {
    if (typeof window !== "undefined") {
      if (window.sessionStorage.getItem("topio_skip_intro_once") === "1") {
        window.sessionStorage.removeItem("topio_skip_intro_once");
        setShowIntro(false);
      }
    }
  }, []);

  function replayIntro() {
    setIntroKey((prev) => prev + 1);
    setShowIntro(true);
  }

  function openAuthModal(tab: "signin" | "signup", role: AccountRole = "student") {
    setModalTab(tab);
    setModalRole(role);
    setAuthModalOpen(true);
  }

  const outputPills = [
    { icon: Layers, label: "Notes" },
    { icon: Presentation, label: "Exam PPT" },
    { icon: Smartphone, label: "Cheat Sheet" },
    { icon: FileCheck2, label: "Test Paper" },
  ];

  return (
    <div className="relative flex min-h-screen flex-col overflow-x-clip text-slate-900">
      {/* Magical Opening Intro */}
      {showIntro && (
        <TopioIntroSplash key={introKey} onComplete={() => setShowIntro(false)} />
      )}

      {/* Clean Pastel Animated Study-Girl Live Wallpaper */}
      <StudyCanvasEngine />

      {/* Auth Modal */}
      {authModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/45 p-4 backdrop-blur-md">
          <div className="glass-card animate-enter-up w-full max-w-md border-white bg-white/95 p-6 shadow-2xl">
            <div className="mb-4 flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-violet-100 bg-white shadow-xs">
                  <img
                    src="/topio-icon.png"
                    alt="Topio emblem"
                    className="h-8 w-8 object-contain"
                  />
                </div>
                <div>
                  <h2 className="text-base font-extrabold text-slate-900">Welcome to Topio</h2>
                  <p className="text-[11px] font-medium text-slate-500">
                    Log in or create your account
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setAuthModalOpen(false)}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <AuthEntryForm
              defaultTab={modalTab}
              defaultRole={modalRole}
              onSuccess={() => setAuthModalOpen(false)}
            />
          </div>
        </div>
      )}

      {/* Minimal Glass Header */}
      <header className="glass-nav sticky top-0 z-40 rounded-none border-x-0 border-t-0">
        <div className="mx-auto flex h-14 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
          <Link href="/" className="flex items-center gap-2.5">
            <img
              src="/topio-logo.png"
              alt="Topio"
              className="h-10 w-auto object-contain drop-shadow-xs"
            />
          </Link>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={replayIntro}
              className="hidden items-center gap-1 rounded-xl border border-violet-200/80 bg-white/80 px-2.5 py-1.5 text-[11px] font-bold text-violet-700 transition hover:bg-white sm:inline-flex"
            >
              <Sparkles className="h-3 w-3" />
              <span>Replay Intro</span>
            </button>
            {isAuthenticated ? (
              <Link
                href="/studio"
                className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-sky-600 px-3.5 py-1.5 text-xs font-extrabold text-white shadow-sm transition hover:brightness-105"
              >
                <UserCheck className="h-3.5 w-3.5" />
                <span>
                  {userName || userEmail} ({accountRole === "teacher" ? "Teacher" : "Student"})
                </span>
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            ) : (
              <>
                <button
                  type="button"
                  onClick={() => openAuthModal("signin", "student")}
                  className="rounded-xl border border-slate-200 bg-white/90 px-3 py-1.5 text-xs font-bold text-slate-800 transition hover:bg-white"
                >
                  Log In
                </button>
                <button
                  type="button"
                  onClick={() => openAuthModal("signup", "student")}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-3.5 py-1.5 text-xs font-extrabold text-white shadow-sm transition hover:bg-slate-800"
                >
                  <Sparkles className="h-3.5 w-3.5 text-amber-300" />
                  Create Account
                </button>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Clean Single-Screen Hero (Airy & Uncluttered so Live Study Girl Breathes) */}
      <main className="relative z-10 flex flex-1 items-center">
        <section className="mx-auto w-full max-w-7xl px-4 py-8 sm:px-6 lg:py-10">
          <div className="grid items-start gap-8 lg:grid-cols-12">
            {/* Hero Left: Crisp Minimal Text + Generous Space Below for the Study Girl */}
            <div className="animate-enter-up space-y-5 pb-36 sm:pb-44 lg:col-span-7 lg:pt-4 lg:pb-48">
              <div className="inline-flex flex-wrap items-center gap-2 rounded-full border border-violet-200/90 bg-white/80 px-3 py-1 text-[11px] font-bold text-violet-800 shadow-xs backdrop-blur-md">
                <Sparkles className="h-3 w-3 text-violet-600" />
                <span>CBSE 6–12 · College · Coaching</span>
                <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] text-emerald-800">
                  {quota.remaining}/{quota.daily_limit} Credits
                </span>
              </div>

              <h1 className="text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl lg:leading-[1.08]">
                Study Smarter,{" "}
                <span className="bg-gradient-to-r from-violet-600 via-indigo-600 to-sky-600 bg-clip-text text-transparent">
                  Score Full Marks.
                </span>
              </h1>

              <p className="max-w-md text-sm font-medium text-slate-600 sm:text-base">
                Notes, Exam PPTs, A4 Cheat Sheets &amp; Test Papers in seconds.
              </p>

              <div className="flex flex-wrap items-center gap-3">
                <Link
                  href="/studio"
                  className="inline-flex items-center gap-2 rounded-2xl bg-slate-900 px-5 py-3 text-sm font-extrabold text-white shadow-md transition hover:bg-slate-800"
                >
                  <span>Open Study Studio</span>
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </div>

              {/* Clean Minimal Output Pills — Zero Paragraphs */}
              <div className="flex flex-wrap gap-2 pt-1">
                {outputPills.map((item) => {
                  const Icon = item.icon;
                  return (
                    <span
                      key={item.label}
                      className="inline-flex items-center gap-1.5 rounded-full border border-white/90 bg-white/75 px-3 py-1.5 text-xs font-bold text-slate-700 shadow-xs backdrop-blur-md"
                    >
                      <Icon className="h-3.5 w-3.5 text-violet-600" />
                      {item.label}
                    </span>
                  );
                })}
              </div>
            </div>

            {/* Hero Right: Compact Auth Card */}
            <div className="animate-enter-up lg:col-span-5" style={{ animationDelay: "0.08s" }}>
              <div className="glass-card border-white/95 bg-white/88 p-5 shadow-xl backdrop-blur-xl sm:p-6">
                <div className="mb-3 flex items-center justify-between">
                  <div>
                    <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-violet-600">
                      Get Started
                    </span>
                    <h2 className="text-lg font-extrabold text-slate-900">
                      Create Your Topio Account
                    </h2>
                  </div>
                  <span className="rounded-full bg-emerald-100 px-2.5 py-1 text-[10px] font-bold text-emerald-800">
                    Free
                  </span>
                </div>

                <AuthEntryForm defaultTab="signup" defaultRole="student" />
              </div>
            </div>
          </div>
        </section>
      </main>

      {/* Slim Glass Footer */}
      <footer className="relative z-20 border-t border-white/70 bg-white/70 py-3.5 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 text-xs text-slate-500 sm:px-6">
          <div className="flex items-center gap-2 font-bold text-slate-700">
            <img src="/topio-logo.png" alt="Topio" className="h-6 w-auto object-contain" />
            <span>· Exam-Ready AI Studio</span>
          </div>
          <div className="flex items-center gap-4 font-semibold">
            <Link href="/studio" className="hover:text-violet-700">
              Studio
            </Link>
            <Link href="/history" className="hover:text-violet-700">
              Library
            </Link>
            <Link href="/upgrade" className="hover:text-amber-700">
              Upgrade
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

"use client";

import {
  ArrowRight,
  CheckCircle2,
  FileCheck2,
  GraduationCap,
  Layers,
  Presentation,
  School,
  Smartphone,
  Sparkles,
  UserCheck,
  X,
} from "lucide-react";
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
  const [scrollProgress, setScrollProgress] = useState(0);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [modalTab, setModalTab] = useState<"signin" | "signup">("signup");
  const [modalRole, setModalRole] = useState<AccountRole>("student");
  const [activeArtifactIdx, setActiveArtifactIdx] = useState(0);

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

  // Smooth horizontal parallax offset for the Study Sheet Showcase rail
  const railShiftPx = -Math.round(scrollProgress * 220);

  const studyShowcaseCards = [
    {
      badge: "FORMAT 01 · NOTES PDF",
      title: "Zero-to-Hero Study Notes",
      subtitle: "Hinglish or Formal English",
      accent: "border-violet-300 bg-violet-50/90 text-violet-900",
      pill: "bg-violet-600 text-white",
      lines: [
        "Intuitive everyday-life opener before textbook definitions",
        "Auto-cropped diagrams (no decorative mascot clutter)",
        "Clean KaTeX formulas + worked step-by-step numericals",
      ],
    },
    {
      badge: "FORMAT 02 · SIMPLE ENGLISH PPTX",
      title: "Classroom-Ready Slides",
      subtitle: "Editable 16:9 PowerPoint",
      accent: "border-sky-300 bg-sky-50/90 text-sky-900",
      pill: "bg-sky-600 text-white",
      lines: [
        "Chapter Checklist (☐) + How to Score Full Marks guide",
        "Big 17pt Simple English exam-writable bullet points",
        "Native reference tables, reaction banks & 30s rapid quiz",
      ],
    },
    {
      badge: "FORMAT 03 · VERTICAL A4 POSTER",
      title: "Full-Page A4 Revision Poster",
      subtitle: "Printable 210×297mm High-DPI PNG & PDF",
      accent: "border-pink-300 bg-pink-50/90 text-pink-900",
      pill: "bg-pink-600 text-white",
      lines: [
        "Every chapter topic packed cleanly edge-to-edge on Vertical A4",
        "Color-coded pastel Bento cards with flowcharts, tables & diagrams",
        "Dedicated Key Takeaways checklist + Quick Revision prompt box",
      ],
    },
    {
      badge: "FORMAT 04 · CUSTOM TESTS",
      title: "5 to 100 Marks Test Builder",
      subtitle: "CBSE & College Syllabus-Strict",
      accent: "border-emerald-300 bg-emerald-50/90 text-emerald-900",
      pill: "bg-emerald-600 text-white",
      lines: [
        "Pick 10M, 20M, 40M, 80M or enter custom marks (5–100)",
        "Generates strictly from your uploaded PDF or written syllabus",
        "Separate Teacher Answer Key & Coaching Institute watermark",
      ],
    },
  ];

  const activeShowcase = studyShowcaseCards[activeArtifactIdx];

  return (
    <div className="relative min-h-screen overflow-x-clip text-slate-900">
      {/* Magical Opening Logo + Education Hat + Pencil + Student Boy Choreography */}
      {showIntro && (
        <TopioIntroSplash key={introKey} onComplete={() => setShowIntro(false)} />
      )}

      {/* 100% Original Notebook + Fanned Pages + Ink-Ribbon Scroll Animation */}
      <StudyCanvasEngine onProgress={setScrollProgress} />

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
                    Log in or create a Student / Teacher account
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

      {/* Top Glass Header */}
      <header className="glass-nav sticky top-0 z-40 rounded-none border-x-0 border-t-0">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
          <Link href="/" className="flex items-center gap-3">
            <img
              src="/topio-logo.png"
              alt="Topio"
              className="h-11 w-auto object-contain drop-shadow-xs"
            />
            <span className="hidden border-l border-slate-200 pl-3 text-[11px] font-semibold text-slate-500 lg:inline">
              Exam-Ready Study &amp; Teaching Studio
            </span>
          </Link>

          <nav className="hidden items-center gap-6 text-xs font-bold text-slate-600 md:flex">
            <a href="#showcase" className="transition hover:text-violet-700">
              Study Formats
            </a>
            <a href="#roles" className="transition hover:text-violet-700">
              Student &amp; Teacher
            </a>
            <a href="#features" className="transition hover:text-violet-700">
              Why Topio
            </a>
          </nav>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={replayIntro}
              className="hidden items-center gap-1 rounded-xl border border-violet-200/80 bg-white/80 px-2.5 py-2 text-[11px] font-bold text-violet-700 transition hover:bg-white sm:inline-flex"
            >
              <Sparkles className="h-3 w-3" />
              <span>Replay Intro</span>
            </button>
            {isAuthenticated ? (
              <Link
                href="/studio"
                className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-sky-600 px-3.5 py-2 text-xs font-extrabold text-white shadow-sm transition hover:brightness-105"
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
                  className="rounded-xl border border-slate-200 bg-white/90 px-3 py-2 text-xs font-bold text-slate-800 transition hover:bg-white"
                >
                  Log In
                </button>
                <button
                  type="button"
                  onClick={() => openAuthModal("signup", "student")}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-3.5 py-2 text-xs font-extrabold text-white shadow-sm transition hover:bg-slate-800"
                >
                  <Sparkles className="h-3.5 w-3.5 text-amber-300" />
                  Create Account
                </button>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Main Content Foreground */}
      <main className="relative z-10">
        {/* ================= 1. HERO + ROLE-BASED LOGIN / CREATE ACCOUNT ================= */}
        <section className="mx-auto max-w-7xl px-4 pt-8 pb-14 sm:px-6 lg:pt-12 lg:pb-16">
          <div className="grid items-center gap-8 lg:grid-cols-12">
            {/* Hero Left */}
            <div className="animate-enter-up space-y-6 lg:col-span-7">
              <div className="inline-flex flex-wrap items-center gap-2 rounded-full border border-violet-200/90 bg-white/85 px-3.5 py-1.5 text-xs font-bold text-violet-800 shadow-xs backdrop-blur-md">
                <Sparkles className="h-3.5 w-3.5 text-violet-600" />
                <span>Made for CBSE Classes 6–12, B.Tech &amp; Coaching Institutes</span>
                <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] text-emerald-800">
                  {quota.remaining}/{quota.daily_limit} Free Daily Credits
                </span>
              </div>

              <h1 className="text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl lg:leading-[1.08]">
                Your Notebook,{" "}
                <span className="bg-gradient-to-r from-violet-600 via-indigo-600 to-sky-600 bg-clip-text text-transparent">
                  Supercharged for Full Marks.
                </span>
              </h1>

              <p className="max-w-xl text-base leading-relaxed text-slate-600">
                Drop textbook PDFs or paste your written syllabus. Instantly generate{" "}
                <strong>Hinglish / English Notes</strong>,{" "}
                <strong>Simple English Exam PPTs</strong>,{" "}
                <strong>Full-Page A4 Cheat Sheets</strong>, and{" "}
                <strong>Custom 5–100 Mark Test Papers</strong>.
              </p>

              <div className="flex flex-wrap items-center gap-3">
                <Link
                  href="/studio"
                  className="inline-flex items-center gap-2 rounded-2xl bg-slate-900 px-5 py-3 text-sm font-extrabold text-white shadow-md transition hover:bg-slate-800"
                >
                  <span>Open Study Studio</span>
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <a
                  href="#roles"
                  className="inline-flex items-center gap-2 rounded-2xl border border-slate-200 bg-white/85 px-4 py-3 text-sm font-bold text-slate-700 backdrop-blur-md transition hover:bg-white"
                >
                  <span>Student vs Teacher Accounts</span>
                </a>
              </div>

              {/* Interactive Live Sheet Tabs Preview */}
              <div className="glass-card border-white/95 bg-white/80 p-4 shadow-md">
                <div className="mb-3 flex flex-wrap gap-1.5">
                  {studyShowcaseCards.map((card, idx) => (
                    <button
                      key={card.title}
                      type="button"
                      onClick={() => setActiveArtifactIdx(idx)}
                      className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                        activeArtifactIdx === idx
                          ? card.pill
                          : "bg-slate-100/90 text-slate-600 hover:bg-white"
                      }`}
                    >
                      {card.title}
                    </button>
                  ))}
                </div>
                <div className={`rounded-xl border p-3.5 transition ${activeShowcase.accent}`}>
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-[10px] font-extrabold uppercase tracking-wider">
                      {activeShowcase.badge}
                    </span>
                    <span className="text-[11px] font-bold opacity-80">
                      {activeShowcase.subtitle}
                    </span>
                  </div>
                  <ul className="mt-2 space-y-1 text-xs font-semibold">
                    {activeShowcase.lines.map((line) => (
                      <li key={line} className="flex items-center gap-2">
                        <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
                        <span>{line}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>

            {/* Hero Right Auth Portal */}
            <div className="animate-enter-up lg:col-span-5" style={{ animationDelay: "0.1s" }}>
              <div className="glass-card border-white/95 bg-white/92 p-5 shadow-xl sm:p-6">
                <div className="mb-3 flex items-center justify-between">
                  <div>
                    <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-violet-600">
                      Log In or Sign Up
                    </span>
                    <h2 className="text-lg font-extrabold text-slate-900">
                      Create Your Topio Account
                    </h2>
                  </div>
                  <span className="rounded-full bg-emerald-100 px-2.5 py-1 text-[10px] font-bold text-emerald-800">
                    Free Access
                  </span>
                </div>

                <AuthEntryForm defaultTab="signup" defaultRole="student" />
              </div>
            </div>
          </div>
        </section>

        {/* ================= 2. SCROLL-GLIDING STUDY DECK SHOWCASE (100% ORIGINAL) ================= */}
        <section id="showcase" className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
          <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
            <div>
              <span className="font-mono text-xs font-bold uppercase tracking-wider text-violet-700">
                Scroll &amp; Watch Your Notes Unfold
              </span>
              <h2 className="mt-1 text-2xl font-extrabold text-slate-900 sm:text-3xl">
                4 Exam Outputs Crafted Automatically From One Upload
              </h2>
            </div>
            <Link
              href="/studio"
              className="inline-flex items-center gap-1.5 text-xs font-extrabold text-violet-700 hover:text-violet-900"
            >
              Try Generating Now <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          {/* Scroll-driven horizontal glide track */}
          <div className="overflow-hidden rounded-3xl border border-white/70 bg-white/25 p-4 backdrop-blur-sm">
            <div
              className="grid gap-4 transition-transform duration-150 ease-out md:grid-cols-2 lg:grid-cols-4"
              style={{ transform: `translate3d(${Math.max(-48, railShiftPx * 0.16)}px, 0, 0)` }}
            >
              {[
                {
                  icon: Layers,
                  title: "Notes & Print PDF",
                  desc: "Deep topic-by-topic explanations in Hinglish or Formal English with KaTeX math & textbook figures.",
                  color: "bg-violet-100 text-violet-700",
                },
                {
                  icon: Presentation,
                  title: "Simple English PPTX",
                  desc: "Big-font exam-writable points, chapter checklists, tables, diagrams & rapid recall quiz slides.",
                  color: "bg-sky-100 text-sky-700",
                },
                {
                  icon: Smartphone,
                  title: "Vertical A4 Cheat Sheet",
                  desc: "Full chapter packed edge-to-edge into colorful A4 Bento cards on 1 print/PNG poster.",
                  color: "bg-pink-100 text-pink-700",
                },
                {
                  icon: FileCheck2,
                  title: "Custom 5–100M Tests",
                  desc: "CBSE 40/80M or custom coaching marks strictly built from your PDF or written syllabus.",
                  color: "bg-emerald-100 text-emerald-700",
                },
              ].map((item, idx) => {
                const Icon = item.icon;
                return (
                  <div
                    key={item.title}
                    className="glass-card animate-float-slow bg-white/70 p-5 backdrop-blur-md transition duration-300 hover:-translate-y-1.5 hover:shadow-xl"
                    style={{ animationDelay: `${idx * 0.4}s` }}
                  >
                    <div
                      className={`inline-flex h-11 w-11 items-center justify-center rounded-xl ${item.color}`}
                    >
                      <Icon className="h-5 w-5" />
                    </div>
                    <h3 className="mt-3 text-sm font-extrabold text-slate-900">{item.title}</h3>
                    <p className="mt-1.5 text-xs leading-relaxed text-slate-600">{item.desc}</p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        {/* ================= 3. TEACHER VS STUDENT ACCOUNTS ================= */}
        <section id="roles" className="mx-auto max-w-7xl px-4 py-20 sm:px-6">
          <div className="mb-14 text-center">
            <span className="font-mono text-xs font-bold uppercase tracking-wider text-sky-700">
              Role-Tailored Workspaces
            </span>
            <h2 className="mt-2 text-3xl font-extrabold tracking-tight text-slate-900">
              Built Differently for Students &amp; Teachers
            </h2>
            <p className="mx-auto mt-2 max-w-2xl text-sm text-slate-600">
              Pick Student or Teacher when creating your account — each role unlocks tailored study
              tools, test workflows, and upcoming specialized features.
            </p>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            <div className="glass-card border-sky-200/90 bg-white/72 p-6 backdrop-blur-md transition hover:-translate-y-1 hover:shadow-xl">
              <div className="flex items-center justify-between">
                <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-sky-100 text-sky-700">
                  <GraduationCap className="h-6 w-6" />
                </div>
                <span className="rounded-full bg-sky-100 px-3 py-1 text-xs font-bold text-sky-800">
                  School &amp; College Learners
                </span>
              </div>
              <h3 className="mt-4 text-xl font-extrabold text-slate-900">Student Account</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Revise an entire chapter in minutes with friendly Hinglish explanations, visual A4
                vertical cheat sheets, and syllabus-strict important question banks.
              </p>
              <ul className="mt-4 space-y-2 text-xs font-semibold text-slate-700">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-sky-600" />
                  Paste Written Syllabus directly without needing PDFs
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-sky-600" />
                  Important University Questions + collapsible answer checklists
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-sky-600" />
                  Full-Page Vertical A4 Cheat Sheets with diagrams &amp; formulas
                </li>
              </ul>
              <button
                type="button"
                onClick={() => openAuthModal("signup", "student")}
                className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-sky-600 py-2.5 text-xs font-extrabold text-white transition hover:bg-sky-700"
              >
                Create Student Account <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>

            <div className="glass-card border-violet-200/90 bg-white/72 p-6 backdrop-blur-md transition hover:-translate-y-1 hover:shadow-xl">
              <div className="flex items-center justify-between">
                <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-violet-100 text-violet-700">
                  <School className="h-6 w-6" />
                </div>
                <span className="rounded-full bg-violet-100 px-3 py-1 text-xs font-bold text-violet-800">
                  Tuition &amp; Coaching Educators
                </span>
              </div>
              <h3 className="mt-4 text-xl font-extrabold text-slate-900">Teacher Account</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Generate classroom Simple English PPTs, custom-mark question papers (10M, 20M,
                40M, 80M or 5–100M), and branded student handouts in seconds.
              </p>
              <ul className="mt-4 space-y-2 text-xs font-semibold text-slate-700">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-violet-600" />
                  Custom Test Paper Marks (any 5–100 marks) + Marking Scheme PDF
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-violet-600" />
                  Editable 16:9 PPTX decks with tables, reactions &amp; checklists
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-violet-600" />
                  Institute Logo, Custom Header &amp; Watermark Studio
                </li>
              </ul>
              <button
                type="button"
                onClick={() => openAuthModal("signup", "teacher")}
                className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-violet-600 py-2.5 text-xs font-extrabold text-white transition hover:bg-violet-700"
              >
                Create Teacher Account <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </section>

        {/* ================= 4. THREE UNIQUE STUDY ADVANTAGES ================= */}
        <section id="features" className="mx-auto max-w-7xl px-4 pb-20 sm:px-6">
          <div className="grid gap-4 md:grid-cols-3">
            {[
              {
                title: "Strict Syllabus Boundary",
                desc: "College notes, important questions, and test papers stay 100% locked to the chapters or written syllabus you provide — zero random off-topic padding.",
              },
              {
                title: "Smart Mascot-Free Diagram Cropping",
                desc: "Extracts real scientific figures, circuits, and apparatus diagrams from textbook PDFs while filtering out decorative character cartoons.",
              },
              {
                title: "Dual Language Intelligence",
                desc: "Understand tough topics comfortably in Hinglish Notes while exporting clean Simple English PPT slides and Vertical A4 Cheat Sheets ready to write in exams.",
              },
            ].map((feat) => (
              <div key={feat.title} className="glass-card bg-white/82 p-5">
                <h3 className="text-sm font-extrabold text-slate-900">{feat.title}</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600">{feat.desc}</p>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="relative z-10 border-t border-white/70 bg-white/75 py-6 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 text-xs text-slate-500 sm:px-6">
          <div className="flex items-center gap-2.5 font-bold text-slate-700">
            <img
              src="/topio-logo.png"
              alt="Topio"
              className="h-7 w-auto object-contain"
            />
            <span>· Student &amp; Teacher AI Studio</span>
          </div>
          <div className="flex items-center gap-4 font-semibold">
            <Link href="/studio" className="hover:text-violet-700">
              Generate Studio
            </Link>
            <Link href="/history" className="hover:text-violet-700">
              Library
            </Link>
            {accountRole === "teacher" && (
              <Link href="/branding" className="hover:text-violet-700">
                Branding
              </Link>
            )}
            <Link href="/upgrade" className="hover:text-amber-700">
              Upgrade
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

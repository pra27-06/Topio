"use client";

import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ClipboardList,
  Eye,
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
import { useMemo, useState } from "react";

import { AuthEntryForm } from "@/components/auth/AuthEntryForm";
import { StudyCanvasEngine } from "@/components/landing/StudyCanvasEngine";
import { type AccountRole, useWorkspace } from "@/components/workspace/WorkspaceProvider";

interface JourneyPhase {
  code: string;
  tag: string;
  title: string;
  subtitle: string;
  bullets: string[];
  accentClass: string;
  previewBadge: string;
  previewLines: string[];
}

const JOURNEY_PHASES: JourneyPhase[] = [
  {
    code: "PHASE 01",
    tag: "MULTI-SOURCE INGEST",
    title: "Drop Chapters or Paste Written Syllabus",
    subtitle:
      "Upload 1 or more textbook PDFs with automatic smart diagram cropping, OR simply copy-paste your college unit syllabus directly — zero prompt engineering needed.",
    bullets: [
      "Filters out decorative mascots while keeping real scientific diagrams",
      "Strict syllabus boundary ensures 100% on-topic exam coverage",
      "Instant SHA-256 caching so repeat runs cost ₹0 and 0 credits",
    ],
    accentClass: "from-violet-600 to-indigo-600",
    previewBadge: "Input -> Smart Parser",
    previewLines: [
      "✓  Life Processes (16 pages) -> 20 Diagrams Cropped",
      "✓  Written Syllabus: Unit 1–3 Operating Systems Ready",
      "✓  Language Toggle: Hinglish Notes / Simple English PPT",
    ],
  },
  {
    code: "PHASE 02",
    tag: "DEEP EXPLANATIONS & DECKS",
    title: "Zero-to-Hero Notes & Simple English PPTX",
    subtitle:
      "Read intuitive Hinglish or English explanations online, then export an editable PowerPoint deck packed with Simple English exam-writable points, big fonts, tables, and diagrams.",
    bullets: [
      "Cover, Chapter Checklist (☐), Scoring Tips, Tables & Rapid Recall Quiz",
      "Crisp Unicode reactions & KaTeX equations — zero broken glyphs",
      "College mode includes step-by-step derivations & solved numericals",
    ],
    accentClass: "from-sky-600 to-cyan-600",
    previewBadge: "Editable 16:9 PPTX + Print PDF",
    previewLines: [
      "✓  Slide 02: Chapter Checklist (Tick once exam-ready)",
      "✓  Slide 05: Colour Changes Table + Hydrochloric Acid Diagram",
      "✓  Slide 17: Quick 30-Second Rapid Recall Quiz + Keys",
    ],
  },
  {
    code: "PHASE 03",
    tag: "9:16 REVISION POSTER",
    title: "Two-Half Full-Chapter 9:16 Cheat Sheets",
    subtitle:
      "Every single topic from page 1 to the end compressed onto a symmetric Left-Half + Right-Half mobile & print sheet with visual diagrams, formulas, tables, and exam traps.",
    bullets: [
      "Half 1 covers core topics, visual diagrams, equations & definitions",
      "Half 2 covers mechanisms, comparison tables & board traps",
      "Exports both crisp 1080×1920 PNG and 1-page Print-Ready PDF",
    ],
    accentClass: "from-pink-600 to-rose-600",
    previewBadge: "9:16 Mobile & Pocket Poster",
    previewLines: [
      "HALF 1: Topics 1–3 · Formulas · Definitions · Diagrams (1–2)",
      "HALF 2: Topics 4–6 · Xylem vs Phloem Table · Exam Traps",
      "AUTO-FIT: 100% content fits cleanly on 1 single page",
    ],
  },
  {
    code: "PHASE 04",
    tag: "CUSTOM MARKS & SELF-TEST",
    title: "Generate Tests From 5 to 100 Marks",
    subtitle:
      "Tuition teachers can pick 10, 20, 40, 80, or any custom mark total (5–100M) with step-by-step Answer Keys & Coaching Branding — and students get College Important Question Banks.",
    bullets: [
      "Dynamic blueprint partitioning matches exact marks & section rules",
      "Strict syllabus grounding for College & CBSE question papers",
      "One-click Teacher Institute Watermark, Logo & Answer Key page break",
    ],
    accentClass: "from-emerald-600 to-teal-600",
    previewBadge: "Custom Test Engine + Answer Key",
    previewLines: [
      "✓  Tuition Quick Test (20M): 5×1M + 2×2M + 2×3M + 1×5M",
      "✓  Official CBSE Blueprint (40M / 80M) + Teacher Marking Scheme",
      "✓  College Important Questions (5–7M) with Answer Checklists",
    ],
  },
];

export default function EntryLandingPage() {
  const { isAuthenticated, userEmail, userName, accountRole, quota } = useWorkspace();

  const [scrollProgress, setScrollProgress] = useState(0);
  const [focusMode, setFocusMode] = useState<"story" | "scene">("story");
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [modalTab, setModalTab] = useState<"signin" | "signup">("signup");
  const [modalRole, setModalRole] = useState<AccountRole>("student");

  // Compute active phase (0..3) cleanly across scroll progress
  const activePhaseIndex = useMemo(() => {
    if (scrollProgress < 0.24) return 0;
    if (scrollProgress < 0.44) return 1;
    if (scrollProgress < 0.64) return 2;
    return 3;
  }, [scrollProgress]);

  const journeyProgress = useMemo(() => {
    // Normalize ~0.10 -> 0.72 over the sticky narrative track
    return Math.min(1, Math.max(0, (scrollProgress - 0.08) / 0.62));
  }, [scrollProgress]);

  const activePhase = JOURNEY_PHASES[activePhaseIndex];

  function openAuthModal(tab: "signin" | "signup", role: AccountRole = "student") {
    setModalTab(tab);
    setModalRole(role);
    setAuthModalOpen(true);
  }

  return (
    <div className="relative min-h-screen overflow-x-clip text-slate-900">
      {/* Scroll-Scrubbed 3D Study Background Animation */}
      <StudyCanvasEngine onProgress={setScrollProgress} />

      {/* Auth Modal */}
      {authModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/45 p-4 backdrop-blur-md">
          <div className="glass-card animate-enter-up w-full max-w-md border-white bg-white/95 p-6 shadow-2xl">
            <div className="mb-4 flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-violet-600 to-sky-600 text-white shadow-sm">
                  <BookOpen className="h-5 w-5" />
                </div>
                <div>
                  <h2 className="text-base font-extrabold text-slate-900">Welcome to Topio</h2>
                  <p className="text-[11px] font-medium text-slate-500">
                    Sign in or pick Student / Teacher account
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

      {/* Sticky Top Glass Navbar + Animated Scroll Progress Scale */}
      <header className="glass-nav sticky top-0 z-40 rounded-none border-x-0 border-t-0">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-violet-600 to-sky-500 text-white shadow-sm">
              <BookOpen className="h-5 w-5" />
            </div>
            <div>
              <div className="text-base font-extrabold tracking-tight text-slate-900">Topio</div>
              <div className="text-[10px] font-semibold text-slate-500">
                Student &amp; Teacher AI Studio
              </div>
            </div>
          </Link>

          <nav className="hidden items-center gap-6 text-xs font-bold text-slate-600 md:flex">
            <a href="#journey" className="transition hover:text-violet-700">
              How It Works
            </a>
            <a href="#roles" className="transition hover:text-violet-700">
              Student &amp; Teacher
            </a>
            <a href="#outputs" className="transition hover:text-violet-700">
              4 Study Formats
            </a>
          </nav>

          <div className="flex items-center gap-2">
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

        {/* Thin Scroll Progress Bar matching Brinelock header indicator */}
        <div className="h-[3px] w-full bg-slate-200/50">
          <div
            className="h-full origin-left bg-gradient-to-r from-violet-600 via-sky-500 to-pink-500 transition-transform duration-75"
            style={{ transform: `scaleX(${Math.max(0.02, scrollProgress)})` }}
          />
        </div>
      </header>

      {/* Main Content Foreground */}
      <main className="relative z-10">
        {/* ================= 1. ANIMATED HERO + INLINE ENTRY CARD ================= */}
        <section className="mx-auto max-w-7xl px-4 pt-8 pb-16 sm:px-6 lg:pt-12 lg:pb-20">
          <div className="grid items-center gap-8 lg:grid-cols-12">
            {/* Hero Left Pitch */}
            <div className="animate-enter-up space-y-6 lg:col-span-7">
              <div className="inline-flex flex-wrap items-center gap-2 rounded-full border border-violet-200/90 bg-white/85 px-3.5 py-1.5 text-xs font-bold text-violet-800 shadow-xs backdrop-blur-md">
                <Sparkles className="h-3.5 w-3.5 text-violet-600" />
                <span>Built for Indian Students, Tuition Teachers &amp; B.Tech Colleges</span>
                <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] text-emerald-800">
                  {quota.remaining}/{quota.daily_limit} Free Credits/Day
                </span>
              </div>

              <h1 className="text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl lg:leading-[1.1]">
                Upload Any Chapter or Syllabus.{" "}
                <span className="bg-gradient-to-r from-violet-600 via-indigo-600 to-sky-600 bg-clip-text text-transparent">
                  Get Exam-Ready Material on Try #1.
                </span>
              </h1>

              <p className="max-w-xl text-base leading-relaxed text-slate-600">
                Whether you&apos;re a <strong>Student</strong> revising before tomorrow&apos;s exam
                or a <strong>Teacher</strong> creating custom-mark test papers and PPT decks — drop
                PDFs or paste a written syllabus to generate everything cleanly in one workspace.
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
                  <span>Teacher vs Student Features</span>
                </a>
              </div>

              {/* Animated Quick Metric Pills */}
              <div className="grid max-w-xl grid-cols-3 gap-3 pt-2">
                <div className="glass-card animate-float-slow p-3 text-center">
                  <div className="font-mono text-lg font-extrabold text-violet-700">4 Formats</div>
                  <div className="text-[11px] font-semibold text-slate-600">
                    Notes, PPT, 9:16, Tests
                  </div>
                </div>
                <div
                  className="glass-card animate-float-slow p-3 text-center"
                  style={{ animationDelay: "0.8s" }}
                >
                  <div className="font-mono text-lg font-extrabold text-sky-700">5–100 Marks</div>
                  <div className="text-[11px] font-semibold text-slate-600">
                    Custom Coaching Tests
                  </div>
                </div>
                <div
                  className="glass-card animate-float-slow p-3 text-center"
                  style={{ animationDelay: "1.6s" }}
                >
                  <div className="font-mono text-lg font-extrabold text-pink-700">Zero Prompt</div>
                  <div className="text-[11px] font-semibold text-slate-600">
                    PDF or Written Syllabus
                  </div>
                </div>
              </div>
            </div>

            {/* Hero Right Auth Card (Login / Create Teacher or Student Account) */}
            <div className="animate-enter-up lg:col-span-5" style={{ animationDelay: "0.12s" }}>
              <div className="glass-card border-white/95 bg-white/90 p-5 shadow-xl sm:p-6">
                <div className="mb-3 flex items-center justify-between">
                  <div>
                    <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-violet-600">
                      Account Entry Portal
                    </span>
                    <h2 className="text-lg font-extrabold text-slate-900">
                      Sign In or Create Your Account
                    </h2>
                  </div>
                  <span className="rounded-full bg-violet-100 px-2.5 py-1 text-[10px] font-bold text-violet-800">
                    Free
                  </span>
                </div>

                <AuthEntryForm defaultTab="signup" defaultRole="student" />
              </div>
            </div>
          </div>
        </section>

        {/* ================= 2. BRINELOCK-STYLE STICKY PINNED SCROLL JOURNEY ================= */}
        <section id="journey" className="relative mx-auto max-w-7xl px-4 sm:px-6">
          <div className="relative min-h-[260vh]">
            <div className="sticky top-16 flex min-h-[calc(100vh-4.5rem)] flex-col justify-between py-6">
              {/* Focus Mode Switch + Section Label */}
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="inline-flex items-center gap-2 rounded-full border border-white/80 bg-white/85 px-3 py-1.5 text-xs font-bold text-slate-800 shadow-xs backdrop-blur-md">
                  <span className="font-mono text-violet-700">{activePhase.code}</span>
                  <span className="text-slate-300">•</span>
                  <span>{activePhase.tag}</span>
                </div>

                {/* FOCUS Toggle matching Brinelock's Story vs Scene toggle */}
                <div className="inline-flex items-center gap-1 rounded-full border border-white/85 bg-white/85 p-1 text-[11px] font-bold shadow-xs backdrop-blur-md">
                  <span className="px-2 text-slate-500">FOCUS:</span>
                  <button
                    type="button"
                    onClick={() => setFocusMode("story")}
                    className={`rounded-full px-3 py-1 transition ${
                      focusMode === "story"
                        ? "bg-violet-600 text-white"
                        : "text-slate-600 hover:text-slate-900"
                    }`}
                  >
                    Story Cards
                  </button>
                  <button
                    type="button"
                    onClick={() => setFocusMode("scene")}
                    className={`inline-flex items-center gap-1 rounded-full px-3 py-1 transition ${
                      focusMode === "scene"
                        ? "bg-sky-600 text-white"
                        : "text-slate-600 hover:text-slate-900"
                    }`}
                  >
                    <Eye className="h-3 w-3" />
                    3D Animation
                  </button>
                </div>
              </div>

              {/* Pinned Animated Story Card transitioning smoothly across the 4 phases */}
              <div
                className={`my-auto transition-all duration-500 ${
                  focusMode === "scene" ? "opacity-30 scale-[0.97]" : "opacity-100 scale-100"
                }`}
              >
                <div
                  key={activePhase.code}
                  className="glass-card animate-enter-up grid gap-6 border-white/90 bg-white/82 p-6 shadow-xl backdrop-blur-xl lg:grid-cols-12 lg:p-8"
                >
                  <div className="space-y-4 lg:col-span-7">
                    <span
                      className={`inline-block rounded-full bg-gradient-to-r ${activePhase.accentClass} px-3 py-1 font-mono text-[11px] font-bold text-white shadow-xs`}
                    >
                      {activePhase.code} · {activePhase.tag}
                    </span>
                    <h2 className="text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">
                      {activePhase.title}
                    </h2>
                    <p className="text-sm leading-relaxed text-slate-600">
                      {activePhase.subtitle}
                    </p>
                    <ul className="space-y-2 text-xs font-medium text-slate-700">
                      {activePhase.bullets.map((b, i) => (
                        <li key={i} className="flex items-start gap-2">
                          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                          <span>{b}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="flex flex-col justify-center lg:col-span-5">
                    <div className="rounded-2xl border border-slate-200/90 bg-slate-950 p-4 text-slate-100 shadow-lg">
                      <div className="mb-3 flex items-center justify-between border-b border-slate-800 pb-2">
                        <span className="font-mono text-[11px] font-bold text-sky-400">
                          {activePhase.previewBadge}
                        </span>
                        <div className="flex gap-1.5">
                          <span className="h-2.5 w-2.5 rounded-full bg-rose-400" />
                          <span className="h-2.5 w-2.5 rounded-full bg-amber-400" />
                          <span className="h-2.5 w-2.5 rounded-full bg-emerald-400" />
                        </div>
                      </div>
                      <div className="space-y-2.5 font-mono text-xs leading-relaxed">
                        {activePhase.previewLines.map((line, i) => (
                          <div
                            key={i}
                            className="rounded-lg border border-slate-800 bg-slate-900/90 px-3 py-2 text-slate-200"
                          >
                            {line}
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Bottom Sticky Phase Progress Pill */}
              <div className="glass-nav mx-auto flex w-full max-w-3xl flex-wrap items-center justify-between gap-3 rounded-2xl px-4 py-2.5">
                <div className="flex items-center gap-2.5">
                  <span className="rounded-lg bg-violet-600 px-2.5 py-1 font-mono text-[11px] font-bold text-white">
                    {activePhase.code}
                  </span>
                  <span className="text-xs font-bold text-slate-800">{activePhase.title}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-[10px] font-semibold text-slate-500">
                    SCROLL {Math.round(journeyProgress * 100)}%
                  </span>
                  <div className="h-2 w-28 overflow-hidden rounded-full bg-slate-200">
                    <div
                      className="h-full origin-left bg-gradient-to-r from-violet-600 via-sky-500 to-pink-500 transition-transform duration-75"
                      style={{ transform: `scaleX(${Math.max(0.06, journeyProgress)})` }}
                    />
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ================= 3. TEACHER VS STUDENT ACCOUNTS SHOWCASE ================= */}
        <section id="roles" className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
          <div className="mb-10 text-center">
            <span className="font-mono text-xs font-bold uppercase tracking-wider text-violet-700">
              Dedicated Experiences
            </span>
            <h2 className="mt-2 text-3xl font-extrabold tracking-tight text-slate-900">
              Pick Your Role: Student or Teacher Account
            </h2>
            <p className="mx-auto mt-2 max-w-2xl text-sm text-slate-600">
              Choose your account type once during sign-up — Topio unlocks tailored workflows for
              fast exam revision or classroom/coaching teaching.
            </p>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            {/* Student Card */}
            <div className="glass-card border-sky-200/90 bg-white/85 p-6 transition hover:-translate-y-1 hover:shadow-xl">
              <div className="flex items-center justify-between">
                <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-sky-100 text-sky-700">
                  <GraduationCap className="h-6 w-6" />
                </div>
                <span className="rounded-full bg-sky-100 px-3 py-1 text-xs font-bold text-sky-800">
                  For Class 6–12 &amp; College Students
                </span>
              </div>
              <h3 className="mt-4 text-xl font-extrabold text-slate-900">Student Account</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Turn overwhelming textbooks or pasted semester syllabi into crystal-clear Hinglish
                explanations, two-half 9:16 cheat sheets, and Important Question self-tests.
              </p>
              <ul className="mt-4 space-y-2 text-xs font-semibold text-slate-700">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-sky-600" />
                  Zero-to-Hero Hinglish &amp; Simple English study notes
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-sky-600" />
                  Deep 1-Page 9:16 Two-Half Cheat Sheet with diagrams
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-sky-600" />
                  Paste Written Syllabus for Important Question Banks &amp; Self-Tests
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

            {/* Teacher Card */}
            <div className="glass-card border-violet-200/90 bg-white/85 p-6 transition hover:-translate-y-1 hover:shadow-xl">
              <div className="flex items-center justify-between">
                <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-violet-100 text-violet-700">
                  <School className="h-6 w-6" />
                </div>
                <span className="rounded-full bg-violet-100 px-3 py-1 text-xs font-bold text-violet-800">
                  For Tuition &amp; School Teachers
                </span>
              </div>
              <h3 className="mt-4 text-xl font-extrabold text-slate-900">Teacher Account</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Prepare classroom-ready Simple English PPT decks, custom-mark test papers (5–100
                marks), and coaching-branded PDF handouts in minutes.
              </p>
              <ul className="mt-4 space-y-2 text-xs font-semibold text-slate-700">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-violet-600" />
                  Custom Marks Question Papers (10M, 20M, 40M, 80M or any 5–100M)
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-violet-600" />
                  Automatic Step-by-Step Teacher Answer Key &amp; Marking Scheme
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-violet-600" />
                  Editable Classroom PPTX + Institute Logo, Header &amp; Watermarks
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

        {/* ================= 4. FOUR STUDY FORMATS BENTO ================= */}
        <section id="outputs" className="mx-auto max-w-7xl px-4 pb-20 sm:px-6">
          <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
            <div>
              <span className="font-mono text-xs font-bold uppercase tracking-wider text-pink-600">
                Everything You Need
              </span>
              <h2 className="mt-1 text-2xl font-extrabold text-slate-900">
                4 Exam Formats Generated From One Upload
              </h2>
            </div>
            <Link
              href="/studio"
              className="inline-flex items-center gap-1.5 text-xs font-extrabold text-violet-700 hover:text-violet-900"
            >
              Launch Workspace <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              {
                icon: Layers,
                title: "Notes & Study PDF",
                desc: "Hinglish or Formal English explanations with KaTeX math & textbook figures.",
                color: "bg-violet-100 text-violet-700",
              },
              {
                icon: Presentation,
                title: "Simple English PPTX",
                desc: "Large-font exam-writable points, checklists, tables, diagrams & rapid quiz.",
                color: "bg-sky-100 text-sky-700",
              },
              {
                icon: Smartphone,
                title: "9:16 Two-Half Sheet",
                desc: "Full-chapter 1-page mobile poster split into two clean revision halves.",
                color: "bg-pink-100 text-pink-700",
              },
              {
                icon: FileCheck2,
                title: "Custom Test Papers",
                desc: "CBSE 40/80M or custom 5–100M tests strictly from your PDF or written syllabus.",
                color: "bg-emerald-100 text-emerald-700",
              },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <div
                  key={item.title}
                  className="glass-card p-5 transition duration-300 hover:-translate-y-1 hover:shadow-lg"
                >
                  <div className={`inline-flex h-10 w-10 items-center justify-center rounded-xl ${item.color}`}>
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-3 text-sm font-extrabold text-slate-900">{item.title}</h3>
                  <p className="mt-1 text-xs leading-relaxed text-slate-600">{item.desc}</p>
                </div>
              );
            })}
          </div>
        </section>
      </main>

      <footer className="relative z-10 border-t border-white/70 bg-white/70 py-6 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 text-xs text-slate-500 sm:px-6">
          <div className="flex items-center gap-2 font-bold text-slate-800">
            <ClipboardList className="h-4 w-4 text-violet-600" />
            <span>Topio · Exam-Ready AI Studio</span>
          </div>
          <div className="flex items-center gap-4 font-semibold">
            <Link href="/studio" className="hover:text-violet-700">
              Generate Studio
            </Link>
            <Link href="/history" className="hover:text-violet-700">
              Library
            </Link>
            <Link href="/branding" className="hover:text-violet-700">
              Branding
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

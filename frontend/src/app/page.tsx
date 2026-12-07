"use client";

import {
  ArrowRight,
  Award,
  BookOpen,
  Building2,
  CheckCircle2,
  ClipboardCheck,
  FileCheck2,
  FileText,
  GraduationCap,
  Layers,
  Palette,
  Presentation,
  School,
  Smartphone,
  Sparkles,
  Upload,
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
  const { isAuthenticated, userEmail, userName, accountRole } = useWorkspace();

  const [showIntro, setShowIntro] = useState(true);
  const [introKey, setIntroKey] = useState(0);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [modalTab, setModalTab] = useState<"signin" | "signup">("signup");
  const [modalRole, setModalRole] = useState<AccountRole>("student");
  const [activeOutputIdx, setActiveOutputIdx] = useState(0);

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

  const outputShowcase = [
    {
      label: "Notes PDF",
      icon: BookOpen,
      badge: "HINGLISH OR FORMAL ENGLISH",
      headline: "Zero-to-Hero Concept & Exam Mastery",
      pillClass: "bg-violet-600 text-white",
      cardClass: "border-violet-200 bg-violet-50/85 text-violet-950",
      points: [
        "Everyday intuitive hooks before formal textbook definitions",
        "Auto-cropped textbook diagrams & clean KaTeX equations",
        "Solved numericals, dry runs & end-of-chapter Q&A banks",
      ],
    },
    {
      label: "Exam PPT",
      icon: Presentation,
      badge: "EDITABLE 16:9 SLIDE DECK",
      headline: "Direct Exam-Writable Answers",
      pillClass: "bg-sky-600 text-white",
      cardClass: "border-sky-200 bg-sky-50/85 text-sky-950",
      points: [
        "Crisp Simple English points students can write directly in exams",
        "Topic checklists, comparison tables & clean hanging indentation",
        "Rapid-recall summary slides for night-before revision",
      ],
    },
    {
      label: "Cheat Sheet",
      icon: Smartphone,
      badge: "VERTICAL A4 POSTER · PDF + PNG",
      headline: "Entire Chapter on One Printable Page",
      pillClass: "bg-pink-600 text-white",
      cardClass: "border-pink-200 bg-pink-50/85 text-pink-950",
      points: [
        "Color-coded Bento grid with every key formula & definition",
        "High-DPI printable A4 poster + crisp phone-ready PNG",
        "Built for fast morning-of-exam scanning",
      ],
    },
    {
      label: "Test Paper",
      icon: FileCheck2,
      badge: "5 TO 100 MARKS · DOE / CBSE PATTERN",
      headline: "Board-Grade Question Papers & Answer Keys",
      pillClass: "bg-emerald-600 text-white",
      cardClass: "border-emerald-200 bg-emerald-50/85 text-emerald-950",
      points: [
        "Competency MCQs, Assertion-Reason traps & 4M Case Studies",
        "Custom 5–100 marks strictly locked to your syllabus chapters",
        "Separate step-by-step Marking Scheme PDF + optional institute branding",
      ],
    },
    {
      label: "Assignments",
      icon: ClipboardCheck,
      badge: "COLLEGE STUDENT ASSIGNMENT SOLVER",
      headline: "Concise Point-Wise Solutions + Derivations",
      pillClass: "bg-indigo-600 text-white",
      cardClass: "border-indigo-200 bg-indigo-50/85 text-indigo-950",
      points: [
        "Upload any college assignment PDF or paste assignment questions",
        "Crisp bulleted answers covering every asked criterion — zero bloat",
        "Includes step-by-step derivations where needed & verified final answers",
      ],
    },
  ];

  const activeShowcase = outputShowcase[activeOutputIdx];

  return (
    <div className="relative min-h-screen overflow-x-clip text-slate-900">
      {/* Magical Opening Intro */}
      {showIntro && (
        <TopioIntroSplash key={introKey} onComplete={() => setShowIntro(false)} />
      )}

      {/* Clean Live Wallpaper + Scroll-Driven Corner Student Companion */}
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

      {/* Top Glass Header with Brand + 3 Navigation Links */}
      <header className="glass-nav sticky top-0 z-40 rounded-none border-x-0 border-t-0">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
          <div className="flex items-center gap-6">
            <Link href="/" className="flex items-center gap-2.5 shrink-0">
              <img
                src="/topio-logo.png"
                alt="Topio"
                className="h-10 w-auto object-contain drop-shadow-xs"
              />
            </Link>

            <nav className="hidden items-center gap-5 border-l border-slate-200/90 pl-5 text-xs font-bold text-slate-600 md:flex">
              <a href="#formats" className="transition hover:text-violet-700">
                Formats
              </a>
              <a href="#features" className="transition hover:text-violet-700">
                Features
              </a>
              <a href="#roles" className="transition hover:text-violet-700">
                Student &amp; Teacher
              </a>
            </nav>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={replayIntro}
              className="hidden items-center gap-1 rounded-xl border border-violet-200/80 bg-white/85 px-2.5 py-2 text-[11px] font-bold text-violet-700 transition hover:bg-white sm:inline-flex"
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
        {/* ================= 1. HERO + AUTH PORTAL ================= */}
        <section className="mx-auto max-w-7xl px-4 pt-8 pb-14 sm:px-6 lg:pt-12 lg:pb-16">
          <div className="grid items-start gap-8 lg:grid-cols-12">
            {/* Hero Left */}
            <div className="animate-enter-up space-y-5 lg:col-span-7">
              <div className="inline-flex flex-wrap items-center gap-2 rounded-full border border-violet-200/90 bg-white/85 px-3.5 py-1.5 text-xs font-bold text-violet-800 shadow-xs backdrop-blur-md">
                <Sparkles className="h-3.5 w-3.5 text-violet-600" />
                <span>Built for CBSE Classes 6–12 · B.Tech &amp; College · Coaching Institutes</span>
              </div>

              <h1 className="text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl lg:leading-[1.08]">
                Turn Study Material Into{" "}
                <span className="bg-gradient-to-r from-violet-600 via-indigo-600 to-sky-600 bg-clip-text text-transparent">
                  Full-Marks Mastery.
                </span>
              </h1>

              <p className="max-w-xl text-base leading-relaxed text-slate-600">
                Fetch official NCERT chapters, upload up to 10 PDFs, or paste your syllabus. Get{" "}
                <strong>Hinglish / English Notes</strong>,{" "}
                <strong>Exam PPTs</strong>, <strong>A4 Cheat Sheets</strong>, and{" "}
                <strong>Board-Pattern Question Papers</strong> tailored to your exact syllabus.
              </p>

              <div className="flex flex-wrap items-center gap-3">
                {isAuthenticated ? (
                  <Link
                    href="/studio"
                    className="inline-flex items-center gap-2 rounded-2xl bg-slate-900 px-5 py-3 text-sm font-extrabold text-white shadow-md transition hover:bg-slate-800"
                  >
                    <span>Open Study Studio</span>
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                ) : (
                  <button
                    type="button"
                    onClick={() => openAuthModal("signup", "student")}
                    className="inline-flex items-center gap-2 rounded-2xl bg-slate-900 px-5 py-3 text-sm font-extrabold text-white shadow-md transition hover:bg-slate-800"
                  >
                    <span>Open Study Studio</span>
                    <ArrowRight className="h-4 w-4" />
                  </button>
                )}
                <a
                  href="#features"
                  className="inline-flex items-center gap-2 rounded-2xl border border-slate-200 bg-white/85 px-4 py-3 text-sm font-bold text-slate-700 backdrop-blur-md transition hover:bg-white"
                >
                  <span>See What Topio Builds</span>
                </a>
              </div>

              {/* Interactive Output Format Previewer */}
              <div className="glass-card border-white/95 bg-white/82 p-4 shadow-md backdrop-blur-md">
                <div className="mb-3 flex flex-wrap gap-1.5">
                  {outputShowcase.map((item, idx) => {
                    const Icon = item.icon;
                    return (
                      <button
                        key={item.label}
                        type="button"
                        onClick={() => setActiveOutputIdx(idx)}
                        className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[11px] font-bold transition ${
                          activeOutputIdx === idx
                            ? item.pillClass
                            : "bg-slate-100/90 text-slate-600 hover:bg-white"
                        }`}
                      >
                        <Icon className="h-3.5 w-3.5" />
                        <span>{item.label}</span>
                      </button>
                    );
                  })}
                </div>
                <div className={`rounded-xl border p-3.5 transition ${activeShowcase.cardClass}`}>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-[10px] font-extrabold uppercase tracking-wider">
                      {activeShowcase.badge}
                    </span>
                    <span className="text-xs font-extrabold">{activeShowcase.headline}</span>
                  </div>
                  <ul className="mt-2.5 space-y-1.5 text-xs font-semibold">
                    {activeShowcase.points.map((pt) => (
                      <li key={pt} className="flex items-start gap-2">
                        <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                        <span>{pt}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>

            {/* Hero Right: Auth Card (No credit counts shown before login) */}
            <div className="animate-enter-up lg:col-span-5" style={{ animationDelay: "0.08s" }}>
              <div className="glass-card border-white/95 bg-white/90 p-5 shadow-xl backdrop-blur-xl sm:p-6">
                <div className="mb-3 flex items-center justify-between">
                  <div>
                    <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-violet-600">
                      Student &amp; Teacher Portal
                    </span>
                    <h2 className="text-lg font-extrabold text-slate-900">
                      Create Your Topio Account
                    </h2>
                  </div>
                  <span className="rounded-full bg-violet-100 px-2.5 py-1 text-[10px] font-bold text-violet-800">
                    Instant Access
                  </span>
                </div>

                <AuthEntryForm defaultTab="signup" defaultRole="student" />
              </div>
            </div>
          </div>
        </section>

        {/* ================= 2. 5 STUDIO OUTPUTS SHOWCASE ================= */}
        <section id="formats" className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:py-16">
          <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
            <div>
              <span className="font-mono text-xs font-bold uppercase tracking-wider text-violet-700">
                One Workspace · Five Outputs
              </span>
              <h2 className="mt-1 text-2xl font-extrabold text-slate-900 sm:text-3xl">
                Every Study &amp; Teaching Tool Available Inside Topio Studio
              </h2>
            </div>
            {isAuthenticated ? (
              <Link
                href="/studio"
                className="inline-flex items-center gap-1.5 text-xs font-extrabold text-violet-700 hover:text-violet-900"
              >
                Launch Studio <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            ) : (
              <button
                type="button"
                onClick={() => openAuthModal("signup", "student")}
                className="inline-flex items-center gap-1.5 text-xs font-extrabold text-violet-700 hover:text-violet-900"
              >
                Launch Studio <ArrowRight className="h-3.5 w-3.5" />
              </button>
            )}
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {[
              {
                icon: Layers,
                tag: "Notes PDF",
                title: "Deep Hinglish & English Notes",
                desc: "Concept-by-concept mastery with textbook figures, KaTeX math, derivations, code traces, and solved university/board answers.",
                chip: "Zero-to-Hero Depth",
                color: "bg-violet-100 text-violet-700",
              },
              {
                icon: Presentation,
                tag: "Editable PPTX",
                title: "Exam-Writable Slide Decks",
                desc: "Crisp Simple English points with clean indentation, comparison tables, score boosters, and rapid-recall summary slides.",
                chip: "16:9 Widescreen",
                color: "bg-sky-100 text-sky-700",
              },
              {
                icon: Smartphone,
                tag: "A4 Cheat Sheet",
                title: "Full-Page Revision Poster",
                desc: "Packs an entire chapter's formulas, reactions, differences, and key terms edge-to-edge on one printable A4 PNG & PDF.",
                chip: "High-DPI Print + Mobile",
                color: "bg-pink-100 text-pink-700",
              },
              {
                icon: FileCheck2,
                tag: "Question Paper",
                title: "5 to 100 Marks Practice & Test Papers",
                desc: "Modelled on recent 3-year CBSE / Delhi DoE patterns with competency MCQs, Case Studies, and full Teacher Answer Keys.",
                chip: "Custom Marks + Key",
                color: "bg-emerald-100 text-emerald-700",
              },
              {
                icon: ClipboardCheck,
                tag: "College Assignments",
                title: "Assignment Solutions (Upload & Solve)",
                desc: "Exclusive to College students: upload assignment PDFs or paste questions for concise, point-wise solutions covering every criterion, derivations, and verified answers.",
                chip: "Point-Wise + Derivations",
                color: "bg-indigo-100 text-indigo-700",
              },
              {
                icon: Building2,
                tag: "Teacher Branding",
                title: "Test Series & Coaching Branding Studio",
                desc: "Teachers enter their school or institute name, optional logo, custom test-series header, and diagonal watermark directly on generated papers.",
                chip: "Optional Logo Support",
                color: "bg-amber-100 text-amber-700",
              },
            ].map((card) => {
              const Icon = card.icon;
              return (
                <div
                  key={card.title}
                  className="glass-card flex flex-col justify-between bg-white/80 p-5 backdrop-blur-md transition duration-300 hover:-translate-y-1 hover:shadow-xl"
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <div
                        className={`inline-flex h-10 w-10 items-center justify-center rounded-xl ${card.color}`}
                      >
                        <Icon className="h-5 w-5" />
                      </div>
                      <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[10px] font-bold text-slate-600">
                        {card.chip}
                      </span>
                    </div>
                    <h3 className="mt-3.5 text-sm font-extrabold text-slate-900">{card.title}</h3>
                    <p className="mt-1.5 text-xs leading-relaxed text-slate-600">{card.desc}</p>
                  </div>
                  <div className="mt-4 pt-2 text-[11px] font-extrabold text-violet-700">
                    {card.tag} →
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* ================= 3. ANTIGRAVITY BENTO FEATURES ================= */}
        <section id="features" className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:py-16">
          <div className="mb-8 max-w-2xl">
            <span className="font-mono text-xs font-bold uppercase tracking-wider text-indigo-700">
              Why Topio
            </span>
            <h2 className="mt-1 text-2xl font-extrabold text-slate-900 sm:text-3xl">
              Built for Real Indian Exams, Syllabi &amp; Last-Minute Revision
            </h2>
          </div>

          <div className="grid gap-4 md:grid-cols-6">
            <div className="glass-card bg-white/82 p-5 backdrop-blur-md md:col-span-3">
              <div className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-violet-100 text-violet-700">
                <BookOpen className="h-4.5 w-4.5" />
              </div>
              <h3 className="mt-3 text-base font-extrabold text-slate-900">
                1-Click NCERT Chapters + Smart Diagram Cropping
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Pick Classes 6–12 right inside Topio — we download official NCERT chapters and crop
                scientific diagrams, circuits, and ray illustrations while filtering out irrelevant
                character doodles.
              </p>
            </div>

            <div className="glass-card bg-white/82 p-5 backdrop-blur-md md:col-span-3">
              <div className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-100 text-emerald-700">
                <Award className="h-4.5 w-4.5" />
              </div>
              <h3 className="mt-3 text-base font-extrabold text-slate-900">
                3-Year DoE / CBSE Competency Pattern Calibration
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Question papers mirror modern board &amp; pre-board standards: statement-combination
                MCQs, misconception-trap Assertion-Reason questions, lab-scenario 2M/3M, and
                real-world Case Studies.
              </p>
            </div>

            <div className="glass-card bg-white/82 p-5 backdrop-blur-md md:col-span-2">
              <div className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-sky-100 text-sky-700">
                <Upload className="h-4.5 w-4.5" />
              </div>
              <h3 className="mt-3 text-sm font-extrabold text-slate-900">
                Multi-PDF &amp; Pasted Syllabus Input
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Upload up to 10 chapters at once or paste your semester unit syllabus directly — no
                missing subtopics.
              </p>
            </div>

            <div className="glass-card bg-white/82 p-5 backdrop-blur-md md:col-span-2">
              <div className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-amber-100 text-amber-700">
                <FileText className="h-4.5 w-4.5" />
              </div>
              <h3 className="mt-3 text-sm font-extrabold text-slate-900">
                B.Tech &amp; University Complete Depth
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Derivations, step-by-step numericals, algorithm traces, and high-priority long Q&As
                engineered so one pack covers the whole unit.
              </p>
            </div>

            <div className="glass-card bg-white/82 p-5 backdrop-blur-md md:col-span-2">
              <div className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-pink-100 text-pink-700">
                <Palette className="h-4.5 w-4.5" />
              </div>
              <h3 className="mt-3 text-sm font-extrabold text-slate-900">
                Institute Branding Studio (Teachers)
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Enter your coaching or school name, optional logo, custom test-series header, and
                diagonal watermark on generated papers.
              </p>
            </div>
          </div>
        </section>

        {/* ================= 4. STUDENT VS TEACHER ACCOUNTS ================= */}
        <section id="roles" className="mx-auto max-w-7xl px-4 pt-8 pb-20 sm:px-6">
          <div className="mb-8 text-center">
            <span className="font-mono text-xs font-bold uppercase tracking-wider text-sky-700">
              Dedicated Experiences
            </span>
            <h2 className="mt-1 text-2xl font-extrabold text-slate-900 sm:text-3xl">
              Choose Student Mode or Teacher Mode
            </h2>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            <div className="glass-card border-sky-200/90 bg-white/82 p-6 backdrop-blur-md transition hover:-translate-y-1 hover:shadow-xl">
              <div className="flex items-center justify-between">
                <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-sky-100 text-sky-700">
                  <GraduationCap className="h-5 w-5" />
                </div>
                <span className="rounded-full bg-sky-100 px-3 py-1 text-[11px] font-bold text-sky-800">
                  School (6–12) &amp; College
                </span>
              </div>
              <h3 className="mt-4 text-xl font-extrabold text-slate-900">For Students</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Understand tough chapters quickly with Hinglish Notes, practice important questions,
                and revise fast with single-page A4 Cheat Sheets.
              </p>
              <ul className="mt-4 space-y-2 text-xs font-semibold text-slate-700">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-sky-600" />
                  1-Click NCERT chapter selection or semester syllabus paste
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-sky-600" />
                  Exam-writable Simple English PPT slides + step-by-step solutions
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-sky-600" />
                  Full-page Vertical A4 Cheat Sheets for last-minute revision
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-sky-600" />
                  College Track: Upload assignments for point-wise derivations &amp; verified solutions
                </li>
              </ul>
              <button
                type="button"
                onClick={() => openAuthModal("signup", "student")}
                className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-sky-600 py-2.5 text-xs font-extrabold text-white transition hover:bg-sky-700"
              >
                Start as Student <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>

            <div className="glass-card border-violet-200/90 bg-white/82 p-6 backdrop-blur-md transition hover:-translate-y-1 hover:shadow-xl">
              <div className="flex items-center justify-between">
                <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-violet-100 text-violet-700">
                  <School className="h-5 w-5" />
                </div>
                <span className="rounded-full bg-violet-100 px-3 py-1 text-[11px] font-bold text-violet-800">
                  Schools &amp; Coaching Centers
                </span>
              </div>
              <h3 className="mt-4 text-xl font-extrabold text-slate-900">For Teachers</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Generate custom test series, marking schemes, classroom PPTs, and institute-branded
                handouts in seconds.
              </p>
              <ul className="mt-4 space-y-2 text-xs font-semibold text-slate-700">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-violet-600" />
                  Custom 5–100 marks tests + separate Teacher Answer Key PDF
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-violet-600" />
                  Dedicated Test Series + Institute Name &amp; Watermark Branding
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-violet-600" />
                  Optional logo support tailored for schools &amp; coaching centers
                </li>
              </ul>
              <button
                type="button"
                onClick={() => openAuthModal("signup", "teacher")}
                className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-violet-600 py-2.5 text-xs font-extrabold text-white transition hover:bg-violet-700"
              >
                Start as Teacher <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="relative z-10 border-t border-white/75 bg-white/78 py-5 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 text-xs text-slate-500 sm:px-6">
          <div className="flex items-center gap-2.5 font-bold text-slate-700">
            <img src="/topio-logo.png" alt="Topio" className="h-7 w-auto object-contain" />
            <span>· Exam-Ready Study &amp; Teaching Studio</span>
          </div>
          <div className="flex items-center gap-5 font-semibold">
            {isAuthenticated ? (
              <>
                <Link href="/studio" className="hover:text-violet-700">
                  Generate Studio
                </Link>
                <Link href="/history" className="hover:text-violet-700">
                  Library
                </Link>
              </>
            ) : (
              <>
                <button
                  type="button"
                  onClick={() => openAuthModal("signin", "student")}
                  className="hover:text-violet-700"
                >
                  Generate Studio
                </button>
                <button
                  type="button"
                  onClick={() => openAuthModal("signin", "student")}
                  className="hover:text-violet-700"
                >
                  Library
                </button>
              </>
            )}
            {accountRole === "teacher" && (
              <Link href="/branding" className="inline-flex items-center gap-1 hover:text-violet-700">
                <Building2 className="h-3.5 w-3.5" />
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

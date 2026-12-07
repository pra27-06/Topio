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
import { useEffect, useState, type MouseEvent, type ReactNode } from "react";

import { AuthEntryForm } from "@/components/auth/AuthEntryForm";
import { StudyCanvasEngine } from "@/components/landing/StudyCanvasEngine";
import { TopioIntroSplash } from "@/components/landing/TopioIntroSplash";
import { type AccountRole, useWorkspace } from "@/components/workspace/WorkspaceProvider";

/** Interactive 3D perspective card responding smoothly to pointer position (Reel 3 aesthetic). */
function SpatialTiltCard({
  children,
  className = "",
  shiftX = 0,
  shiftY = 0,
}: {
  children: ReactNode;
  className?: string;
  shiftX?: number;
  shiftY?: number;
}) {
  const [tilt, setTilt] = useState({ rx: 0, ry: 0, hover: false });

  function handleMove(e: MouseEvent<HTMLDivElement>) {
    const rect = e.currentTarget.getBoundingClientRect();
    const nx = (e.clientX - rect.left) / Math.max(1, rect.width) - 0.5;
    const ny = (e.clientY - rect.top) / Math.max(1, rect.height) - 0.5;
    setTilt({ rx: -ny * 8, ry: nx * 9, hover: true });
  }

  return (
    <div
      onMouseMove={handleMove}
      onMouseLeave={() => setTilt({ rx: 0, ry: 0, hover: false })}
      style={{
        transform: `perspective(1000px) translate3d(${shiftX}px, ${shiftY}px, 0) rotateX(${tilt.rx}deg) rotateY(${tilt.ry}deg) scale(${tilt.hover ? 1.015 : 1})`,
        transition: tilt.hover
          ? "transform 110ms ease-out, box-shadow 200ms ease"
          : "transform 420ms cubic-bezier(0.22, 1, 0.36, 1), box-shadow 300ms ease",
      }}
      className={className}
    >
      {children}
    </div>
  );
}

export default function EntryLandingPage() {
  const { isAuthenticated, userEmail, userName, accountRole } = useWorkspace();

  const [showIntro, setShowIntro] = useState(true);
  const [introKey, setIntroKey] = useState(0);
  const [scrollP, setScrollP] = useState(0);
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
      pillClass: "bg-emerald-400 text-slate-950",
      points: [
        "Intuitive everyday hooks before formal textbook definitions",
        "Line-by-line C++ / Python / Java code walkthroughs & dry runs",
        "Basic -> Medium -> Hard solved Q&As + cropped textbook figures",
      ],
    },
    {
      label: "Exam PPT",
      icon: Presentation,
      badge: "EDITABLE 16:9 SLIDE DECK",
      headline: "Direct Exam-Writable Answers",
      pillClass: "bg-amber-300 text-slate-950",
      points: [
        "Crisp Simple English points students can write directly in exams",
        "Comparison tables, code walkthrough slides & solved Q&A cards",
        "Rapid-recall summary deck built for night-before revision",
      ],
    },
    {
      label: "Cheat Sheet",
      icon: Smartphone,
      badge: "VERTICAL A4 POSTER · PDF + PNG",
      headline: "Entire Chapter on One Printable Page",
      pillClass: "bg-violet-400 text-slate-950",
      points: [
        "Color-coded Bento grid with every key formula & definition",
        "High-DPI printable A4 poster + crisp phone-ready PNG",
        "Built for fast morning-of-exam scanning",
      ],
    },
    {
      label: "Test Paper",
      icon: FileCheck2,
      badge: "5 TO 100 MARKS · EDUDEL / CBSE PATTERN",
      headline: "Hardest Board-Level Papers & Keys",
      pillClass: "bg-sky-300 text-slate-950",
      points: [
        "Multi-statement competency MCQs, Assertion-Reason traps & Case Studies",
        "Custom 5–100 marks strictly grounded in your exact syllabus",
        "Separate step-by-step Teacher Marking Scheme + institute branding",
      ],
    },
    {
      label: "Assignments",
      icon: ClipboardCheck,
      badge: "COLLEGE STUDENT ASSIGNMENT SOLVER",
      headline: "Concise Point-Wise Solutions + Derivations",
      pillClass: "bg-emerald-300 text-slate-950",
      points: [
        "Upload assignment PDFs or paste questions for exact answers",
        "Point-wise criteria coverage with zero unnecessary filler",
        "Full step-by-step derivations & verified final numerical values",
      ],
    },
  ];

  const activeShowcase = outputShowcase[activeOutputIdx];

  // Smooth scroll-linked horizontal & vertical kinetic typography offsets (non-negative so left edges never clip)
  const heroLine1X = Math.round(Math.min(96, scrollP * 140));
  const heroLine2X = Math.round(Math.max(0, 34 - scrollP * 160));
  const heroLine3Y = Math.round(Math.min(28, scrollP * 42));
  const formatsHeadingX = Math.round(Math.max(0, Math.min(44, scrollP * 110)));
  const editorialHeadingX = Math.round(Math.max(0, (0.72 - scrollP) * 85));
  const rolesHeadingX = Math.round(Math.max(-24, Math.min(40, (scrollP - 0.78) * 120)));

  const marqueeItemsA = [
    "ZERO-TO-HERO NOTES",
    "WORKING C++ & PYTHON CODE",
    "HARDEST EDUDEL BOARD PAPERS",
    "SYLLABUS PHOTO OCR",
    "1-CLICK NCERT CHAPTERS",
    "STEP-BY-STEP DERIVATIONS",
  ];
  const marqueeItemsB = [
    "WHATSAPP HINGLISH",
    "16:9 EDITABLE PPTX",
    "VERTICAL A4 CHEAT SHEETS",
    "COLLEGE ASSIGNMENT SOLVER",
    "BASIC → MEDIUM → HARD Q&AS",
    "INSTITUTE BRANDING STUDIO",
  ];

  return (
    <div className="relative min-h-screen overflow-x-clip bg-[#050711] text-slate-100">
      {/* Opening Pixel-Mosaic Reveal Curtain (Zero Cartoons) */}
      {showIntro && (
        <TopioIntroSplash key={introKey} onComplete={() => setShowIntro(false)} />
      )}

      {/* Continuous Natural Live Photography + 3D Particle Nebula + Scroll Telemetry */}
      <StudyCanvasEngine onProgress={setScrollP} />

      {/* Auth Modal */}
      {authModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-lg">
          <div className="animate-enter-up w-full max-w-md rounded-2xl border border-white/25 bg-white/95 p-6 text-slate-900 shadow-[0_25px_80px_rgba(0,0,0,0.65)]">
            <div className="mb-4 flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-violet-100 bg-white shadow-xs">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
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

      {/* Sleek Minimal Obsidian Glass Header */}
      <header className="sticky top-0 z-40 border-b border-white/10 bg-[#060813]/70 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
          <div className="flex items-center gap-6">
            <Link href="/" className="flex shrink-0 items-center gap-2.5">
              <span className="rounded-xl bg-white/95 px-2.5 py-1 shadow-xs">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src="/topio-logo.png"
                  alt="Topio"
                  className="h-7 w-auto object-contain"
                />
              </span>
            </Link>

            <nav className="hidden items-center gap-5 border-l border-white/15 pl-5 font-mono text-[11px] font-semibold tracking-wider text-slate-300 uppercase md:flex">
              <a href="#formats" className="transition hover:text-emerald-300">
                Formats
              </a>
              <a href="#features" className="transition hover:text-amber-200">
                Architecture
              </a>
              <a href="#roles" className="transition hover:text-violet-300">
                Access
              </a>
            </nav>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={replayIntro}
              className="hidden items-center gap-1.5 rounded-full border border-white/15 bg-white/5 px-3 py-1.5 font-mono text-[10px] font-semibold tracking-wider text-emerald-200 uppercase transition hover:border-emerald-300/40 hover:bg-white/10 sm:inline-flex"
            >
              <Sparkles className="h-3 w-3" />
              <span>Replay Intro</span>
            </button>
            {isAuthenticated ? (
              <Link
                href="/studio"
                className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-emerald-400 via-amber-200 to-violet-400 px-4 py-1.5 text-xs font-extrabold text-slate-950 shadow-lg transition hover:brightness-105"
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
                  className="rounded-full border border-white/20 bg-white/5 px-3.5 py-1.5 text-xs font-bold text-white transition hover:bg-white/15"
                >
                  Log In
                </button>
                <button
                  type="button"
                  onClick={() => openAuthModal("signup", "student")}
                  className="inline-flex items-center gap-1.5 rounded-full bg-[#F5EFE6] px-4 py-1.5 text-xs font-extrabold text-slate-950 shadow-sm transition hover:bg-white"
                >
                  <Sparkles className="h-3.5 w-3.5 text-violet-700" />
                  Create Account
                </button>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Main Content Foreground */}
      <main className="relative z-10">
        {/* ================= 1. CINEMATIC KINETIC HERO + AUTH PORTAL ================= */}
        <section className="mx-auto max-w-7xl px-4 pt-10 pb-14 sm:px-6 lg:pt-14 lg:pb-20">
          <div className="grid items-start gap-8 lg:grid-cols-12">
            {/* Hero Left: Moving Kinetic Typography + Interactive Format Lens */}
            <div className="space-y-6 lg:col-span-7">
              <div className="animate-drift-horizontal inline-flex flex-wrap items-center gap-2 rounded-full border border-emerald-400/30 bg-[#0B111E]/75 px-3.5 py-1.5 font-mono text-[10px] font-bold tracking-[0.18em] text-emerald-300 uppercase backdrop-blur-md">
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-emerald-400" />
                <span>CBSE Classes 6–12 · B.Tech &amp; College · Coaching Institutes</span>
              </div>

              {/* Scroll-Scrubbed Moving Split Display Headline */}
              <div className="py-1">
                <h1 className="space-y-1">
                  <span
                    className="font-display-syne block text-4xl font-extrabold tracking-tight text-white will-change-transform sm:text-5xl lg:text-6xl"
                    style={{
                      transform: `translate3d(${heroLine1X}px, 0, 0)`,
                      transition: "transform 80ms linear",
                    }}
                  >
                    DON&apos;T JUST READ.
                  </span>
                  <span
                    className="font-editorial block text-5xl italic tracking-tight text-[#F5E6C8] will-change-transform sm:text-6xl lg:text-7xl"
                    style={{
                      transform: `translate3d(${heroLine2X}px, 0, 0)`,
                      transition: "transform 80ms linear",
                    }}
                  >
                    Conquer Every
                  </span>
                  <span
                    className="animate-float-vertical font-display-syne block bg-gradient-to-r from-emerald-300 via-amber-200 to-violet-300 bg-clip-text text-5xl font-extrabold tracking-tight text-transparent sm:text-6xl lg:text-7xl"
                    style={{
                      marginTop: `${Math.min(18, heroLine3Y * 0.25)}px`,
                    }}
                  >
                    EXAM PAPER.
                  </span>
                </h1>
              </div>

              <p className="max-w-xl text-sm leading-relaxed text-slate-300 sm:text-base">
                Drop textbook chapters, upload a syllabus photo, or pick NCERT Classes 6–12. Get{" "}
                <span className="font-semibold text-[#F5E6C8]">
                  zero-to-hero Hinglish / English Notes
                </span>{" "}
                with full working code, <span className="font-semibold text-emerald-300">16:9 PPTs</span>,{" "}
                <span className="font-semibold text-violet-300">A4 Cheat Sheets</span>, and{" "}
                <span className="font-semibold text-sky-300">hardest Board-Level Papers</span>.
              </p>

              <div className="flex flex-wrap items-center gap-3">
                {isAuthenticated ? (
                  <Link
                    href="/studio"
                    className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-emerald-400 via-amber-200 to-violet-300 px-6 py-3 text-sm font-extrabold text-slate-950 shadow-[0_12px_36px_rgba(16,185,129,0.28)] transition hover:scale-[1.02]"
                  >
                    <span>Open Study Studio</span>
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                ) : (
                  <button
                    type="button"
                    onClick={() => openAuthModal("signup", "student")}
                    className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-emerald-400 via-amber-200 to-violet-300 px-6 py-3 text-sm font-extrabold text-slate-950 shadow-[0_12px_36px_rgba(16,185,129,0.28)] transition hover:scale-[1.02]"
                  >
                    <span>Enter Topio Studio</span>
                    <ArrowRight className="h-4 w-4" />
                  </button>
                )}
                <a
                  href="#formats"
                  className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/8 px-5 py-3 text-sm font-bold text-white backdrop-blur-md transition hover:bg-white/15"
                >
                  <span>Explore the System</span>
                </a>
              </div>

              {/* Frosted Obsidian Interactive Output Lens */}
              <SpatialTiltCard className="rounded-2xl border border-white/15 bg-[#080B17]/78 p-4 shadow-2xl backdrop-blur-xl">
                <div className="mb-3 flex flex-wrap gap-1.5">
                  {outputShowcase.map((item, idx) => {
                    const Icon = item.icon;
                    return (
                      <button
                        key={item.label}
                        type="button"
                        onClick={() => setActiveOutputIdx(idx)}
                        className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-[11px] font-extrabold transition ${
                          activeOutputIdx === idx
                            ? item.pillClass
                            : "border border-white/10 bg-white/5 text-slate-300 hover:bg-white/12 hover:text-white"
                        }`}
                      >
                        <Icon className="h-3.5 w-3.5" />
                        <span>{item.label}</span>
                      </button>
                    );
                  })}
                </div>
                <div className="rounded-xl border border-white/10 bg-white/[0.04] p-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-[10px] font-bold tracking-[0.16em] text-amber-200 uppercase">
                      {activeShowcase.badge}
                    </span>
                    <span className="text-xs font-extrabold text-white">
                      {activeShowcase.headline}
                    </span>
                  </div>
                  <ul className="mt-2.5 space-y-1.5 text-xs font-medium text-slate-300">
                    {activeShowcase.points.map((pt) => (
                      <li key={pt} className="flex items-start gap-2">
                        <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
                        <span>{pt}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </SpatialTiltCard>
            </div>

            {/* Hero Right: Crisp Account Portal Over Volumetric Halo */}
            <div className="relative lg:col-span-5">
              <div
                className="pointer-events-none absolute -inset-3 rounded-3xl opacity-55 blur-2xl"
                style={{
                  background:
                    "linear-gradient(135deg, rgba(16,185,129,0.28), rgba(251,191,36,0.2), rgba(139,92,246,0.34))",
                }}
              />
              <div className="relative rounded-2xl border border-white/30 bg-white/95 p-5 text-slate-900 shadow-[0_28px_80px_rgba(0,0,0,0.65)] backdrop-blur-2xl sm:p-6">
                <div className="mb-3 flex items-center justify-between border-b border-slate-100 pb-3">
                  <div>
                    <span className="font-mono text-[10px] font-bold tracking-[0.16em] text-violet-700 uppercase">
                      Verified Account Portal
                    </span>
                    <h2 className="text-lg font-extrabold text-slate-900">
                      Sign In or Create Account
                    </h2>
                  </div>
                  <span className="rounded-full bg-slate-900 px-2.5 py-1 font-mono text-[10px] font-bold text-amber-200">
                    REQUIRED
                  </span>
                </div>

                <AuthEntryForm defaultTab="signup" defaultRole="student" />
              </div>
            </div>
          </div>
        </section>

        {/* ================= COUNTER-MOVING KINETIC TYPOGRAPHY RIBBONS ================= */}
        <section className="relative my-4 -rotate-1 overflow-hidden border-y border-white/12 bg-[#070A15]/85 py-3.5 backdrop-blur-md">
          <div className="animate-marquee-left items-center gap-8">
            {[...marqueeItemsA, ...marqueeItemsA].map((item, idx) => (
              <span
                key={`ma-${idx}`}
                className="font-display-syne inline-flex shrink-0 items-center gap-6 text-sm font-extrabold tracking-[0.2em] text-emerald-200/90 uppercase sm:text-base"
              >
                <span>{item}</span>
                <span className="h-1.5 w-1.5 rounded-full bg-amber-300" />
              </span>
            ))}
          </div>
          <div className="animate-marquee-right mt-2 items-center gap-8">
            {[...marqueeItemsB, ...marqueeItemsB].map((item, idx) => (
              <span
                key={`mb-${idx}`}
                className="font-editorial inline-flex shrink-0 items-center gap-6 text-lg italic tracking-wider text-[#F5E6C8]/90 sm:text-xl"
              >
                <span>{item}</span>
                <span className="font-mono text-xs not-italic text-violet-300">//</span>
              </span>
            ))}
          </div>
        </section>

        {/* ================= 2. SPATIAL STAGGERED FORMATS (REEL 3 DEPTH CARDS) ================= */}
        <section id="formats" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:py-24">
          <div className="mb-12 flex flex-wrap items-end justify-between gap-4">
            <div
              className="will-change-transform"
              style={{
                transform: `translate3d(${formatsHeadingX}px, 0, 0)`,
                transition: "transform 90ms linear",
              }}
            >
              <span className="font-mono text-xs font-bold tracking-[0.25em] text-emerald-300 uppercase">
                02 // One Workspace · Five Artifacts
              </span>
              <h2 className="mt-2 flex flex-wrap items-baseline gap-x-3 text-3xl font-extrabold text-white sm:text-5xl">
                <span className="font-display-syne">FIVE FORMATS.</span>
                <span className="font-editorial italic text-[#F5E6C8]">Zero Fluff.</span>
              </h2>
            </div>

            {isAuthenticated ? (
              <Link
                href="/studio"
                className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-4 py-2 font-mono text-xs font-bold text-amber-200 backdrop-blur-md transition hover:bg-white/20"
              >
                LAUNCH STUDIO <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            ) : (
              <button
                type="button"
                onClick={() => openAuthModal("signup", "student")}
                className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-4 py-2 font-mono text-xs font-bold text-amber-200 backdrop-blur-md transition hover:bg-white/20"
              >
                LAUNCH STUDIO <ArrowRight className="h-3.5 w-3.5" />
              </button>
            )}
          </div>

          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {[
              {
                icon: Layers,
                tag: "NOTES PDF",
                title: "Deep Hinglish & English Study Notes",
                desc: "Every syllabus subtopic explained from zero with full C++/Python/Java programs, line-by-line explanations, dry runs, KaTeX math, and solved Basic -> Hard Q&As.",
                chip: "Full Subtopic Depth",
                accent: "from-emerald-400/20 to-teal-500/5 border-emerald-400/25 text-emerald-300",
                staggerY: 0,
              },
              {
                icon: Presentation,
                tag: "EDITABLE PPTX",
                title: "16:9 Exam-Writable Slide Decks",
                desc: "Crisp Simple English slides paired with Code Walkthrough decks, comparison tables, visual diagrams, and solved university/board Q&A checklists.",
                chip: "16:9 Widescreen",
                accent: "from-sky-400/20 to-indigo-500/5 border-sky-400/25 text-sky-300",
                staggerY: 18,
              },
              {
                icon: Smartphone,
                tag: "A4 CHEAT SHEET",
                title: "One-Page High-DPI Revision Poster",
                desc: "Condenses an entire chapter's equations, laws, reactions, and differences cleanly edge-to-edge on one printable A4 PDF + phone PNG.",
                chip: "PDF + High-DPI PNG",
                accent: "from-amber-400/20 to-orange-500/5 border-amber-300/25 text-amber-200",
                staggerY: -10,
              },
              {
                icon: FileCheck2,
                tag: "QUESTION PAPER",
                title: "Hardest Edudel / CBSE Board Exams",
                desc: "Calibrated from recent Delhi DoE & CBSE papers: multi-statement MCQs, tricky Assertion-Reason traps, numericals, Case Studies, and full Teacher Keys.",
                chip: "5–100 Marks + Key",
                accent: "from-violet-400/20 to-fuchsia-500/5 border-violet-400/25 text-violet-300",
                staggerY: 10,
              },
              {
                icon: ClipboardCheck,
                tag: "ASSIGNMENT SOLVER",
                title: "College Assignments: Concise & Verified",
                desc: "Drop any college assignment PDF or questions to get concise point-wise answers meeting every criterion with step-by-step derivations.",
                chip: "College Exclusive",
                accent: "from-teal-400/20 to-emerald-500/5 border-teal-300/25 text-teal-200",
                staggerY: 26,
              },
              {
                icon: Building2,
                tag: "TEACHER BRANDING",
                title: "Institute Watermark & Paper Headers",
                desc: "Teachers & coaching centers stamp their school/academy name, test series banner, optional logo, and diagonal watermark directly on Papers.",
                chip: "Teacher Pro Studio",
                accent: "from-pink-400/20 to-rose-500/5 border-pink-400/25 text-pink-300",
                staggerY: 4,
              },
            ].map((card, i) => {
              const Icon = card.icon;
              const driftX = Math.round((scrollP - 0.35) * (i % 2 === 0 ? -18 : 18));
              return (
                <SpatialTiltCard
                  key={card.title}
                  shiftX={driftX}
                  shiftY={card.staggerY}
                  className={`rounded-2xl border bg-gradient-to-br ${card.accent} bg-[#090D1C]/80 p-5 shadow-2xl backdrop-blur-xl`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-white/15 bg-white/10">
                      <Icon className="h-5 w-5" />
                    </span>
                    <span className="rounded-full border border-white/15 bg-black/30 px-2.5 py-1 font-mono text-[10px] font-bold text-slate-200">
                      {card.chip}
                    </span>
                  </div>
                  <div className="mt-4 font-mono text-[10px] font-bold tracking-[0.2em] uppercase opacity-80">
                    {card.tag}
                  </div>
                  <h3 className="mt-1 text-base font-extrabold text-white">{card.title}</h3>
                  <p className="mt-2 text-xs leading-relaxed text-slate-300">{card.desc}</p>
                </SpatialTiltCard>
              );
            })}
          </div>
        </section>

        {/* ================= 3. WARM EDITORIAL CONTRAST BAND (REEL 2 SWIRL FEEL) ================= */}
        <section
          id="features"
          className="relative mx-auto my-8 max-w-7xl rounded-3xl border border-[#E7DEC8]/50 bg-[#F5EFE6]/95 px-6 py-14 text-slate-900 shadow-[0_30px_90px_rgba(0,0,0,0.55)] backdrop-blur-xl sm:px-10 lg:py-16"
        >
          <div className="mb-10 flex flex-wrap items-end justify-between gap-4">
            <div
              className="will-change-transform"
              style={{
                transform: `translate3d(${editorialHeadingX}px, 0, 0)`,
                transition: "transform 90ms linear",
              }}
            >
              <span className="font-mono text-xs font-bold tracking-[0.22em] text-amber-800 uppercase">
                03 // Architectural Precision
              </span>
              <h2 className="mt-1.5 text-3xl font-extrabold text-slate-950 sm:text-5xl">
                <span className="font-editorial italic">Engineered</span>{" "}
                <span className="font-display-syne">For Full Marks.</span>
              </h2>
            </div>
            <p className="animate-drift-horizontal max-w-md text-xs font-medium leading-relaxed text-slate-700 sm:text-sm">
              Every chapter PDF, syllabus screenshot, and diagram passes through strict verification so
              formulas, derivations, code snippets, and page formatting render print-ready on Try #1.
            </p>
          </div>

          <div className="grid gap-4 md:grid-cols-6">
            <div className="rounded-2xl border border-slate-900/10 bg-white/80 p-5 shadow-xs transition duration-300 hover:-translate-y-1 md:col-span-3">
              <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-slate-900 text-amber-200">
                <BookOpen className="h-5 w-5" />
              </div>
              <h3 className="mt-3 text-base font-extrabold text-slate-950">
                1-Click NCERT Chapters + Smart Diagram Cropping
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Fetch official Classes 6–12 NCERT chapters straight inside Studio — crops authentic
                circuits, ray optics, and biology diagrams cleanly while filtering decorative clutter.
              </p>
            </div>

            <div className="rounded-2xl border border-slate-900/10 bg-white/80 p-5 shadow-xs transition duration-300 hover:-translate-y-1 md:col-span-3">
              <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-950 text-emerald-200">
                <Award className="h-5 w-5" />
              </div>
              <h3 className="mt-3 text-base font-extrabold text-slate-950">
                Live Delhi DoE / Edudel Hardest Exam Calibration
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Inspects recent 3-year Edudel papers across Sections A–E to match true board rigor:
                statement MCQs, deceptive Assertion-Reason traps, quantitative problems, and Case Studies.
              </p>
            </div>

            <div className="rounded-2xl border border-slate-900/10 bg-white/80 p-5 shadow-xs transition duration-300 hover:-translate-y-1 md:col-span-2">
              <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-violet-950 text-violet-200">
                <Upload className="h-5 w-5" />
              </div>
              <h3 className="mt-3 text-sm font-extrabold text-slate-950">
                Chapter PDFs + Syllabus Pic OCR
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Upload up to 10 chapter PDFs together with a screenshot/photo of your unit syllabus —
                OCR aligns every note strictly to your syllabus checklist.
              </p>
            </div>

            <div className="rounded-2xl border border-slate-900/10 bg-white/80 p-5 shadow-xs transition duration-300 hover:-translate-y-1 md:col-span-2">
              <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-amber-950 text-amber-200">
                <FileText className="h-5 w-5" />
              </div>
              <h3 className="mt-3 text-sm font-extrabold text-slate-950">
                Full-Depth Code &amp; Derivations
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Every programming concept ships with prerequisite definitions, working code, line-by-line
                walkthroughs, dry runs, and zero-skip step-by-step math.
              </p>
            </div>

            <div className="rounded-2xl border border-slate-900/10 bg-white/80 p-5 shadow-xs transition duration-300 hover:-translate-y-1 md:col-span-2">
              <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-slate-900 text-pink-200">
                <Palette className="h-5 w-5" />
              </div>
              <h3 className="mt-3 text-sm font-extrabold text-slate-950">
                Coaching Institute Branding
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Teachers add institute headers, logos, and subtle watermarks onto custom 5–100 mark
                question papers and marking keys.
              </p>
            </div>
          </div>
        </section>

        {/* ================= 4. STUDENT VS TEACHER SPATIAL PORTALS ================= */}
        <section id="roles" className="mx-auto max-w-7xl px-4 pt-12 pb-24 sm:px-6">
          <div
            className="mb-10 text-center will-change-transform"
            style={{
              transform: `translate3d(${rolesHeadingX}px, 0, 0)`,
              transition: "transform 90ms linear",
            }}
          >
            <span className="font-mono text-xs font-bold tracking-[0.24em] text-violet-300 uppercase">
              04 // Choose Your Account
            </span>
            <h2 className="mt-2 text-3xl font-extrabold text-white sm:text-5xl">
              <span className="font-display-syne">STUDENT</span>{" "}
              <span className="font-editorial italic text-amber-200">or</span>{" "}
              <span className="font-display-syne">TEACHER.</span>
            </h2>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            <SpatialTiltCard className="animate-float-vertical rounded-3xl border border-sky-400/25 bg-[#080C1B]/82 p-7 shadow-2xl backdrop-blur-xl">
              <div className="flex items-center justify-between">
                <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl border border-sky-400/30 bg-sky-400/15 text-sky-300">
                  <GraduationCap className="h-6 w-6" />
                </div>
                <span className="rounded-full border border-sky-400/30 bg-sky-400/10 px-3 py-1 font-mono text-[10px] font-bold text-sky-200 uppercase">
                  School 6–12 &amp; College
                </span>
              </div>
              <h3 className="mt-5 font-display-syne text-2xl font-extrabold text-white">
                Student Mode
              </h3>
              <p className="mt-2 text-xs leading-relaxed text-slate-300">
                Decode tough units with Hinglish or English Notes, practice Basic-to-Hard problems,
                solve college assignments, and print single-page A4 Cheat Sheets.
              </p>
              <ul className="mt-5 space-y-2.5 text-xs font-semibold text-slate-200">
                <li className="flex items-center gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                  Chapter PDFs + Syllabus Pic OCR combined in one workspace
                </li>
                <li className="flex items-center gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                  Code walkthroughs, derivations &amp; Basic/Medium/Hard Q&amp;As
                </li>
                <li className="flex items-center gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                  College Assignment Solver with concise criteria-checked answers
                </li>
              </ul>
              <button
                type="button"
                onClick={() => openAuthModal("signup", "student")}
                className="mt-7 inline-flex w-full items-center justify-center gap-2 rounded-full bg-gradient-to-r from-sky-300 to-emerald-300 py-3 text-xs font-extrabold text-slate-950 shadow-lg transition hover:brightness-105"
              >
                Create Student Account <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </SpatialTiltCard>

            <SpatialTiltCard
              className="animate-float-vertical rounded-3xl border border-violet-400/25 bg-[#0A091A]/82 p-7 shadow-2xl backdrop-blur-xl"
              shiftY={12}
            >
              <div className="flex items-center justify-between">
                <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl border border-violet-400/30 bg-violet-400/15 text-violet-300">
                  <School className="h-6 w-6" />
                </div>
                <span className="rounded-full border border-violet-400/30 bg-violet-400/10 px-3 py-1 font-mono text-[10px] font-bold text-violet-200 uppercase">
                  Schools &amp; Coaching
                </span>
              </div>
              <h3 className="mt-5 font-display-syne text-2xl font-extrabold text-white">
                Teacher Mode
              </h3>
              <p className="mt-2 text-xs leading-relaxed text-slate-300">
                Build board-caliber test series, step-by-step Teacher Marking Schemes, classroom
                16:9 PPTX decks, and institute-branded handouts in seconds.
              </p>
              <ul className="mt-5 space-y-2.5 text-xs font-semibold text-slate-200">
                <li className="flex items-center gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-amber-300" />
                  5–100 marks Board-Level papers with separate Teacher Answer Key PDF
                </li>
                <li className="flex items-center gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-amber-300" />
                  Custom institute header, optional logo &amp; diagonal watermark
                </li>
                <li className="flex items-center gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-amber-300" />
                  School NCERT (6–12) + College / Coaching upload modes
                </li>
              </ul>
              <button
                type="button"
                onClick={() => openAuthModal("signup", "teacher")}
                className="mt-7 inline-flex w-full items-center justify-center gap-2 rounded-full bg-gradient-to-r from-violet-300 to-amber-200 py-3 text-xs font-extrabold text-slate-950 shadow-lg transition hover:brightness-105"
              >
                Create Teacher Account <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </SpatialTiltCard>
          </div>
        </section>
      </main>

      {/* Sleek Dark Footer */}
      <footer className="relative z-10 border-t border-white/10 bg-[#050711]/85 py-6 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 text-xs text-slate-400 sm:px-6">
          <div className="flex items-center gap-3 font-bold text-slate-200">
            <span className="rounded-lg bg-white/95 px-2 py-0.5">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src="/topio-logo.png" alt="Topio" className="h-6 w-auto object-contain" />
            </span>
            <span className="font-mono text-[11px] tracking-wide text-slate-400">
              · Exam-Ready Study &amp; Teaching Architecture
            </span>
          </div>
          <div className="flex items-center gap-5 font-mono text-[11px] font-semibold uppercase">
            {isAuthenticated ? (
              <>
                <Link href="/studio" className="transition hover:text-emerald-300">
                  Generate Studio
                </Link>
                <Link href="/history" className="transition hover:text-emerald-300">
                  Library
                </Link>
              </>
            ) : (
              <>
                <button
                  type="button"
                  onClick={() => openAuthModal("signin", "student")}
                  className="transition hover:text-emerald-300"
                >
                  Generate Studio
                </button>
                <button
                  type="button"
                  onClick={() => openAuthModal("signin", "student")}
                  className="transition hover:text-emerald-300"
                >
                  Library
                </button>
              </>
            )}
            {accountRole === "teacher" && isAuthenticated && (
              <Link
                href="/branding"
                className="inline-flex items-center gap-1 transition hover:text-violet-300"
              >
                <Building2 className="h-3.5 w-3.5" />
                Branding
              </Link>
            )}
            <Link href="/upgrade" className="transition hover:text-amber-300">
              Upgrade
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

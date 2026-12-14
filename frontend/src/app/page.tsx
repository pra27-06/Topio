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
import type { ReactNode } from "react";
import { useEffect, useState } from "react";

import { AuthEntryForm } from "@/components/auth/AuthEntryForm";
import { StudyCanvasEngine } from "@/components/landing/StudyCanvasEngine";
import { TopioIntroSplash } from "@/components/landing/TopioIntroSplash";
import { type AccountRole, useWorkspace } from "@/components/workspace/WorkspaceProvider";
import { warmUpBackend } from "@/lib/api-client";

interface SpatialTiltCardProps {
  children: ReactNode;
  className?: string;
  shiftX?: number;
  shiftY?: number;
}

function SpatialTiltCard({
  children,
  className = "",
  shiftX = 0,
  shiftY = 0,
}: SpatialTiltCardProps) {
  const [tilt, setTilt] = useState({ rx: 0, ry: 0, hover: false });

  function handleMove(e: React.MouseEvent<HTMLDivElement>) {
    const rect = e.currentTarget.getBoundingClientRect();
    const nx = (e.clientX - rect.left) / Math.max(1, rect.width) - 0.5;
    const ny = (e.clientY - rect.top) / Math.max(1, rect.height) - 0.5;
    setTilt({ rx: -ny * 7, ry: nx * 9, hover: true });
  }

  return (
    <div
      onMouseMove={handleMove}
      onMouseLeave={() => setTilt({ rx: 0, ry: 0, hover: false })}
      className={`transition-transform duration-300 ease-out will-change-transform ${className}`}
      style={{
        transform: `perspective(950px) translate3d(${shiftX}px, ${shiftY}px, 0) rotateX(${tilt.rx.toFixed(2)}deg) rotateY(${tilt.ry.toFixed(2)}deg) ${
          tilt.hover ? "scale(1.015)" : "scale(1)"
        }`,
      }}
    >
      {children}
    </div>
  );
}

export default function EntryLandingPage() {
  const { isAuthenticated, userEmail, userName, accountRole } = useWorkspace();

  const [showIntro, setShowIntro] = useState(true);
  const [introKey, setIntroKey] = useState(0);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [modalTab, setModalTab] = useState<"signin" | "signup">("signup");
  const [modalRole, setModalRole] = useState<AccountRole>("student");
  const [activeOutputIdx, setActiveOutputIdx] = useState(0);
  const [scrollP, setScrollP] = useState(0);

  useEffect(() => {
    void warmUpBackend();
  }, []);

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
      pillClass: "bg-violet-600 text-white shadow-xs",
      cardClass: "border-violet-200 bg-violet-50/90 text-violet-950",
      points: [
        "Every subtopic explained from zero — with real C++/Python/Java code + dry runs",
        "Auto-cropped textbook diagrams, clean KaTeX formulas & zero wasted page gaps",
        "Solved Basic, Medium & Hard Q&As mapped strictly to your uploaded syllabus",
      ],
    },
    {
      label: "Exam PPT",
      icon: Presentation,
      badge: "EDITABLE 16:9 SLIDE DECK",
      headline: "Direct Exam-Writable Answers",
      pillClass: "bg-sky-600 text-white shadow-xs",
      cardClass: "border-sky-200 bg-sky-50/90 text-sky-950",
      points: [
        "Crisp Simple English points students can write directly in exams",
        "Comparison tables, code walkthrough slides & solved Q&A checklists",
        "Rapid-recall summary deck built for night-before revision",
      ],
    },
    {
      label: "Cheat Sheet",
      icon: Smartphone,
      badge: "VERTICAL A4 POSTER · PDF + PNG",
      headline: "Entire Chapter on One Printable Page",
      pillClass: "bg-pink-600 text-white shadow-xs",
      cardClass: "border-pink-200 bg-pink-50/90 text-pink-950",
      points: [
        "Color-coded Bento grid with every key formula, law & definition",
        "High-DPI printable A4 poster + crisp phone-ready PNG",
        "Built for fast morning-of-exam scanning",
      ],
    },
    {
      label: "Test Paper",
      icon: FileCheck2,
      badge: "5 TO 100 MARKS · EDUDEL / CBSE PATTERN",
      headline: "Hardest Board-Level Papers & Keys",
      pillClass: "bg-emerald-600 text-white shadow-xs",
      cardClass: "border-emerald-200 bg-emerald-50/90 text-emerald-950",
      points: [
        "Multi-statement competency MCQs, Assertion-Reason traps & Case Studies",
        "Custom 5–100 marks strictly grounded in your uploaded chapter or syllabus",
        "Separate step-by-step Teacher Answer Key + school/institute branding",
      ],
    },
    {
      label: "Assignments",
      icon: ClipboardCheck,
      badge: "COLLEGE STUDENT ASSIGNMENT SOLVER",
      headline: "Concise Point-Wise Solutions + Derivations",
      pillClass: "bg-indigo-600 text-white shadow-xs",
      cardClass: "border-indigo-200 bg-indigo-50/90 text-indigo-950",
      points: [
        "Upload assignment PDFs or paste questions for exact answers",
        "Concise point-wise coverage meeting every rubric requirement",
        "Full step-by-step derivations & verified final numerical values",
      ],
    },
  ];

  const activeShowcase = outputShowcase[activeOutputIdx];

  // Smooth kinetic typography motion (left->right, right->left, up->down) with zero left-edge clipping
  const heroLine1X = Math.round(Math.min(72, scrollP * 120));
  const heroLine2X = Math.round(Math.max(0, 32 - scrollP * 140));
  const heroLine3Y = Math.round(Math.min(22, scrollP * 38));
  const formatsHeadingX = Math.round(Math.max(0, Math.min(46, scrollP * 110)));
  const editorialHeadingY = Math.round((0.58 - scrollP) * 24);
  const rolesHeadingX = Math.round(Math.max(0, Math.min(36, (scrollP - 0.65) * 90)));

  const marqueeItemsA = [
    "ZERO-TO-HERO HINGLISH NOTES",
    "WORKING C++ & PYTHON CODE",
    "HARDEST EDUDEL BOARD PAPERS",
    "SYLLABUS PHOTO OCR",
    "1-CLICK NCERT CHAPTERS",
    "STEP-BY-STEP DERIVATIONS",
  ];
  const marqueeItemsB = [
    "LINE-BY-LINE CODE EXPLANATIONS",
    "16:9 EDITABLE PPTX",
    "VERTICAL A4 CHEAT SHEETS",
    "COLLEGE ASSIGNMENT SOLVER",
    "BASIC → MEDIUM → HARD Q&AS",
    "TEACHER BRANDING STUDIO",
  ];

  return (
    <div className="relative min-h-screen overflow-x-clip bg-[#FCFBF8] text-slate-900">
      {/* Original Topio Intro Splash (Restored Verbatim) */}
      {showIntro && (
        <TopioIntroSplash key={introKey} onComplete={() => setShowIntro(false)} />
      )}

      {/* Continuous Natural Sunlit Study Live Wallpaper + Light Particle Canvas */}
      <StudyCanvasEngine onProgress={setScrollP} />

      {/* Auth Modal */}
      {authModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/45 p-4 backdrop-blur-md">
          <div className="animate-enter-up w-full max-w-md rounded-2xl border border-violet-200/80 bg-white p-6 text-slate-900 shadow-2xl">
            <div className="mb-4 flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-violet-100 bg-violet-50/70 shadow-xs">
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

      {/* Bright Light-Theme Frosted Navbar */}
      <header className="sticky top-0 z-40 border-b border-slate-200/70 bg-white/75 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
          <div className="flex items-center gap-6">
            <Link href="/" className="flex shrink-0 items-center gap-2.5">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src="/topio-logo.png" alt="Topio" className="h-10 w-auto object-contain" />
            </Link>

            <nav className="hidden items-center gap-5 border-l border-slate-200 pl-5 font-mono text-[11px] font-bold tracking-wider text-slate-600 uppercase md:flex">
              <a href="#formats" className="transition hover:text-violet-700">
                Formats
              </a>
              <a href="#features" className="transition hover:text-violet-700">
                Features
              </a>
              <a href="#roles" className="transition hover:text-violet-700">
                Portals
              </a>
            </nav>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={replayIntro}
              className="hidden items-center gap-1.5 rounded-xl border border-violet-200/90 bg-white/90 px-3 py-1.5 text-[11px] font-bold text-violet-700 shadow-xs transition hover:bg-violet-50 sm:inline-flex"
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
                  className="rounded-xl border border-slate-200 bg-white/95 px-3.5 py-2 text-xs font-bold text-slate-700 shadow-xs transition hover:bg-slate-50"
                >
                  Log In
                </button>
                <button
                  type="button"
                  onClick={() => openAuthModal("signup", "student")}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2 text-xs font-extrabold text-white shadow-sm transition hover:bg-slate-800"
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
        {/* ================= 1. LIGHT EDITORIAL KINETIC HERO + AUTH PORTAL ================= */}
        <section className="mx-auto max-w-7xl px-4 pt-9 pb-14 sm:px-6 lg:pt-12 lg:pb-16">
          <div className="grid items-start gap-8 lg:grid-cols-12">
            {/* Hero Left: Moving Kinetic Typography + Interactive Output Preview */}
            <div className="space-y-5 lg:col-span-7">
              <div className="animate-drift-horizontal inline-flex flex-wrap items-center gap-2 rounded-full border border-violet-200/90 bg-white/90 px-3.5 py-1.5 font-mono text-[10px] font-extrabold tracking-[0.14em] text-violet-800 uppercase shadow-xs backdrop-blur-md">
                <span className="h-2 w-2 animate-pulse rounded-full bg-violet-600" />
                <span>CBSE Classes 6–12 · B.Tech &amp; College · Coaching Institutes</span>
              </div>

              {/* Scroll-Scrubbed Moving Split Display Headline (Left->Right, Right->Left, Up->Down) */}
              <div className="py-1">
                <h1 className="space-y-1">
                  <span
                    className="font-display-syne block text-4xl font-extrabold tracking-tight text-slate-950 will-change-transform sm:text-5xl lg:text-6xl"
                    style={{
                      transform: `translate3d(${heroLine1X}px, 0, 0)`,
                      transition: "transform 85ms linear",
                    }}
                  >
                    TURN EVERY PAGE.
                  </span>
                  <span
                    className="font-editorial block text-5xl italic tracking-tight text-violet-700 will-change-transform sm:text-6xl lg:text-[4.25rem]"
                    style={{
                      transform: `translate3d(${heroLine2X}px, 0, 0)`,
                      transition: "transform 85ms linear",
                    }}
                  >
                    Into Pure
                  </span>
                  <span
                    className="font-display-syne block bg-gradient-to-r from-violet-700 via-sky-600 to-emerald-600 bg-clip-text text-4xl font-extrabold tracking-tight text-transparent will-change-transform sm:text-5xl lg:text-6xl"
                    style={{
                      transform: `translate3d(0, ${heroLine3Y}px, 0)`,
                      transition: "transform 85ms linear",
                    }}
                  >
                    EXAM MASTERY.
                  </span>
                </h1>
              </div>

              <p className="max-w-xl rounded-2xl border border-white/90 bg-white/80 px-4 py-3 text-sm font-medium leading-relaxed text-slate-700 shadow-xs backdrop-blur-md">
                Fetch official <strong>NCERT chapters</strong>, upload up to{" "}
                <strong>10 chapter PDFs</strong>, or snap your <strong>syllabus photo</strong>. Get{" "}
                <strong>WhatsApp Hinglish / English Notes</strong> with full working code,{" "}
                <strong>16:9 Exam PPTs</strong>, <strong>A4 Cheat Sheets</strong>,{" "}
                <strong>Hardest Board-Level Papers</strong>, and{" "}
                <strong>College Assignment Solutions</strong>.
              </p>

              <div className="flex flex-wrap items-center gap-3">
                {isAuthenticated ? (
                  <Link
                    href="/studio"
                    className="inline-flex items-center gap-2 rounded-2xl bg-slate-900 px-5 py-3 text-sm font-extrabold text-white shadow-md transition hover:-translate-y-0.5 hover:bg-slate-800"
                  >
                    <span>Open Study Studio</span>
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                ) : (
                  <button
                    type="button"
                    onClick={() => openAuthModal("signup", "student")}
                    className="inline-flex items-center gap-2 rounded-2xl bg-slate-900 px-5 py-3 text-sm font-extrabold text-white shadow-md transition hover:-translate-y-0.5 hover:bg-slate-800"
                  >
                    <span>Open Study Studio</span>
                    <ArrowRight className="h-4 w-4" />
                  </button>
                )}
                <a
                  href="#features"
                  className="inline-flex items-center gap-2 rounded-2xl border border-slate-200 bg-white/90 px-4 py-3 text-sm font-bold text-slate-800 shadow-xs backdrop-blur-md transition hover:bg-white"
                >
                  <span>Explore Features</span>
                </a>
              </div>

              {/* Interactive Light Output Format Previewer */}
              <div className="rounded-2xl border border-white/95 bg-white/88 p-4 shadow-md backdrop-blur-xl">
                <div className="mb-3 flex flex-wrap gap-1.5">
                  {outputShowcase.map((item, idx) => {
                    const Icon = item.icon;
                    return (
                      <button
                        key={item.label}
                        type="button"
                        onClick={() => setActiveOutputIdx(idx)}
                        className={`inline-flex items-center gap-1.5 rounded-xl px-2.5 py-1.5 text-[11px] font-bold transition ${
                          activeOutputIdx === idx
                            ? item.pillClass
                            : "bg-slate-100/90 text-slate-600 hover:bg-slate-200/70"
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
                    <span className="font-mono text-[10px] font-extrabold tracking-wider uppercase">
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

            {/* Hero Right: Crisp Light-Mode Auth Portal */}
            <div className="animate-enter-up lg:col-span-5" style={{ animationDelay: "0.08s" }}>
              <div className="rounded-3xl border border-violet-200/80 bg-white/95 p-5 shadow-2xl backdrop-blur-xl sm:p-6">
                <div className="mb-3 flex items-center justify-between">
                  <div>
                    <span className="font-mono text-[10px] font-bold tracking-wider text-violet-700 uppercase">
                      Student &amp; Teacher Portal
                    </span>
                    <h2 className="text-lg font-extrabold text-slate-950">
                      Sign In or Create Account
                    </h2>
                  </div>
                  <span className="rounded-full bg-violet-100 px-2.5 py-1 text-[10px] font-bold text-violet-800">
                    Required
                  </span>
                </div>

                <AuthEntryForm defaultTab="signup" defaultRole="student" />
              </div>
            </div>
          </div>
        </section>

        {/* ================= DUAL COUNTER-MOVING LIGHT KINETIC MARQUEES ================= */}
        <section
          aria-label="Topio live moving highlights"
          className="relative z-10 my-2 overflow-hidden border-y border-slate-200/80 bg-white/75 py-3 backdrop-blur-md"
        >
          <div className="animate-marquee-left flex items-center gap-8 font-display-syne text-sm font-extrabold tracking-wider text-slate-900 uppercase">
            {[...marqueeItemsA, ...marqueeItemsA].map((item, idx) => (
              <span key={`ma-${idx}`} className="flex items-center gap-8 whitespace-nowrap">
                <span>{item}</span>
                <span className="text-violet-600">✦</span>
              </span>
            ))}
          </div>
          <div className="animate-marquee-right mt-2 flex items-center gap-8 font-editorial text-lg italic tracking-wide text-violet-800">
            {[...marqueeItemsB, ...marqueeItemsB].map((item, idx) => (
              <span key={`mb-${idx}`} className="flex items-center gap-8 whitespace-nowrap">
                <span>{item}</span>
                <span className="text-amber-500 not-italic">◆</span>
              </span>
            ))}
          </div>
        </section>

        {/* ================= 2. 5 STUDIO OUTPUTS STAGGERED 3D GALLERY ================= */}
        <section id="formats" className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:py-20">
          <div className="mb-10 flex flex-wrap items-end justify-between gap-4">
            <div
              className="will-change-transform"
              style={{
                transform: `translate3d(${formatsHeadingX}px, 0, 0)`,
                transition: "transform 90ms linear",
              }}
            >
              <span className="font-mono text-xs font-extrabold tracking-[0.2em] text-violet-700 uppercase">
                02 // One Workspace · Five Artifacts
              </span>
              <h2 className="mt-1.5 flex flex-wrap items-baseline gap-x-3 text-3xl font-extrabold text-slate-950 sm:text-5xl">
                <span className="font-display-syne">FIVE FORMATS.</span>
                <span className="font-editorial italic text-violet-700">Zero Shortcuts.</span>
              </h2>
            </div>

            {isAuthenticated ? (
              <Link
                href="/studio"
                className="inline-flex items-center gap-2 rounded-full border border-violet-200 bg-white/90 px-4 py-2 font-mono text-xs font-extrabold text-violet-800 shadow-xs transition hover:bg-violet-50"
              >
                LAUNCH STUDIO <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            ) : (
              <button
                type="button"
                onClick={() => openAuthModal("signup", "student")}
                className="inline-flex items-center gap-2 rounded-full border border-violet-200 bg-white/90 px-4 py-2 font-mono text-xs font-extrabold text-violet-800 shadow-xs transition hover:bg-violet-50"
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
                desc: "Every syllabus subtopic explained from zero with working C++/Python/Java code, line-by-line walkthroughs, dry runs, KaTeX math, and solved Basic → Hard Q&As.",
                chip: "Zero-to-Hero Depth",
                chipBg: "bg-violet-100 text-violet-800",
                iconBg: "bg-violet-600 text-white",
                border: "border-violet-200/80",
                staggerY: 0,
              },
              {
                icon: Presentation,
                tag: "EDITABLE PPTX",
                title: "16:9 Exam-Writable Slide Decks",
                desc: "Crisp Simple English points with clean indentation, comparison tables, code walkthrough slides, score boosters, and rapid-recall summary cards.",
                chip: "16:9 Widescreen",
                chipBg: "bg-sky-100 text-sky-800",
                iconBg: "bg-sky-600 text-white",
                border: "border-sky-200/80",
                staggerY: 16,
              },
              {
                icon: Smartphone,
                tag: "A4 CHEAT SHEET",
                title: "Full-Page Revision Poster",
                desc: "Packs an entire chapter's formulas, chemical reactions, differences, and key terms edge-to-edge on one printable A4 PDF + phone-ready PNG.",
                chip: "High-DPI Print + Mobile",
                chipBg: "bg-pink-100 text-pink-800",
                iconBg: "bg-pink-600 text-white",
                border: "border-pink-200/80",
                staggerY: -8,
              },
              {
                icon: FileCheck2,
                tag: "QUESTION PAPER",
                title: "5 to 100 Marks Practice & Board Papers",
                desc: "Calibrated from recent 3-year CBSE / Delhi DoE (Edudel) papers with multi-statement MCQs, tricky Assertion-Reason traps, Case Studies & Answer Keys.",
                chip: "Custom Marks + Key",
                chipBg: "bg-emerald-100 text-emerald-800",
                iconBg: "bg-emerald-600 text-white",
                border: "border-emerald-200/80",
                staggerY: 8,
              },
              {
                icon: ClipboardCheck,
                tag: "COLLEGE ASSIGNMENTS",
                title: "Assignment Solutions (Upload & Solve)",
                desc: "Exclusive to College students: drop assignment PDFs or paste questions for concise, point-wise solutions covering every criterion, derivations, and final answers.",
                chip: "Point-Wise + Derivations",
                chipBg: "bg-indigo-100 text-indigo-800",
                iconBg: "bg-indigo-600 text-white",
                border: "border-indigo-200/80",
                staggerY: 22,
              },
              {
                icon: Building2,
                tag: "TEACHER BRANDING",
                title: "Test Series & Coaching Branding Studio",
                desc: "Teachers enter their school or institute name, optional logo, custom test-series banner, and subtle diagonal watermark directly onto generated papers.",
                chip: "Optional Logo Support",
                chipBg: "bg-amber-100 text-amber-800",
                iconBg: "bg-amber-600 text-white",
                border: "border-amber-200/80",
                staggerY: 4,
              },
            ].map((card, i) => {
              const Icon = card.icon;
              const driftX = Math.max(0, Math.round((scrollP - 0.15) * (i % 2 === 0 ? 12 : 24)));
              return (
                <SpatialTiltCard
                  key={card.title}
                  shiftX={driftX}
                  shiftY={card.staggerY}
                  className={`rounded-2xl border ${card.border} bg-white/88 p-5 shadow-lg backdrop-blur-xl hover:bg-white`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className={`inline-flex h-10 w-10 items-center justify-center rounded-xl shadow-xs ${card.iconBg}`}
                    >
                      <Icon className="h-5 w-5" />
                    </span>
                    <span className={`rounded-full px-2.5 py-1 text-[10px] font-bold ${card.chipBg}`}>
                      {card.chip}
                    </span>
                  </div>
                  <div className="mt-4 font-mono text-[10px] font-bold tracking-[0.18em] text-slate-500 uppercase">
                    {card.tag}
                  </div>
                  <h3 className="mt-1 text-base font-extrabold text-slate-950">{card.title}</h3>
                  <p className="mt-2 text-xs leading-relaxed text-slate-600">{card.desc}</p>
                </SpatialTiltCard>
              );
            })}
          </div>
        </section>

        {/* ================= 3. WARM IVORY SCROLLYTELLING SPLIT SHOWCASE ================= */}
        <section
          id="features"
          className="mx-auto my-6 max-w-7xl rounded-3xl border border-[#E6DEC8] bg-[#F5EFE6]/92 px-6 py-14 text-slate-900 shadow-xl backdrop-blur-xl sm:px-10 lg:py-16"
        >
          <div className="grid items-start gap-10 lg:grid-cols-12">
            {/* Left Floating Scroll-Linked Manifesto */}
            <div
              className="space-y-5 lg:sticky lg:top-24 lg:col-span-5 will-change-transform"
              style={{
                transform: `translate3d(0, ${editorialHeadingY}px, 0)`,
                transition: "transform 110ms linear",
              }}
            >
              <span className="font-mono text-xs font-extrabold tracking-[0.22em] text-amber-800 uppercase">
                03 // Architectural Precision
              </span>
              <h2 className="text-3xl font-extrabold leading-tight text-slate-950 sm:text-5xl">
                <span className="font-editorial italic text-violet-800">Every Concept,</span>{" "}
                <span className="font-display-syne block">Built Print-Ready.</span>
              </h2>
              <p className="animate-drift-horizontal text-sm font-medium leading-relaxed text-slate-700">
                Unlike generic summaries that skip formulas or leave blank half-pages, Topio binds
                chapter PDFs, syllabus photo OCR, NCERT figures, working programs, and live board
                rigor into one complete exam engine.
              </p>
              <div className="flex flex-wrap gap-2 pt-1 font-mono text-[11px] font-bold text-slate-700">
                <span className="rounded-full border border-slate-900/15 bg-white/80 px-3 py-1">
                  KaTeX Equations
                </span>
                <span className="rounded-full border border-slate-900/15 bg-white/80 px-3 py-1">
                  Auto-Cropped Diagrams
                </span>
                <span className="rounded-full border border-slate-900/15 bg-white/80 px-3 py-1">
                  Zero Empty Gaps
                </span>
                <span className="rounded-full border border-violet-300 bg-violet-50 px-3 py-1 text-violet-900">
                  24/7 AI Doubt Solver Chat
                </span>
              </div>
            </div>

            {/* Right Rising Staggered Feature Cards */}
            <div className="grid gap-4 sm:grid-cols-2 lg:col-span-7">
              <div className="animate-float-vertical rounded-2xl border border-white bg-white/90 p-5 shadow-md sm:col-span-2">
                <div className="flex items-start gap-3.5">
                  <div className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-violet-100 text-violet-700">
                    <BookOpen className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-base font-extrabold text-slate-950">
                      1-Click NCERT Chapters + Smart Diagram Cropping
                    </h3>
                    <p className="mt-1 text-xs leading-relaxed text-slate-600">
                      Select Classes 6–12 right inside Topio Studio — fetches official NCERT chapters
                      and cleanly crops circuit, ray-optics, and biology diagrams without page noise.
                    </p>
                  </div>
                </div>
              </div>

              <div className="rounded-2xl border border-white bg-white/90 p-5 shadow-md transition duration-300 hover:-translate-y-1">
                <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-sky-100 text-sky-700">
                  <Upload className="h-5 w-5" />
                </div>
                <h3 className="mt-3 text-sm font-extrabold text-slate-950">
                  Chapter PDFs + Syllabus Pic + PYQ Match
                </h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                  Combine chapter PDFs, a syllabus photo, and optional College PYQ PDFs — Topio
                  calibrates theory, code &amp; questions to match your exact exam difficulty.
                </p>
              </div>

              <div className="rounded-2xl border border-white bg-white/90 p-5 shadow-md transition duration-300 hover:-translate-y-1">
                <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-amber-100 text-amber-800">
                  <FileText className="h-5 w-5" />
                </div>
                <h3 className="mt-3 text-sm font-extrabold text-slate-950">
                  Zero-Skip Code &amp; Derivations
                </h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                  Every coding unit includes prerequisite definitions, working code blocks,
                  line-by-line explanations, dry runs, and Basic → Medium → Hard questions.
                </p>
              </div>

              <div className="rounded-2xl border border-white bg-white/90 p-5 shadow-md transition duration-300 hover:-translate-y-1">
                <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-100 text-emerald-700">
                  <Award className="h-5 w-5" />
                </div>
                <h3 className="mt-3 text-sm font-extrabold text-slate-950">
                  Live Edudel / Board Calibration
                </h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                  Pulls real Sections A–E rigor from recent Delhi DoE &amp; CBSE exams: statement
                  MCQs, deceptive Assertion-Reason traps, and Case Studies.
                </p>
              </div>

              <div className="rounded-2xl border border-white bg-white/90 p-5 shadow-md transition duration-300 hover:-translate-y-1">
                <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-rose-100 text-rose-700">
                  <Palette className="h-5 w-5" />
                </div>
                <h3 className="mt-3 text-sm font-extrabold text-slate-950">
                  Institute Watermark &amp; Headers
                </h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                  Teachers brand custom 5–100 mark papers and answer keys with school/coaching
                  titles, logos, and subtle watermarks.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* ================= 4. FOR STUDENTS & FOR TEACHERS PORTALS ================= */}
        <section id="roles" className="mx-auto max-w-7xl px-4 pt-12 pb-20 sm:px-6">
          <div
            className="mb-10 text-center will-change-transform"
            style={{
              transform: `translate3d(${rolesHeadingX}px, 0, 0)`,
              transition: "transform 90ms linear",
            }}
          >
            <span className="font-mono text-xs font-extrabold tracking-[0.22em] text-violet-700 uppercase">
              04 // Choose Your Account
            </span>
            <h2 className="mt-1.5 text-3xl font-extrabold text-slate-950 sm:text-5xl">
              <span className="font-display-syne">STUDENT</span>{" "}
              <span className="font-editorial italic text-violet-700">or</span>{" "}
              <span className="font-display-syne">TEACHER.</span>
            </h2>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            <SpatialTiltCard className="rounded-3xl border border-sky-200/90 bg-white/88 p-6 shadow-xl backdrop-blur-xl">
              <div className="flex items-center justify-between">
                <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-sky-100 text-sky-700">
                  <GraduationCap className="h-5 w-5" />
                </div>
                <span className="rounded-full bg-sky-100 px-3 py-1 text-[11px] font-bold text-sky-800">
                  School 6–12 &amp; College
                </span>
              </div>
              <h3 className="mt-4 font-display-syne text-2xl font-extrabold text-slate-950">
                For Students
              </h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Turn heavy NCERT or engineering chapters into Hinglish/English notes with real
                code, one-page A4 posters, and solved assignments.
              </p>
              <ul className="mt-4 space-y-2 text-xs font-semibold text-slate-700">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-sky-600" />
                  1-Click NCERT chapters OR up to 10 uploaded chapter PDFs + syllabus photo
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-sky-600" />
                  Detailed code explanations, dry runs &amp; Basic → Hard questions
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-sky-600" />
                  College Track: Assignment Solver with point-wise verified derivations
                </li>
              </ul>
              <button
                type="button"
                onClick={() => openAuthModal("signup", "student")}
                className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-sky-600 py-3 text-xs font-extrabold text-white shadow-sm transition hover:bg-sky-700"
              >
                Start as Student <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </SpatialTiltCard>

            <SpatialTiltCard className="rounded-3xl border border-violet-200/90 bg-white/88 p-6 shadow-xl backdrop-blur-xl">
              <div className="flex items-center justify-between">
                <div className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-violet-100 text-violet-700">
                  <School className="h-5 w-5" />
                </div>
                <span className="rounded-full bg-violet-100 px-3 py-1 text-[11px] font-bold text-violet-800">
                  Schools &amp; Coaching Centers
                </span>
              </div>
              <h3 className="mt-4 font-display-syne text-2xl font-extrabold text-slate-950">
                For Teachers
              </h3>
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
                className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-violet-600 py-3 text-xs font-extrabold text-white shadow-sm transition hover:bg-violet-700"
              >
                Start as Teacher <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </SpatialTiltCard>
          </div>
        </section>
      </main>

      {/* Crisp Light Footer */}
      <footer className="relative z-10 border-t border-slate-200/80 bg-white/85 py-6 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 text-xs text-slate-600 sm:px-6">
          <div className="flex items-center gap-2.5 font-bold text-slate-800">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/topio-logo.png" alt="Topio" className="h-7 w-auto object-contain" />
            <span>· Exam-Ready Study &amp; Teaching Studio</span>
          </div>
          <div className="flex flex-wrap items-center gap-4 font-semibold">
            {isAuthenticated ? (
              <>
                <Link href="/studio" className="hover:text-violet-700">
                  Generate Studio
                </Link>
                <Link href="/history" className="hover:text-violet-700">
                  My History
                </Link>
              </>
            ) : (
              <button
                type="button"
                onClick={() => openAuthModal("signin", "student")}
                className="hover:text-violet-700"
              >
                Generate Studio
              </button>
            )}
            <Link href="/library" className="hover:text-violet-700">
              Notes Vault
            </Link>
            {accountRole === "teacher" && (
              <Link href="/branding" className="inline-flex items-center gap-1 hover:text-violet-700">
                <Building2 className="h-3.5 w-3.5" />
                Branding
              </Link>
            )}
            <Link href="/upgrade" className="hover:text-amber-700">
              Pricing &amp; Passes
            </Link>
            <Link href="/about" className="hover:text-slate-900">
              About
            </Link>
            <Link href="/privacy" className="hover:text-slate-900">
              Privacy
            </Link>
            <Link href="/terms" className="hover:text-slate-900">
              Terms
            </Link>
            <Link href="/contact" className="hover:text-slate-900">
              Contact
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

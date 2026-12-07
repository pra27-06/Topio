"use client";

import { useEffect, useState } from "react";

interface TopioIntroSplashProps {
  onComplete: () => void;
}

const GRID_COLS = 8;
const GRID_ROWS = 5;
const TOTAL_TILES = GRID_COLS * GRID_ROWS;

/**
 * Awwwards-grade Pixel-Mosaic Curtain Intro (zero cartoons or emojis):
 * Opens with kinetic typography sliding from opposite edges over an obsidian void,
 * then dissolves smoothly via a deterministic diagonal pixel-tile mosaic into the live study scene.
 */
export function TopioIntroSplash({ onComplete }: TopioIntroSplashProps) {
  const [phase, setPhase] = useState<"enter" | "hold" | "dissolve">("enter");

  useEffect(() => {
    const t1 = window.setTimeout(() => setPhase("hold"), 80);
    const t2 = window.setTimeout(() => setPhase("dissolve"), 1350);
    const t3 = window.setTimeout(() => onComplete(), 2250);
    return () => {
      window.clearTimeout(t1);
      window.clearTimeout(t2);
      window.clearTimeout(t3);
    };
  }, [onComplete]);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center overflow-hidden"
      aria-label="Topio opening sequence"
    >
      {/* Diagonal Pixel-Mosaic Curtain Grid (Reel 1 aesthetic) */}
      <div
        className="pointer-events-none absolute inset-0 grid"
        style={{
          gridTemplateColumns: `repeat(${GRID_COLS}, minmax(0, 1fr))`,
          gridTemplateRows: `repeat(${GRID_ROWS}, minmax(0, 1fr))`,
        }}
      >
        {Array.from({ length: TOTAL_TILES }, (_, i) => {
          const row = Math.floor(i / GRID_COLS);
          const col = i % GRID_COLS;
          const delayMs = (row + col) * 42;
          return (
            <div
              key={i}
              className="border border-emerald-400/5 bg-[#050711] transition-all duration-500 ease-out"
              style={{
                transitionDelay: phase === "dissolve" ? `${delayMs}ms` : "0ms",
                opacity: phase === "dissolve" ? 0 : 1,
                transform: phase === "dissolve" ? "scale(0.86)" : "scale(1)",
              }}
            />
          );
        })}
      </div>

      {/* Volumetric Radial Center Aura */}
      <div
        className="pointer-events-none absolute h-[34rem] w-[34rem] rounded-full blur-3xl transition-opacity duration-700"
        style={{
          opacity: phase === "dissolve" ? 0 : 0.75,
          background:
            "radial-gradient(circle, rgba(16,185,129,0.22) 0%, rgba(124,58,237,0.24) 45%, rgba(245,158,11,0.08) 75%, transparent 100%)",
        }}
      />

      {/* Kinetic Center Lockup */}
      <div
        className="relative z-10 flex flex-col items-center px-6 text-center transition-all duration-700"
        style={{
          opacity: phase === "dissolve" ? 0 : 1,
          transform: phase === "dissolve" ? "translateY(-18px) scale(0.97)" : "translateY(0) scale(1)",
        }}
      >
        <div
          className="mb-3 font-mono text-[10px] font-semibold uppercase tracking-[0.38em] text-emerald-300/90 transition-all duration-700"
          style={{
            opacity: phase === "enter" ? 0 : 1,
            transform: phase === "enter" ? "translateX(-28px)" : "translateX(0)",
          }}
        >
          AI-Powered Exam Architecture
        </div>

        <div className="flex flex-wrap items-baseline justify-center gap-x-4 gap-y-1">
          <span
            className="font-display-syne text-4xl font-extrabold tracking-tight text-white transition-all duration-700 sm:text-6xl"
            style={{
              opacity: phase === "enter" ? 0 : 1,
              transform: phase === "enter" ? "translateX(-48px)" : "translateX(0)",
            }}
          >
            STUDY.
          </span>
          <span
            className="font-editorial text-5xl italic tracking-tight text-amber-200 transition-all duration-700 sm:text-7xl"
            style={{
              opacity: phase === "enter" ? 0 : 1,
              transform: phase === "enter" ? "translateX(48px)" : "translateX(0)",
            }}
          >
            Reimagined.
          </span>
        </div>

        <div
          className="mt-5 flex items-center gap-3 transition-all duration-700"
          style={{
            opacity: phase === "enter" ? 0 : 1,
            transform: phase === "enter" ? "translateY(22px)" : "translateY(0)",
          }}
        >
          <span className="h-px w-10 bg-gradient-to-r from-transparent to-emerald-400" />
          <span className="font-mono text-xs font-bold tracking-[0.28em] text-slate-200">
            TOPIO STUDIO
          </span>
          <span className="h-px w-10 bg-gradient-to-l from-transparent to-violet-400" />
        </div>

        {/* Hairline Loading Progress */}
        <div className="mt-6 h-[2px] w-44 overflow-hidden rounded-full bg-white/10">
          <div
            className="h-full bg-gradient-to-r from-emerald-400 via-amber-300 to-violet-400 transition-all duration-1000 ease-out"
            style={{ width: phase === "enter" ? "8%" : "100%" }}
          />
        </div>
      </div>

      {/* Subtle Skip Control */}
      <button
        type="button"
        onClick={onComplete}
        className="absolute right-5 bottom-5 z-20 rounded-full border border-white/20 bg-white/10 px-4 py-1.5 font-mono text-[11px] font-semibold tracking-wider text-white/85 backdrop-blur-md transition hover:border-white/40 hover:bg-white/20"
      >
        SKIP INTRO →
      </button>
    </div>
  );
}

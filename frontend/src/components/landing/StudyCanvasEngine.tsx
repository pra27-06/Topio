"use client";

import { useEffect, useRef, useState } from "react";

interface StudyCanvasEngineProps {
  onProgress?: (progress: number) => void;
}

interface FloatingMote {
  x: number;
  y: number;
  vx: number;
  vy: number;
  size: number;
  rot: number;
  vRot: number;
  alpha: number;
  isPetal: boolean;
  phase: number;
}

/**
 * Mature Teen & College-Friendly Live Wallpaper + Corner Scroll-to-Study Companion:
 * - Clean sunlit window pastel wallpaper (zero chemistry/formula/card doodles)
 * - Soft drifting sakura petals & warm golden sunbeams
 * - Student companion anchored cleanly at the bottom-left corner:
 *   holds closed Topio notebook at top -> opens notebook & actively writes/studies as user scrolls down
 */
export function StudyCanvasEngine({ onProgress }: StudyCanvasEngineProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const mouseRef = useRef({ x: 0, y: 0 });
  const onProgressRef = useRef(onProgress);
  onProgressRef.current = onProgress;

  const [scrollP, setScrollP] = useState(0);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let width = window.innerWidth;
    let height = window.innerHeight;

    function updateSize() {
      if (!canvas || !ctx) return;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function handleScroll() {
      const docEl = document.documentElement;
      const maxScroll = Math.max(1, docEl.scrollHeight - window.innerHeight);
      const progress = Math.min(1, Math.max(0, window.scrollY / maxScroll));
      setScrollP(progress);
      onProgressRef.current?.(progress);
    }

    function handleMouseMove(e: MouseEvent) {
      mouseRef.current.x = (e.clientX / Math.max(1, window.innerWidth) - 0.5) * 2;
      mouseRef.current.y = (e.clientY / Math.max(1, window.innerHeight) - 0.5) * 2;
    }

    updateSize();
    handleScroll();
    window.addEventListener("resize", updateSize);
    window.addEventListener("scroll", handleScroll, { passive: true });
    window.addEventListener("mousemove", handleMouseMove, { passive: true });

    const particles: FloatingMote[] = Array.from({ length: 24 }, (_, idx) => ({
      x: Math.random() * width,
      y: Math.random() * height,
      vx: -0.25 - Math.random() * 0.3,
      vy: 0.2 + Math.random() * 0.3,
      size: idx % 3 === 0 ? 5 + Math.random() * 4 : 2 + Math.random() * 2.2,
      rot: Math.random() * Math.PI * 2,
      vRot: (Math.random() - 0.5) * 0.018,
      alpha: 0.3 + Math.random() * 0.4,
      isPetal: idx % 3 === 0,
      phase: Math.random() * Math.PI * 2,
    }));

    let rafId = 0;
    const start = performance.now();

    function frame(now: number) {
      if (!ctx) return;
      const t = (now - start) * 0.001;
      ctx.clearRect(0, 0, width, height);

      for (const p of particles) {
        p.x += p.vx + Math.sin(t * 0.9 + p.phase) * 0.16 + mouseRef.current.x * 0.12;
        p.y += p.vy;
        p.rot += p.vRot;

        if (p.y > height + 20 || p.x < -30) {
          p.x = width * (0.3 + Math.random() * 0.75);
          p.y = -15 - Math.random() * 35;
        }

        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.rot);
        if (p.isPetal) {
          ctx.fillStyle = `rgba(244, 114, 182, ${p.alpha * 0.45})`;
          ctx.beginPath();
          ctx.ellipse(0, 0, p.size, p.size * 0.55, 0, 0, Math.PI * 2);
          ctx.fill();
        } else {
          const pulse = 0.6 + 0.4 * Math.sin(t * 2.1 + p.phase);
          ctx.fillStyle = `rgba(251, 191, 36, ${p.alpha * pulse})`;
          ctx.beginPath();
          ctx.arc(0, 0, p.size, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();
      }

      rafId = window.requestAnimationFrame(frame);
    }

    rafId = window.requestAnimationFrame(frame);

    return () => {
      window.cancelAnimationFrame(rafId);
      window.removeEventListener("resize", updateSize);
      window.removeEventListener("scroll", handleScroll);
      window.removeEventListener("mousemove", handleMouseMove);
    };
  }, []);

  const isStudying = scrollP >= 0.08;
  const studyIntensity = Math.min(1, Math.max(0, (scrollP - 0.08) / 0.55));
  const statusLabel =
    scrollP < 0.08
      ? "Ready · Scroll to study ↓"
      : scrollP < 0.5
        ? "Notebook open · Taking notes..."
        : scrollP < 0.85
          ? "Building formulas & Q&As..."
          : "Exam-Ready! ✨";

  return (
    <div
      className="pointer-events-none fixed inset-0 z-0 overflow-hidden bg-[#f8f5ff]"
      aria-hidden="true"
    >
      {/* 1. Clean Sunlit Pastel Study Window Wallpaper */}
      <img
        src="/topio-study-wallpaper.jpg"
        alt=""
        className="animate-wallpaper-breathe h-full w-full object-cover object-right opacity-88 select-none"
      />

      {/* Soft Glassy Wash so foreground feature cards & text always read crisply */}
      <div
        className="absolute inset-0"
        style={{
          background:
            "linear-gradient(110deg, rgba(251,249,255,0.78) 0%, rgba(248,244,255,0.52) 52%, rgba(255,248,252,0.24) 100%)",
        }}
      />

      {/* 2. Drifting Sun-Motes & Petals */}
      <canvas ref={canvasRef} className="absolute inset-0" />

      {/* 3. Corner Student Companion — sits neatly in bottom-left corner, opens notebook on scroll */}
      <div className="pointer-events-auto fixed bottom-3 left-3 z-30 hidden sm:block lg:bottom-5 lg:left-5">
        <div className="group relative flex flex-col items-center">
          {/* Warm desk-lamp halo intensifies as studying begins */}
          <div
            className="pointer-events-none absolute -top-4 h-36 w-36 rounded-full blur-2xl transition-all duration-700"
            style={{
              background: isStudying
                ? "radial-gradient(circle, rgba(251,191,36,0.28) 0%, rgba(139,92,246,0.18) 60%, transparent 100%)"
                : "radial-gradient(circle, rgba(139,92,246,0.16) 0%, transparent 75%)",
            }}
          />

          {/* Compact Corner Glass Pod */}
          <div className="relative flex flex-col items-center rounded-2xl border border-white/90 bg-white/82 px-3 pt-2.5 pb-2 shadow-[0_12px_32px_rgba(109,40,217,0.12)] backdrop-blur-md transition-all duration-500">
            {/* Teen & College-Friendly Student Artwork wearing Topio Hoodie */}
            <div className="relative flex h-32 w-32 items-end justify-center overflow-hidden lg:h-36 lg:w-36">
              <img
                src="/topio-girl-topio-hoodie.png"
                alt="Topio study companion"
                className={`h-full w-auto object-contain transition-all duration-700 select-none ${
                  isStudying
                    ? "-translate-y-2 scale-95 rotate-[-1deg]"
                    : "animate-girl-lively scale-100"
                }`}
              />

              {/* Animated Open Study Notebook + Gliding Pen rises at bottom desk edge as you scroll */}
              <div
                className={`absolute right-0 bottom-0 left-0 flex justify-center transition-all duration-700 ${
                  isStudying
                    ? "translate-y-0 scale-100 opacity-100"
                    : "pointer-events-none translate-y-6 scale-75 opacity-0"
                }`}
              >
                <svg
                  viewBox="0 0 120 42"
                  className="h-9 w-28 drop-shadow-[0_4px_10px_rgba(91,33,182,0.18)]"
                >
                  {/* Warm desk trim */}
                  <rect x="4" y="38" width="112" height="7" rx="3.5" fill="#EDE9FE" stroke="#A78BFA" strokeWidth="1" />
                  {/* Open Notebook Back Cover */}
                  <path d="M16 14 L59 17 L60 40 L14 37 Z" fill="#C4B5FD" stroke="#6D28D9" strokeWidth="1.4" />
                  <path d="M104 14 L61 17 L60 40 L106 37 Z" fill="#C4B5FD" stroke="#6D28D9" strokeWidth="1.4" />
                  {/* Open Notebook Pages */}
                  <path d="M18 11 L59 15 L59 37 L17 34 Z" fill="#FFFFFF" stroke="#7C3AED" strokeWidth="1.2" />
                  <path d="M102 11 L61 15 L61 37 L103 34 Z" fill="#FFFFFF" stroke="#7C3AED" strokeWidth="1.2" />
                  {/* Animated written note lines progressive with scroll */}
                  <line x1="23" y1="18" x2={23 + Math.round(28 * Math.min(1, studyIntensity * 1.6 + 0.25))} y2="20" stroke="#7C3AED" strokeWidth="1.6" strokeLinecap="round" />
                  <line x1="23" y1="24" x2={23 + Math.round(26 * Math.min(1, studyIntensity * 1.4 + 0.15))} y2="26" stroke="#64748B" strokeWidth="1.4" strokeLinecap="round" />
                  <line x1="23" y1="30" x2={23 + Math.round(22 * studyIntensity)} y2="31.5" stroke="#0EA5E9" strokeWidth="1.4" strokeLinecap="round" />

                  <line x1="66" y1="20" x2={66 + Math.round(28 * Math.min(1, studyIntensity * 1.3 + 0.2))} y2="18.5" stroke="#EC4899" strokeWidth="1.5" strokeLinecap="round" />
                  <line x1="66" y1="26" x2={66 + Math.round(26 * studyIntensity)} y2="24.5" stroke="#475569" strokeWidth="1.4" strokeLinecap="round" />
                  {/* Moving Pen while studying */}
                  <g className="animate-pen-write" style={{ transformOrigin: "82px 20px" }}>
                    <rect x="78" y="4" width="5" height="20" rx="2" fill="#7C3AED" stroke="#3B0764" strokeWidth="1" />
                    <polygon points="78,24 83,24 80.5,29" fill="#FBBF24" />
                  </g>
                </svg>
              </div>
            </div>

            {/* Study Progress Chip */}
            <div className="mt-1 flex items-center gap-1.5 rounded-full bg-violet-50/95 px-2.5 py-0.5 text-[10px] font-bold text-violet-800 ring-1 ring-violet-200/80">
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  isStudying ? "animate-pulse bg-emerald-500" : "bg-violet-500"
                }`}
              />
              <span>{statusLabel}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

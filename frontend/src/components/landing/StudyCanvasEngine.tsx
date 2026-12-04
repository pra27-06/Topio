"use client";

import { useEffect, useRef, useState } from "react";

interface StudyCanvasEngineProps {
  onProgress?: (progress: number) => void;
}

interface PetalParticle {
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
 * Clean Pastel Anime Study-Girl Live Wallpaper:
 * - Zero formula cards, zero chemistry doodles, zero notebook grids
 * - Dreamy sunlit window backdrop with gently drifting sakura petals & golden motes
 * - Cute chibi girl mascot who greets you first and transitions smoothly into studying
 */
export function StudyCanvasEngine({ onProgress }: StudyCanvasEngineProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const mouseRef = useRef({ x: 0, y: 0 });
  const onProgressRef = useRef(onProgress);
  onProgressRef.current = onProgress;

  const [isStudying, setIsStudying] = useState(false);

  useEffect(() => {
    // Let the girl point & greet for 2.6s, then smoothly settle into studying her notebook
    const timer = window.setTimeout(() => {
      setIsStudying(true);
    }, 2600);
    return () => window.clearTimeout(timer);
  }, []);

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

    const particles: PetalParticle[] = Array.from({ length: 28 }, (_, idx) => ({
      x: Math.random() * width,
      y: Math.random() * height,
      vx: -0.28 - Math.random() * 0.35,
      vy: 0.22 + Math.random() * 0.36,
      size: idx % 3 === 0 ? 5.5 + Math.random() * 4.5 : 2.2 + Math.random() * 2.5,
      rot: Math.random() * Math.PI * 2,
      vRot: (Math.random() - 0.5) * 0.02,
      alpha: 0.35 + Math.random() * 0.45,
      isPetal: idx % 3 === 0,
      phase: Math.random() * Math.PI * 2,
    }));

    let rafId = 0;
    const start = performance.now();

    function frame(now: number) {
      if (!ctx) return;
      const t = (now - start) * 0.001;
      ctx.clearRect(0, 0, width, height);

      // Gentle drifting sun-motes & pastel sakura petals
      for (const p of particles) {
        p.x += p.vx + Math.sin(t * 0.9 + p.phase) * 0.18 + mouseRef.current.x * 0.15;
        p.y += p.vy;
        p.rot += p.vRot;

        if (p.y > height + 20 || p.x < -30) {
          p.x = width * (0.35 + Math.random() * 0.72);
          p.y = -15 - Math.random() * 40;
        }

        ctx.save();
        ctx.translate(p.x, p.y);
        ctx.rotate(p.rot);
        if (p.isPetal) {
          ctx.fillStyle = `rgba(244, 114, 182, ${p.alpha * 0.55})`;
          ctx.beginPath();
          ctx.ellipse(0, 0, p.size, p.size * 0.55, 0, 0, Math.PI * 2);
          ctx.fill();
        } else {
          const pulse = 0.6 + 0.4 * Math.sin(t * 2.2 + p.phase);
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

  return (
    <div
      className="pointer-events-none fixed inset-0 z-0 overflow-hidden bg-[#f9f5ff]"
      aria-hidden="true"
    >
      {/* 1. Dreamy Sunlit Pastel Study Window Backdrop */}
      <img
        src="/topio-study-wallpaper.jpg"
        alt=""
        className="animate-wallpaper-breathe h-full w-full object-cover object-right opacity-90 select-none"
      />

      {/* Soft Pastel Left-Side Wash for Crisp Text Readability */}
      <div
        className="absolute inset-0"
        style={{
          background:
            "linear-gradient(105deg, rgba(252,249,255,0.72) 0%, rgba(250,245,255,0.42) 48%, rgba(255,248,252,0.18) 100%)",
        }}
      />

      {/* 2. Drifting Sunbeams & Sakura Petals Live Canvas */}
      <canvas ref={canvasRef} className="absolute inset-0" />

      {/* 3. Animated Chibi Study Girl Companion in Open Foreground Space */}
      <div className="pointer-events-auto absolute bottom-16 right-4 z-10 sm:bottom-16 sm:right-10 lg:right-auto lg:bottom-16 lg:left-[22%]">
        <button
          type="button"
          onClick={() => setIsStudying((prev) => !prev)}
          title={isStudying ? "Click to wave!" : "Click to start studying!"}
          className="group relative flex cursor-pointer items-end justify-center focus:outline-none"
        >
          {/* Cozy pastel floor aura */}
          <div className="absolute -bottom-2 h-8 w-44 rounded-full bg-violet-300/30 blur-xl transition-all duration-700 group-hover:bg-pink-300/40 sm:w-56" />

          {/* Floating twinkle sparkles around her */}
          <span className="animate-sparkle-twinkle absolute -top-3 left-2 text-lg text-amber-400 select-none sm:text-xl">
            ✦
          </span>
          <span
            className="animate-sparkle-twinkle absolute top-8 -right-3 text-sm text-pink-400 select-none sm:text-base"
            style={{ animationDelay: "0.9s" }}
          >
            ✧
          </span>

          {/* Greeting/Pointing Pose -> fades smoothly out as she starts studying */}
          <img
            src="/topio-girl-wave.png"
            alt="Topio animated study girl greeting"
            className={`animate-girl-lively h-40 w-auto object-contain drop-shadow-[0_12px_20px_rgba(124,58,237,0.14)] transition-all duration-700 select-none sm:h-52 lg:h-60 ${
              isStudying ? "pointer-events-none scale-90 opacity-0" : "scale-100 opacity-100"
            }`}
          />

          {/* Cozy Studying Pose (open notebook + pen) -> fades smoothly in */}
          <img
            src="/topio-girl-study.png"
            alt="Topio animated girl studying with notebook"
            className={`animate-girl-study absolute bottom-0 h-44 w-auto object-contain drop-shadow-[0_14px_24px_rgba(124,58,237,0.16)] transition-all duration-700 select-none sm:h-56 lg:h-64 ${
              isStudying ? "scale-100 opacity-100" : "pointer-events-none scale-95 opacity-0"
            }`}
          />
        </button>
      </div>
    </div>
  );
}

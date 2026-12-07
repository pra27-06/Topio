"use client";

import { useEffect, useRef, useState } from "react";

interface StudyCanvasEngineProps {
  onProgress?: (progress: number) => void;
}

interface DepthParticle {
  x: number;
  y: number;
  z: number;
  vx: number;
  vy: number;
  vz: number;
  radius: number;
  hue: "amber" | "emerald" | "violet" | "cyan";
  phase: number;
}

/**
 * Continuous 3D Spatial Live Study Background (Mixture of Reels 1, 2 & 3):
 * - Scene 1 (scroll 0 -> 0.55): Editorial dark-studio photograph of a student naturally
 *   opening her hardcover book under warm golden desk light (`/study-hero-natural.jpg`)
 * - Scene 2 (scroll 0.35 -> 1.0): Overhead dark veined black marble study desk with
 *   open ivory book & laptop bathed in violet-amber light (`/study-scroll-openbook.jpg`)
 * - Live 3D depth-projected particle nebula + volumetric radial glows reacting smoothly to
 *   pointer parallax and scroll depth
 * - Minimal HUD spatial scroll telemetry pill in bottom-left corner
 */
export function StudyCanvasEngine({ onProgress }: StudyCanvasEngineProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const heroLayerRef = useRef<HTMLDivElement | null>(null);
  const deskLayerRef = useRef<HTMLDivElement | null>(null);
  const mouseTargetRef = useRef({ x: 0, y: 0 });
  const mouseSmoothRef = useRef({ x: 0, y: 0 });
  const scrollTargetRef = useRef(0);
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
      scrollTargetRef.current = progress;
      setScrollP(progress);
      onProgressRef.current?.(progress);
    }

    function handleMouseMove(e: MouseEvent) {
      mouseTargetRef.current.x = (e.clientX / Math.max(1, window.innerWidth) - 0.5) * 2;
      mouseTargetRef.current.y = (e.clientY / Math.max(1, window.innerHeight) - 0.5) * 2;
    }

    updateSize();
    handleScroll();
    window.addEventListener("resize", updateSize);
    window.addEventListener("scroll", handleScroll, { passive: true });
    window.addEventListener("mousemove", handleMouseMove, { passive: true });

    const hues: DepthParticle["hue"][] = ["amber", "emerald", "violet", "cyan"];
    const particles: DepthParticle[] = Array.from({ length: 68 }, (_, idx) => ({
      x: (Math.random() - 0.5) * 2.2,
      y: (Math.random() - 0.5) * 2.2,
      z: 0.15 + Math.random() * 1.15,
      vx: (Math.random() - 0.5) * 0.0007,
      vy: -0.0005 - Math.random() * 0.0009, // Gentle warm upward convection
      vz: (Math.random() - 0.5) * 0.0006,
      radius: 1.1 + Math.random() * 2.4,
      hue: hues[idx % hues.length],
      phase: Math.random() * Math.PI * 2,
    }));

    let rafId = 0;
    const start = performance.now();

    function frame(now: number) {
      if (!ctx) return;
      const t = (now - start) * 0.001;
      const sp = scrollTargetRef.current;

      // Smooth pointer damping for spatial 3D camera feel
      mouseSmoothRef.current.x += (mouseTargetRef.current.x - mouseSmoothRef.current.x) * 0.055;
      mouseSmoothRef.current.y += (mouseTargetRef.current.y - mouseSmoothRef.current.y) * 0.055;
      const mx = mouseSmoothRef.current.x;
      const my = mouseSmoothRef.current.y;

      // Apply scroll + pointer camera motion cleanly to natural photography layers
      if (heroLayerRef.current) {
        const heroOpacity = Math.max(0, Math.min(1, 1 - (sp - 0.28) / 0.34));
        const heroScale = 1.03 + sp * 0.16;
        heroLayerRef.current.style.opacity = String(heroOpacity);
        heroLayerRef.current.style.transform = `translate3d(${-mx * 14}px, ${-my * 10 - sp * 28}px, 0) scale(${heroScale})`;
      }
      if (deskLayerRef.current) {
        const deskOpacity = Math.max(0, Math.min(1, (sp - 0.22) / 0.36));
        const deskScale = 1.12 - Math.min(0.08, sp * 0.08);
        deskLayerRef.current.style.opacity = String(deskOpacity);
        deskLayerRef.current.style.transform = `translate3d(${mx * 16}px, ${my * 12 + (1 - sp) * 20}px, 0) scale(${deskScale})`;
      }

      ctx.clearRect(0, 0, width, height);

      // Subtle volumetric orbital light arcs in deep space
      const cx = width * 0.5 + mx * 26;
      const cy = height * 0.48 + my * 18;
      ctx.save();
      ctx.strokeStyle = `rgba(167, 139, 250, ${0.06 + sp * 0.04})`;
      ctx.lineWidth = 1;
      for (let r = 0; r < 3; r++) {
        const rad = Math.min(width, height) * (0.28 + r * 0.14) + Math.sin(t * 0.4 + r) * 12;
        ctx.beginPath();
        ctx.ellipse(
          cx,
          cy,
          rad * 1.25,
          rad * 0.62,
          -0.25 + sp * 0.4 + r * 0.18,
          0,
          Math.PI * 2,
        );
        ctx.stroke();
      }
      ctx.restore();

      // Draw 3D depth-projected glowing motes
      const projected: Array<{ px: number; py: number; z: number; alpha: number }> = [];
      for (const p of particles) {
        p.x += p.vx + Math.sin(t * 0.6 + p.phase) * 0.00025;
        p.y += p.vy - sp * 0.0004;
        p.z += p.vz;

        if (p.y < -1.15) p.y = 1.15;
        if (p.y > 1.15) p.y = -1.15;
        if (p.x < -1.15) p.x = 1.15;
        if (p.x > 1.15) p.x = -1.15;
        if (p.z < 0.18) p.z = 1.25;
        if (p.z > 1.28) p.z = 0.2;

        const invZ = 1 / p.z;
        const px = width * 0.5 + (p.x * width * 0.48 + mx * 45) * invZ * 0.72;
        const py = height * 0.5 + (p.y * height * 0.48 + my * 35) * invZ * 0.72;
        const twinkle = 0.55 + 0.45 * Math.sin(t * 1.9 + p.phase);
        const alpha = Math.min(0.82, 0.24 * invZ * twinkle);
        const r = Math.max(0.8, p.radius * invZ * 0.9);

        let color = `rgba(251, 191, 36, ${alpha})`;
        if (p.hue === "emerald") color = `rgba(52, 211, 153, ${alpha})`;
        else if (p.hue === "violet") color = `rgba(167, 139, 250, ${alpha})`;
        else if (p.hue === "cyan") color = `rgba(56, 189, 248, ${alpha})`;

        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.arc(px, py, r, 0, Math.PI * 2);
        ctx.fill();

        if (r > 2.2) {
          ctx.fillStyle = color.replace(/[\d.]+\)$/, `${(alpha * 0.22).toFixed(3)})`);
          ctx.beginPath();
          ctx.arc(px, py, r * 3.1, 0, Math.PI * 2);
          ctx.fill();
        }
        projected.push({ px, py, z: p.z, alpha });
      }

      // Subtle constellation filaments between nearby foreground particles
      ctx.lineWidth = 0.65;
      for (let i = 0; i < projected.length; i++) {
        const a = projected[i];
        if (a.z > 0.75) continue;
        for (let j = i + 1; j < projected.length; j++) {
          const b = projected[j];
          if (b.z > 0.75) continue;
          const dx = a.px - b.px;
          const dy = a.py - b.py;
          const distSq = dx * dx + dy * dy;
          if (distSq < 15500) {
            const lineAlpha = (1 - distSq / 15500) * 0.14;
            ctx.strokeStyle = `rgba(196, 181, 253, ${lineAlpha.toFixed(3)})`;
            ctx.beginPath();
            ctx.moveTo(a.px, a.py);
            ctx.lineTo(b.px, b.py);
            ctx.stroke();
          }
        }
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

  const stageLabel =
    scrollP < 0.24
      ? "01 // ATMOSPHERE"
      : scrollP < 0.56
        ? "02 // KINETIC FORMATS"
        : scrollP < 0.84
          ? "03 // ARCHITECTURE"
          : "04 // PORTAL";

  const pctText = `${String(Math.round(scrollP * 100)).padStart(2, "0")}%`;

  return (
    <>
      <div
        className="pointer-events-none fixed inset-0 z-0 overflow-hidden bg-[#050711]"
        aria-hidden="true"
      >
        {/* Scene 1: Natural Student Opening Hardcover Book under Warm Desk Light */}
        <div
          ref={heroLayerRef}
          className="absolute inset-0 will-change-transform"
          style={{ transition: "opacity 120ms linear" }}
        >
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/study-hero-natural.jpg"
            alt=""
            className="animate-cinema-zoom h-full w-full object-cover object-center opacity-70 select-none"
          />
        </div>

        {/* Scene 2: Veined Black Marble Desk + Glowing Open Book (Scroll Reveal) */}
        <div
          ref={deskLayerRef}
          className="absolute inset-0 opacity-0 will-change-transform"
          style={{ transition: "opacity 120ms linear" }}
        >
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/study-scroll-openbook.jpg"
            alt=""
            className="h-full w-full object-cover object-center opacity-75 select-none"
          />
        </div>

        {/* Volumetric Emerald + Violet + Obsidian Vignette Overlay for High Text Contrast */}
        <div
          className="absolute inset-0"
          style={{
            background:
              "radial-gradient(circle at 22% 30%, rgba(16,185,129,0.14) 0%, transparent 45%), radial-gradient(circle at 82% 24%, rgba(139,92,246,0.18) 0%, transparent 48%), linear-gradient(120deg, rgba(5,7,17,0.86) 0%, rgba(5,7,17,0.58) 52%, rgba(5,7,17,0.82) 100%)",
          }}
        />

        {/* 3D Depth Particle Universe & Orbital Geometry */}
        <canvas ref={canvasRef} className="absolute inset-0" />
      </div>

      {/* Minimal Awwwards Spatial HUD Scroll Telemetry (Bottom-Left above <main> z-10) */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed bottom-4 left-4 z-30 hidden items-center gap-3 rounded-full border border-white/15 bg-[#070914]/85 px-3.5 py-2 shadow-lg backdrop-blur-xl sm:inline-flex"
      >
        <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-emerald-400" />
        <span className="font-mono text-[10px] font-semibold tracking-[0.18em] text-slate-200">
          {stageLabel}
        </span>
        <span className="h-1 w-14 overflow-hidden rounded-full bg-white/15">
          <span
            className="block h-full rounded-full bg-gradient-to-r from-emerald-400 via-amber-300 to-violet-400 transition-all duration-150"
            style={{ width: `${Math.max(8, Math.round(scrollP * 100))}%` }}
          />
        </span>
        <span className="font-mono text-[10px] font-bold text-amber-200">{pctText}</span>
      </div>
    </>
  );
}

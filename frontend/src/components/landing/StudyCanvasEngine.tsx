"use client";

import { useEffect, useRef, useState } from "react";

interface StudyCanvasEngineProps {
  onProgress?: (progress: number) => void;
}

interface LightDepthMote {
  x: number; // -0.5..0.5 normalized plane
  y: number;
  z: number; // 0.15..1.4 depth
  vx: number;
  vy: number;
  size: number;
  phase: number;
  isPetal: boolean;
  rot: number;
  vRot: number;
  hue: "amber" | "violet" | "sky" | "rose";
}

/**
 * Light-Theme Live Study Atmosphere & 3D Depth Particle Engine:
 * - Scene 1 (Top): High-key sunlit natural study photo (/study-light-hero.jpg) with slow camera breathing
 * - Scene 2 (Scroll): Crossfades smoothly into sunlit travertine open-book desk (/study-light-scroll-desk.jpg)
 * - Soft luminous ivory-frost veil keeps all dark slate ink typography razor sharp
 * - 3D depth-projected golden dust motes, pastel petals, subtle orbital rings, and bottom-left light HUD
 */
export function StudyCanvasEngine({ onProgress }: StudyCanvasEngineProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const heroLayerRef = useRef<HTMLDivElement | null>(null);
  const deskLayerRef = useRef<HTMLDivElement | null>(null);
  const mouseRef = useRef({ x: 0, y: 0, targetX: 0, targetY: 0 });
  const scrollTargetRef = useRef(0);
  const scrollSmoothRef = useRef(0);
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
      mouseRef.current.targetX = (e.clientX / Math.max(1, window.innerWidth) - 0.5) * 2;
      mouseRef.current.targetY = (e.clientY / Math.max(1, window.innerHeight) - 0.5) * 2;
    }

    updateSize();
    handleScroll();
    window.addEventListener("resize", updateSize);
    window.addEventListener("scroll", handleScroll, { passive: true });
    window.addEventListener("mousemove", handleMouseMove, { passive: true });

    const hues: LightDepthMote["hue"][] = ["amber", "violet", "sky", "rose"];
    const motes: LightDepthMote[] = Array.from({ length: 42 }, (_, idx) => ({
      x: (Math.random() - 0.5) * 1.4,
      y: (Math.random() - 0.5) * 1.3,
      z: 0.22 + Math.random() * 1.15,
      vx: (Math.random() - 0.5) * 0.00028,
      vy: 0.00018 + Math.random() * 0.00025,
      size: idx % 4 === 0 ? 4.2 + Math.random() * 3.2 : 1.5 + Math.random() * 2.4,
      phase: Math.random() * Math.PI * 2,
      isPetal: idx % 4 === 0,
      rot: Math.random() * Math.PI * 2,
      vRot: (Math.random() - 0.5) * 0.016,
      hue: hues[idx % hues.length],
    }));

    let rafId = 0;
    const start = performance.now();

    function frame(now: number) {
      if (!ctx) return;
      const t = (now - start) * 0.001;

      mouseRef.current.x += (mouseRef.current.targetX - mouseRef.current.x) * 0.055;
      mouseRef.current.y += (mouseRef.current.targetY - mouseRef.current.y) * 0.055;
      scrollSmoothRef.current += (scrollTargetRef.current - scrollSmoothRef.current) * 0.085;

      const sp = scrollSmoothRef.current;
      const mx = mouseRef.current.x;
      const my = mouseRef.current.y;

      // Crossfade & parallax sunlit photography layers cleanly without any dark moodiness
      if (heroLayerRef.current) {
        const heroOpacity = Math.max(0, 1 - Math.max(0, sp - 0.12) / 0.36);
        const scale = 1.02 + sp * 0.07;
        heroLayerRef.current.style.opacity = heroOpacity.toFixed(3);
        heroLayerRef.current.style.transform = `translate3d(${(-mx * 10).toFixed(1)}px, ${(-my * 7 - sp * 18).toFixed(1)}px, 0) scale(${scale.toFixed(3)})`;
      }
      if (deskLayerRef.current) {
        const deskOpacity = Math.min(1, Math.max(0, (sp - 0.16) / 0.34));
        const scale = 1.08 - sp * 0.05;
        deskLayerRef.current.style.opacity = deskOpacity.toFixed(3);
        deskLayerRef.current.style.transform = `translate3d(${(-mx * 8).toFixed(1)}px, ${(-my * 6 + (1 - sp) * 14).toFixed(1)}px, 0) scale(${scale.toFixed(3)})`;
      }

      ctx.clearRect(0, 0, width, height);

      // Soft morning orbital rings that rotate with scroll progression
      ctx.save();
      ctx.translate(width * 0.72 + mx * 16, height * 0.44 + my * 12);
      ctx.rotate(sp * Math.PI * 0.65 + t * 0.045);
      ctx.strokeStyle = "rgba(124, 58, 237, 0.11)";
      ctx.lineWidth = 1.1;
      ctx.beginPath();
      ctx.ellipse(0, 0, Math.min(width, height) * 0.36, Math.min(width, height) * 0.15, 0.25, 0, Math.PI * 2);
      ctx.stroke();

      ctx.rotate(-0.55);
      ctx.strokeStyle = "rgba(217, 119, 6, 0.1)";
      ctx.beginPath();
      ctx.ellipse(0, 0, Math.min(width, height) * 0.28, Math.min(width, height) * 0.11, -0.2, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();

      const projected: { px: number; py: number; z: number }[] = [];
      for (const m of motes) {
        m.x += m.vx + Math.sin(t * 0.4 + m.phase) * 0.00018;
        m.y += m.vy;
        m.rot += m.vRot;

        if (m.y > 0.68) m.y = -0.68;
        if (m.x > 0.72) m.x = -0.72;
        if (m.x < -0.72) m.x = 0.72;

        const parallaxX = (m.x - mx * 0.05 * (1.4 - m.z)) / m.z;
        const parallaxY = (m.y - my * 0.04 * (1.4 - m.z) + (sp - 0.5) * 0.1) / m.z;
        const px = width * 0.5 + parallaxX * width * 0.62;
        const py = height * 0.5 + parallaxY * height * 0.62;
        if (px < -40 || px > width + 40 || py < -40 || py > height + 40) continue;

        const r = m.size / m.z;
        const alpha = Math.min(0.65, 0.25 + (1 - m.z * 0.55) * 0.35);

        let fill = `rgba(217, 119, 6, ${alpha.toFixed(3)})`;
        if (m.hue === "violet") fill = `rgba(124, 58, 237, ${(alpha * 0.75).toFixed(3)})`;
        else if (m.hue === "sky") fill = `rgba(14, 165, 233, ${(alpha * 0.72).toFixed(3)})`;
        else if (m.hue === "rose") fill = `rgba(244, 114, 182, ${(alpha * 0.75).toFixed(3)})`;

        ctx.save();
        ctx.translate(px, py);
        if (m.isPetal) {
          ctx.rotate(m.rot);
          ctx.fillStyle = fill;
          ctx.beginPath();
          ctx.ellipse(0, 0, r, r * 0.56, 0, 0, Math.PI * 2);
          ctx.fill();
        } else {
          ctx.fillStyle = fill;
          ctx.beginPath();
          ctx.arc(0, 0, r, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();

        projected.push({ px, py, z: m.z });
      }

      // Subtle pastel silk lattice between nearby foreground light motes
      ctx.lineWidth = 0.6;
      for (let i = 0; i < projected.length; i++) {
        const a = projected[i];
        if (a.z > 0.72) continue;
        for (let j = i + 1; j < projected.length; j++) {
          const b = projected[j];
          if (b.z > 0.72) continue;
          const dx = a.px - b.px;
          const dy = a.py - b.py;
          const d2 = dx * dx + dy * dy;
          if (d2 < 14000) {
            const lineAlpha = (1 - d2 / 14000) * 0.1;
            ctx.strokeStyle = `rgba(124, 58, 237, ${lineAlpha.toFixed(3)})`;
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
      ? "01 // OPEN THE BOOK"
      : scrollP < 0.56
        ? "02 // FIVE FORMATS"
        : scrollP < 0.84
          ? "03 // ENGINE DEPTH"
          : "04 // CHOOSE PORTAL";

  const pctText = `${String(Math.round(scrollP * 100)).padStart(2, "0")}%`;

  return (
    <>
      <div
        className="pointer-events-none fixed inset-0 z-0 overflow-hidden bg-[#FCFBF8]"
        aria-hidden="true"
      >
        {/* Scene 1: Sunlit Natural Student Opening Hardcover Book */}
        <div
          ref={heroLayerRef}
          className="absolute inset-0 will-change-transform"
          style={{ transition: "opacity 140ms linear" }}
        >
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/study-light-hero.jpg"
            alt=""
            className="animate-cinema-zoom h-full w-full object-cover object-center opacity-85 select-none"
          />
        </div>

        {/* Scene 2: Sunlit Pale Travertine Desk & Open Ivory Book (Scroll Reveal) */}
        <div
          ref={deskLayerRef}
          className="absolute inset-0 opacity-0 will-change-transform"
          style={{ transition: "opacity 140ms linear" }}
        >
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/study-light-scroll-desk.jpg"
            alt=""
            className="h-full w-full object-cover object-center opacity-85 select-none"
          />
        </div>

        {/* Airy Light-Theme Frost & Morning Sunbeam Veil for Crisp Dark Slate Typography */}
        <div
          className="absolute inset-0"
          style={{
            background:
              "radial-gradient(circle at 18% 22%, rgba(237,233,254,0.65) 0%, transparent 48%), radial-gradient(circle at 82% 76%, rgba(254,243,199,0.55) 0%, transparent 45%), linear-gradient(108deg, rgba(252,251,248,0.92) 0%, rgba(252,251,248,0.72) 50%, rgba(252,251,248,0.56) 100%)",
          }}
        />

        {/* Subtle Moving 3D Sunlit Light Motes & Petals */}
        <canvas ref={canvasRef} className="absolute inset-0" />
      </div>

      {/* Ultra-slim edge scroll indicator visible across all viewports without overlapping cards */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed top-0 right-0 left-0 z-50 h-[3px] bg-transparent"
      >
        <div
          className="h-full bg-gradient-to-r from-violet-600 via-sky-500 to-amber-500 transition-all duration-150"
          style={{ width: `${Math.round(scrollP * 100)}%` }}
        />
      </div>

      {/* Crisp Light-Glass Bottom-Left Scroll Telemetry Pill (2XL+ gutters only so cards never get overlapped) */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed bottom-4 left-4 z-30 hidden items-center gap-3 rounded-full border border-violet-200/90 bg-white/88 px-3.5 py-2 shadow-lg backdrop-blur-xl 2xl:inline-flex"
      >
        <span className="h-2 w-2 animate-pulse rounded-full bg-violet-600" />
        <span className="font-mono text-[10px] font-bold tracking-[0.16em] text-slate-800">
          {stageLabel}
        </span>
        <span className="h-1.5 w-14 overflow-hidden rounded-full bg-slate-200">
          <span
            className="block h-full rounded-full bg-gradient-to-r from-violet-600 via-sky-500 to-amber-500 transition-all duration-150"
            style={{ width: `${Math.max(8, Math.round(scrollP * 100))}%` }}
          />
        </span>
        <span className="font-mono text-[10px] font-extrabold text-violet-700">{pctText}</span>
      </div>
    </>
  );
}

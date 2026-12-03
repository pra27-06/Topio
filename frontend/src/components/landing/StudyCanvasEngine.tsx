"use client";

import { useEffect, useRef } from "react";

interface StudyCanvasEngineProps {
  onProgress?: (progress: number) => void;
}

interface FloatingGlyph {
  x: number;
  y: number;
  z: number;
  text: string;
  color: string;
  speed: number;
  size: number;
}

const STUDY_GLYPHS = [
  "E = mc²",
  "CO₂ → O₂",
  "∫ f(x)dx",
  "H₂SO₄",
  "a² + b² = c²",
  "F = ma",
  "sin²θ + cos²θ = 1",
  "pH = 7",
  "PV = nRT",
  "ATP",
  "π ≈ 3.14",
  "ΔG = ΔH - TΔS",
  "NaOH + HCl",
  "V = IR",
];

const PALETTE = [
  "rgba(124, 58, 237, 0.34)",
  "rgba(14, 165, 233, 0.34)",
  "rgba(236, 72, 153, 0.30)",
  "rgba(79, 70, 229, 0.32)",
];

/**
 * Full-viewport fixed scroll-scrubbed 3D study conduit & STEM constellation engine.
 * Driven smoothly by scroll progress (`0.0 -> 1.0`), syncing `--topio-p` CSS custom prop.
 */
export function StudyCanvasEngine({ onProgress }: StudyCanvasEngineProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const targetProgressRef = useRef(0);
  const currentProgressRef = useRef(0);
  const mouseRef = useRef({ x: 0, y: 0 });
  const onProgressRef = useRef(onProgress);
  onProgressRef.current = onProgress;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const glyphs: FloatingGlyph[] = Array.from({ length: 24 }, (_, idx) => ({
      x: (Math.sin(idx * 17.3) * 0.5 + 0.5) * 2 - 1,
      y: (Math.cos(idx * 11.7) * 0.5 + 0.5) * 2 - 1,
      z: (idx / 24) * 1.4 + 0.15,
      text: STUDY_GLYPHS[idx % STUDY_GLYPHS.length],
      color: PALETTE[idx % PALETTE.length],
      speed: 0.18 + (idx % 5) * 0.05,
      size: 12 + (idx % 4) * 2,
    }));

    function updateSize() {
      if (!canvas || !ctx) return;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = window.innerWidth;
      const h = window.innerHeight;
      canvas.width = Math.floor(w * dpr);
      canvas.height = Math.floor(h * dpr);
      canvas.style.width = `${w}px`;
      canvas.style.height = `${h}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function handleScroll() {
      const docEl = document.documentElement;
      const maxScroll = Math.max(1, docEl.scrollHeight - window.innerHeight);
      const ratio = Math.min(1, Math.max(0, window.scrollY / maxScroll));
      targetProgressRef.current = ratio;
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

    let rafId = 0;
    const startTime = performance.now();

    function drawHexagon(cx: number, cy: number, radius: number, rotation: number, stroke: string, lineWidth: number) {
      if (!ctx) return;
      ctx.save();
      ctx.beginPath();
      for (let i = 0; i < 6; i++) {
        const angle = rotation + (i * Math.PI) / 3;
        const px = cx + Math.cos(angle) * radius;
        const py = cy + Math.sin(angle) * radius;
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.strokeStyle = stroke;
      ctx.lineWidth = lineWidth;
      ctx.stroke();
      ctx.restore();
    }

    function render(now: number) {
      if (!ctx) return;
      const t = (now - startTime) * 0.001;
      const w = window.innerWidth;
      const h = window.innerHeight;

      // Smooth lerp toward target scroll position
      currentProgressRef.current += (targetProgressRef.current - currentProgressRef.current) * 0.1;
      const p = currentProgressRef.current;

      document.documentElement.style.setProperty("--topio-p", p.toFixed(4));
      onProgressRef.current?.(p);

      ctx.clearRect(0, 0, w, h);

      // Dynamic scroll-shifted auroral blobs
      const cx = w * 0.5 + mouseRef.current.x * 26;
      const cy = h * 0.5 + mouseRef.current.y * 18;

      const orb1X = w * (0.18 + Math.sin(p * Math.PI * 2) * 0.16);
      const orb1Y = h * (0.22 + p * 0.35);
      const g1 = ctx.createRadialGradient(orb1X, orb1Y, 10, orb1X, orb1Y, Math.max(w, h) * 0.48);
      g1.addColorStop(0, "rgba(139, 92, 246, 0.24)");
      g1.addColorStop(1, "rgba(139, 92, 246, 0)");
      ctx.fillStyle = g1;
      ctx.fillRect(0, 0, w, h);

      const orb2X = w * (0.82 - p * 0.28);
      const orb2Y = h * (0.28 + Math.cos(p * Math.PI) * 0.22);
      const g2 = ctx.createRadialGradient(orb2X, orb2Y, 10, orb2X, orb2Y, Math.max(w, h) * 0.45);
      g2.addColorStop(0, "rgba(56, 189, 248, 0.24)");
      g2.addColorStop(1, "rgba(56, 189, 248, 0)");
      ctx.fillStyle = g2;
      ctx.fillRect(0, 0, w, h);

      const orb3X = w * (0.5 + Math.sin(p * Math.PI * 1.5) * 0.2);
      const orb3Y = h * (0.82 - p * 0.3);
      const g3 = ctx.createRadialGradient(orb3X, orb3Y, 10, orb3X, orb3Y, Math.max(w, h) * 0.42);
      g3.addColorStop(0, "rgba(244, 114, 182, 0.20)");
      g3.addColorStop(1, "rgba(244, 114, 182, 0)");
      ctx.fillStyle = g3;
      ctx.fillRect(0, 0, w, h);

      // 3D Perspective Knowledge Conduit Tunnel (Brinelock-style scroll flythrough!)
      const tunnelCount = 11;
      const baseRadius = Math.min(w, h) * 0.56;
      const flyOffset = (p * 5.2 + t * 0.09) % 1;

      for (let i = 0; i < tunnelCount; i++) {
        const depth = ((i + flyOffset) / tunnelCount);
        const scale = Math.pow(depth, 1.55);
        const radius = 34 + baseRadius * scale * 1.45;
        const alpha = Math.sin(depth * Math.PI) * 0.36;
        const rot = t * 0.14 + p * 2.2 + i * 0.18;

        const isAccent = i % 2 === 0;
        const stroke = isAccent
          ? `rgba(124, 58, 237, ${alpha.toFixed(3)})`
          : `rgba(14, 165, 233, ${alpha.toFixed(3)})`;

        const ringCx = cx + Math.sin(p * Math.PI * 2 + i * 0.35) * 28 * (1 - depth);
        const ringCy = cy + Math.cos(p * Math.PI * 2 + i * 0.35) * 18 * (1 - depth);
        drawHexagon(ringCx, ringCy, radius, rot, stroke, 1.2 + scale * 1.5);
      }

      // Central Rotating Core & 4 Orbiting Output Nodes (intensify mid-scroll)
      const coreScale = 0.7 + Math.sin(p * Math.PI) * 0.35;
      const coreR = Math.min(w, h) * 0.12 * coreScale;
      drawHexagon(cx, cy, coreR, -t * 0.3 + p * 4, "rgba(124, 58, 237, 0.28)", 1.6);
      drawHexagon(cx, cy, coreR * 0.68, t * 0.4 - p * 3, "rgba(236, 72, 153, 0.30)", 1.4);

      const orbitNodes = ["Notes", "PPTX", "9:16", "Tests"];
      const orbitR = Math.min(w, h) * (0.24 + p * 0.14);
      const nodePositions: { x: number; y: number }[] = [];

      orbitNodes.forEach((label, idx) => {
        const angle = t * 0.25 + p * Math.PI * 3.2 + (idx * Math.PI) / 2;
        const nx = cx + Math.cos(angle) * orbitR;
        const ny = cy + Math.sin(angle) * orbitR * 0.62;
        nodePositions.push({ x: nx, y: ny });

        ctx.save();
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.lineTo(nx, ny);
        ctx.strokeStyle = "rgba(99, 102, 241, 0.15)";
        ctx.lineWidth = 1;
        ctx.stroke();

        ctx.beginPath();
        ctx.arc(nx, ny, 19, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(255, 255, 255, 0.72)";
        ctx.fill();
        ctx.strokeStyle = idx % 2 === 0 ? "rgba(124, 58, 237, 0.42)" : "rgba(14, 165, 233, 0.42)";
        ctx.lineWidth = 1.5;
        ctx.stroke();

        ctx.fillStyle = "#312e81";
        ctx.font = "700 10px 'JetBrains Mono', monospace";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(label, nx, ny);
        ctx.restore();
      });

      // Connect orbiting nodes softly
      ctx.save();
      ctx.beginPath();
      nodePositions.forEach((pt, idx) => {
        if (idx === 0) ctx.moveTo(pt.x, pt.y);
        else ctx.lineTo(pt.x, pt.y);
      });
      ctx.closePath();
      ctx.strokeStyle = "rgba(14, 165, 233, 0.14)";
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.restore();

      // Sine Wave Energy Curve across lower background (oscillates with scroll)
      ctx.save();
      ctx.beginPath();
      for (let x = 0; x <= w; x += 18) {
        const waveY =
          h * 0.78 +
          Math.sin(x * 0.008 + t * 1.4 + p * 8) * (22 + p * 26) +
          Math.cos(x * 0.015 - t) * 10;
        if (x === 0) ctx.moveTo(x, waveY);
        else ctx.lineTo(x, waveY);
      }
      ctx.strokeStyle = "rgba(139, 92, 246, 0.18)";
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.restore();

      // Floating STEM & Subject Glyphs with Z-parallax
      ctx.save();
      glyphs.forEach((g) => {
        const z = ((g.z - p * 0.9 - t * 0.03 * g.speed) % 1.4 + 1.4) % 1.4 + 0.1;
        const proj = 1 / z;
        const px = cx + g.x * (w * 0.34) * proj * 0.55;
        const py = cy + g.y * (h * 0.34) * proj * 0.55;
        if (px < -80 || px > w + 80 || py < -40 || py > h + 40) return;

        ctx.font = `700 ${Math.round(g.size)}px 'JetBrains Mono', monospace`;
        ctx.fillStyle = g.color;
        ctx.textAlign = "center";
        ctx.fillText(g.text, px, py);
      });
      ctx.restore();

      rafId = window.requestAnimationFrame(render);
    }

    rafId = window.requestAnimationFrame(render);
    return () => {
      window.cancelAnimationFrame(rafId);
      window.removeEventListener("resize", updateSize);
      window.removeEventListener("scroll", handleScroll);
      window.removeEventListener("mousemove", handleMouseMove);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      aria-label="Topio Scroll-Driven Study Background Animation"
      className="pointer-events-none fixed inset-0 z-0"
    />
  );
}

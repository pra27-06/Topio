"use client";

import { useEffect, useRef } from "react";

interface StudyCanvasEngineProps {
  onProgress?: (progress: number) => void;
}

interface FloatingNote {
  xFrac: number;
  yFrac: number;
  w: number;
  h: number;
  tilt: number;
  depth: number;
  tint: string;
  accent: string;
  formula: string;
  kind: "card" | "chart" | "molecule";
}

const FLOATING_NOTES: FloatingNote[] = [
  {
    xFrac: 0.12,
    yFrac: 0.24,
    w: 112,
    h: 138,
    tilt: -0.14,
    depth: 0.9,
    tint: "rgba(255, 255, 255, 0.78)",
    accent: "#7C3AED",
    formula: "E = mc²",
    kind: "card",
  },
  {
    xFrac: 0.88,
    yFrac: 0.2,
    w: 122,
    h: 92,
    tilt: 0.12,
    depth: 1.15,
    tint: "rgba(240, 249, 255, 0.82)",
    accent: "#0284C7",
    formula: "CO₂ → O₂",
    kind: "chart",
  },
  {
    xFrac: 0.08,
    yFrac: 0.72,
    w: 108,
    h: 108,
    tilt: 0.16,
    depth: 0.75,
    tint: "rgba(253, 242, 248, 0.80)",
    accent: "#DB2777",
    formula: "H₂SO₄",
    kind: "molecule",
  },
  {
    xFrac: 0.91,
    yFrac: 0.68,
    w: 118,
    h: 142,
    tilt: -0.11,
    depth: 1.0,
    tint: "rgba(245, 243, 255, 0.80)",
    accent: "#4F46E5",
    formula: "∫ f(x)dx",
    kind: "card",
  },
  {
    xFrac: 0.52,
    yFrac: 0.14,
    w: 98,
    h: 76,
    tilt: -0.06,
    depth: 0.6,
    tint: "rgba(236, 253, 245, 0.78)",
    accent: "#059669",
    formula: "pH = 7",
    kind: "chart",
  },
  {
    xFrac: 0.48,
    yFrac: 0.86,
    w: 110,
    h: 84,
    tilt: 0.09,
    depth: 0.85,
    tint: "rgba(255, 251, 235, 0.82)",
    accent: "#D97706",
    formula: "F = ma",
    kind: "molecule",
  },
];

/**
 * Original EdTech-native scroll-driven background canvas:
 * - Soft pastel notebook graph paper grid drifting gently with scroll
 * - Unfolding 3D fanned textbook pages / ruled flashcards
 * - Flowing ink-highlighter ribbon + DNA / trigonometric waves & floating STEM sketches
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
      targetProgressRef.current = Math.min(1, Math.max(0, window.scrollY / maxScroll));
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

    function drawRoundedRect(
      x: number,
      y: number,
      w: number,
      h: number,
      r: number,
    ) {
      if (!ctx) return;
      ctx.beginPath();
      ctx.moveTo(x + r, y);
      ctx.lineTo(x + w - r, y);
      ctx.quadraticCurveTo(x + w, y, x + w, y + r);
      ctx.lineTo(x + w, y + h - r);
      ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
      ctx.lineTo(x + r, y + h);
      ctx.quadraticCurveTo(x, y + h, x, y + h - r);
      ctx.lineTo(x, y + r);
      ctx.quadraticCurveTo(x, y, x + r, y);
      ctx.closePath();
    }

    function drawFannedTextbookPages(cx: number, cy: number, p: number, t: number) {
      if (!ctx) return;
      const pageCount = 7;
      const fanSpread = 0.42 + Math.sin(p * Math.PI) * 0.65;
      const pageW = Math.min(220, window.innerWidth * 0.18);
      const pageH = pageW * 1.28;

      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(Math.sin(p * Math.PI * 2) * 0.08 + mouseRef.current.x * 0.04);

      for (let i = 0; i < pageCount; i++) {
        const norm = i / (pageCount - 1) - 0.5;
        const angle = norm * fanSpread + Math.sin(t * 0.7 + i * 0.45) * 0.03;
        const lift = Math.abs(norm) * 16;

        ctx.save();
        ctx.rotate(angle);
        ctx.translate(0, -lift);

        drawRoundedRect(-pageW / 2, -pageH / 2, pageW, pageH, 14);
        ctx.fillStyle =
          i % 2 === 0 ? "rgba(255, 255, 255, 0.52)" : "rgba(245, 243, 255, 0.46)";
        ctx.fill();
        ctx.strokeStyle =
          i === Math.floor(pageCount / 2)
            ? "rgba(124, 58, 237, 0.25)"
            : "rgba(148, 163, 184, 0.22)";
        ctx.lineWidth = 1.2;
        ctx.stroke();

        // Subtle notebook ruled lines on visible outer pages
        if (i === 0 || i === pageCount - 1 || i === Math.floor(pageCount / 2)) {
          ctx.strokeStyle = "rgba(124, 58, 237, 0.12)";
          ctx.lineWidth = 1;
          for (let lineY = -pageH / 2 + 28; lineY < pageH / 2 - 22; lineY += 18) {
            ctx.beginPath();
            ctx.moveTo(-pageW / 2 + 18, lineY);
            ctx.lineTo(pageW / 2 - 18, lineY);
            ctx.stroke();
          }
        }
        ctx.restore();
      }
      ctx.restore();
    }

    function drawFloatingNoteCard(note: FloatingNote, w: number, h: number, p: number, t: number) {
      if (!ctx) return;
      const scrollShiftY = (p - 0.5) * h * 0.45 * note.depth;
      const bobY = Math.sin(t * 0.9 + note.xFrac * 10) * 10;
      const cx =
        note.xFrac * w +
        Math.sin(p * Math.PI * 1.4 + note.yFrac * 6) * 26 * note.depth +
        mouseRef.current.x * 16 * note.depth;
      const cy = note.yFrac * h - scrollShiftY + bobY + mouseRef.current.y * 12 * note.depth;

      if (cy < -180 || cy > h + 180) return;

      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(note.tilt + Math.sin(p * Math.PI + note.xFrac * 5) * 0.08);

      // Soft ambient card shadow
      drawRoundedRect(-note.w / 2 + 4, -note.h / 2 + 6, note.w, note.h, 14);
      ctx.fillStyle = "rgba(15, 23, 42, 0.04)";
      ctx.fill();

      // Main glass flashcard
      drawRoundedRect(-note.w / 2, -note.h / 2, note.w, note.h, 14);
      ctx.fillStyle = note.tint;
      ctx.fill();
      ctx.strokeStyle = `${note.accent}33`;
      ctx.lineWidth = 1.4;
      ctx.stroke();

      // Top highlighter tape accent
      drawRoundedRect(-note.w / 2 + 12, -note.h / 2 + 10, 32, 6, 3);
      ctx.fillStyle = `${note.accent}66`;
      ctx.fill();

      // Internal sketch by card type
      if (note.kind === "card") {
        ctx.strokeStyle = "rgba(148, 163, 184, 0.25)";
        ctx.lineWidth = 1;
        for (let r = -note.h / 2 + 46; r < note.h / 2 - 14; r += 14) {
          ctx.beginPath();
          ctx.moveTo(-note.w / 2 + 12, r);
          ctx.lineTo(note.w / 2 - 14, r);
          ctx.stroke();
        }
      } else if (note.kind === "chart") {
        // Mini bar graph doodle
        const bars = [0.45, 0.75, 0.58, 0.9];
        bars.forEach((b, bi) => {
          const bh = b * 24;
          ctx.fillStyle = `${note.accent}44`;
          ctx.fillRect(-note.w / 2 + 16 + bi * 20, note.h / 2 - 14 - bh, 12, bh);
        });
      } else {
        // Mini connected molecular / geometric nodes
        ctx.strokeStyle = `${note.accent}44`;
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.moveTo(-22, 16);
        ctx.lineTo(0, 4);
        ctx.lineTo(22, 18);
        ctx.stroke();
        [
          [-22, 16],
          [0, 4],
          [22, 18],
        ].forEach(([nx, ny]) => {
          ctx.beginPath();
          ctx.arc(nx, ny, 4.5, 0, Math.PI * 2);
          ctx.fillStyle = `${note.accent}77`;
          ctx.fill();
        });
      }

      // Crisp formula label
      ctx.fillStyle = note.accent;
      ctx.font = "700 12px 'JetBrains Mono', monospace";
      ctx.textAlign = "left";
      ctx.fillText(note.formula, -note.w / 2 + 12, -note.h / 2 + 34);

      ctx.restore();
    }

    function render(now: number) {
      if (!ctx) return;
      const t = (now - startTime) * 0.001;
      const w = window.innerWidth;
      const h = window.innerHeight;

      currentProgressRef.current += (targetProgressRef.current - currentProgressRef.current) * 0.1;
      const p = currentProgressRef.current;

      document.documentElement.style.setProperty("--topio-p", p.toFixed(4));
      onProgressRef.current?.(p);

      ctx.clearRect(0, 0, w, h);

      // 1. Subtle drifting graph-notebook grid (classic student notebook feel)
      const gridSize = 42;
      const gridOffsetY = -((p * 320) % gridSize);
      ctx.save();
      ctx.strokeStyle = "rgba(139, 92, 246, 0.055)";
      ctx.lineWidth = 1;
      for (let x = 0; x < w; x += gridSize) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, h);
        ctx.stroke();
      }
      for (let y = gridOffsetY; y < h; y += gridSize) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
      }
      ctx.restore();

      // 2. Soft Watercolor Pastel Washes shifting cleanly as you scroll
      const wash1 = ctx.createRadialGradient(
        w * (0.15 + p * 0.25),
        h * (0.2 + Math.sin(p * Math.PI) * 0.25),
        20,
        w * (0.15 + p * 0.25),
        h * 0.25,
        Math.max(w, h) * 0.5,
      );
      wash1.addColorStop(0, "rgba(167, 139, 250, 0.22)");
      wash1.addColorStop(1, "rgba(167, 139, 250, 0)");
      ctx.fillStyle = wash1;
      ctx.fillRect(0, 0, w, h);

      const wash2 = ctx.createRadialGradient(
        w * (0.85 - p * 0.2),
        h * (0.35 + p * 0.35),
        20,
        w * 0.8,
        h * 0.5,
        Math.max(w, h) * 0.48,
      );
      wash2.addColorStop(0, "rgba(56, 189, 248, 0.20)");
      wash2.addColorStop(1, "rgba(56, 189, 248, 0)");
      ctx.fillStyle = wash2;
      ctx.fillRect(0, 0, w, h);

      // 3. Flowing Highlighter Ink Ribbons & Double-Helix Sine Wave across the background
      ctx.save();
      for (let strand = 0; strand < 2; strand++) {
        ctx.beginPath();
        const phase = strand * Math.PI;
        for (let x = 0; x <= w; x += 14) {
          const y =
            h * (0.52 + Math.sin(p * Math.PI) * 0.08) +
            Math.sin(x * 0.006 + t * 0.9 + p * 6.5 + phase) * (34 + p * 22);
          if (x === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.strokeStyle =
          strand === 0 ? "rgba(124, 58, 237, 0.16)" : "rgba(14, 165, 233, 0.15)";
        ctx.lineWidth = 2.5;
        ctx.stroke();
      }
      ctx.restore();

      // 4. Centerpiece Fanned 3D Open Notebook Pages (opens wider as you scroll!)
      drawFannedTextbookPages(
        w * 0.5 + mouseRef.current.x * 14,
        h * (0.5 + Math.cos(p * Math.PI * 1.5) * 0.06),
        p,
        t,
      );

      // 5. Parallax Floating Flashcards, Graphs & Formula Sketches
      FLOATING_NOTES.forEach((note) => drawFloatingNoteCard(note, w, h, p, t));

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
      aria-label="Topio Interactive Notebook and Floating Study Cards Background"
      className="pointer-events-none fixed inset-0 z-0"
    />
  );
}

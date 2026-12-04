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

function clamp01(v: number) {
  return Math.max(0, Math.min(1, v));
}

function easeInOut(x: number) {
  const c = clamp01(x);
  return c * c * (3 - 2 * c);
}

/**
 * Original EdTech-native scroll-driven background canvas:
 * - Soft pastel notebook graph paper grid drifting gently with scroll
 * - 4-Act Scroll Story: A student arrives with a closed notebook, flips it open,
 *   syncs their pages into the Topio app on their desk tablet, and masters their exam prep
 * - Flowing ink-highlighter ribbon + floating parallax STEM flashcards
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

    function drawStudentStudyStory(cx: number, cy: number, p: number, t: number, w: number) {
      if (!ctx) return;

      // Story progress arcs across scroll 0.0 -> 1.0
      const arriveP = easeInOut(clamp01(p / 0.18 + 0.35)); // visibly present on Hero too!
      const bookOpenP = easeInOut((p - 0.18) / 0.34); // 0 -> 1: cover flips open
      const appSyncP = easeInOut((p - 0.48) / 0.3); // 0 -> 1: tablet/Topio app activates
      const masteryP = easeInOut((p - 0.76) / 0.22); // 0 -> 1: completed exam-ready state

      const s = Math.min(1.08, Math.max(0.6, w / 1180));
      const swayX = mouseRef.current.x * 10;
      const bobY = Math.sin(t * 1.1) * 3;

      ctx.save();
      ctx.translate(cx + swayX, cy + 12 * s + bobY);
      ctx.scale(s, s);
      // Balanced storybook presence behind frosted glass cards
      ctx.globalAlpha = 0.78;

      // --- 1. Cozy Pastel Desk Surface & Ambient Lamp Aura ---
      const deskGrad = ctx.createRadialGradient(0, 65, 20, 0, 75, 290);
      deskGrad.addColorStop(0, "rgba(167, 139, 250, 0.24)");
      deskGrad.addColorStop(0.55, "rgba(56, 189, 248, 0.14)");
      deskGrad.addColorStop(1, "rgba(255, 255, 255, 0)");
      ctx.fillStyle = deskGrad;
      ctx.beginPath();
      ctx.ellipse(0, 72, 295, 115, 0, 0, Math.PI * 2);
      ctx.fill();

      // Desk tabletop plank
      drawRoundedRect(-245, 76, 490, 26, 13);
      ctx.fillStyle = "rgba(255, 255, 255, 0.85)";
      ctx.fill();
      ctx.strokeStyle = "rgba(139, 92, 246, 0.24)";
      ctx.lineWidth = 1.6;
      ctx.stroke();

      // --- 2. Student Character (Seated Behind Desk, leaning slightly as notebook opens) ---
      const leanAngle = bookOpenP * 0.06 - masteryP * 0.05;
      const studentLift = (1 - arriveP) * 16;

      ctx.save();
      ctx.translate(-8, -14 + studentLift);
      ctx.rotate(leanAngle);

      // Hoodie / Torso
      drawRoundedRect(-56, -12, 112, 102, 34);
      ctx.fillStyle = "rgba(124, 58, 237, 0.78)";
      ctx.fill();

      // Soft Collar / Hoodie Highlight
      drawRoundedRect(-30, -8, 60, 24, 12);
      ctx.fillStyle = "rgba(167, 139, 250, 0.55)";
      ctx.fill();

      // Sky-blue satchel strap across shoulder
      ctx.strokeStyle = "rgba(56, 189, 248, 0.85)";
      ctx.lineWidth = 8;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(-34, -6);
      ctx.lineTo(10, 78);
      ctx.stroke();

      // Head
      ctx.beginPath();
      ctx.arc(0, -52, 40, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(253, 224, 198, 0.96)";
      ctx.fill();
      ctx.strokeStyle = "rgba(244, 114, 182, 0.25)";
      ctx.lineWidth = 1.5;
      ctx.stroke();

      // Cute Rosy Cheeks
      ctx.fillStyle = "rgba(251, 113, 133, 0.45)";
      ctx.beginPath();
      ctx.ellipse(-22, -44, 7, 4, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.beginPath();
      ctx.ellipse(22, -44, 7, 4, 0, 0, Math.PI * 2);
      ctx.fill();

      // Eyes (looking slightly down at notebook -> then smiling at screen!)
      const eyeLookY = -54 + bookOpenP * 3 - masteryP * 2;
      const eyeLookX = appSyncP * 3;
      ctx.fillStyle = "#1E1B4B";
      ctx.beginPath();
      ctx.arc(-14 + eyeLookX, eyeLookY, 4.5, 0, Math.PI * 2);
      ctx.arc(14 + eyeLookX, eyeLookY, 4.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath();
      ctx.arc(-12.5 + eyeLookX, eyeLookY - 1.5, 1.5, 0, Math.PI * 2);
      ctx.arc(15.5 + eyeLookX, eyeLookY - 1.5, 1.5, 0, Math.PI * 2);
      ctx.fill();

      // Smile grows happier as Topio helps!
      ctx.strokeStyle = "#9A3412";
      ctx.lineWidth = 2.8;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(-10, -40);
      ctx.quadraticCurveTo(0, -33 + masteryP * 4, 10, -40);
      ctx.stroke();

      // Hair tuft
      ctx.fillStyle = "#312E81";
      ctx.beginPath();
      ctx.moveTo(-39, -58);
      ctx.bezierCurveTo(-40, -92, -10, -102, 8, -96);
      ctx.bezierCurveTo(26, -102, 43, -84, 39, -58);
      ctx.bezierCurveTo(28, -72, 12, -72, 0, -74);
      ctx.bezierCurveTo(-14, -70, -26, -70, -39, -58);
      ctx.closePath();
      ctx.fill();

      // "Aha!" Study Spark / Lightbulb Aura above student once studying with Topio
      if (appSyncP > 0.15) {
        ctx.save();
        ctx.translate(48, -102 - masteryP * 6);
        ctx.globalAlpha = 0.85 * clamp01((appSyncP - 0.15) * 1.4);
        ctx.beginPath();
        ctx.arc(0, 0, 14, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(253, 224, 71, 0.35)";
        ctx.fill();
        ctx.beginPath();
        ctx.arc(0, 0, 8.5, 0, Math.PI * 2);
        ctx.fillStyle = "#FBBF24";
        ctx.fill();
        ctx.fillStyle = "#64748B";
        ctx.fillRect(-3.5, 8, 7, 4);
        ctx.restore();
      }
      ctx.restore();

      // --- 3. Interactive Notebook on Desk (Closed at p=0 -> Flips Wide Open as p increases!) ---
      const nbCenterX = -46 * bookOpenP - 18 * appSyncP;
      const nbY = 58;
      const halfW = 86;
      const nbH = 62;

      ctx.save();
      ctx.translate(nbCenterX, nbY);

      // Base right-hand pad (back cover + crisp white pages)
      drawRoundedRect(-2, -nbH / 2, halfW + 4, nbH, 9);
      ctx.fillStyle = "rgba(139, 92, 246, 0.25)";
      ctx.fill();

      drawRoundedRect(0, -nbH / 2 + 2, halfW, nbH - 4, 7);
      ctx.fillStyle = "rgba(255, 255, 255, 0.96)";
      ctx.fill();
      ctx.strokeStyle = "rgba(148, 163, 184, 0.45)";
      ctx.lineWidth = 1.2;
      ctx.stroke();

      // Right page ruled lines + diagram draw in once opened
      if (bookOpenP > 0.45) {
        const rightContentP = clamp01((bookOpenP - 0.45) / 0.45);
        ctx.save();
        ctx.globalAlpha = rightContentP;
        ctx.strokeStyle = "rgba(124, 58, 237, 0.28)";
        ctx.lineWidth = 1.2;
        for (let r = 0; r < 4; r++) {
          const ly = -nbH / 2 + 12 + r * 11;
          ctx.beginPath();
          ctx.moveTo(10, ly);
          ctx.lineTo(10 + (halfW - 22) * rightContentP * (r === 3 ? 0.65 : 1), ly);
          ctx.stroke();
        }
        // Highlight bar on right page
        drawRoundedRect(10, 12, (halfW - 24) * rightContentP, 9, 3);
        ctx.fillStyle = "rgba(244, 114, 182, 0.25)";
        ctx.fill();
        ctx.restore();
      }

      // Hinged Top Cover / Flipped Left Page around spine x = 0
      const hingeCos = Math.cos(bookOpenP * Math.PI); // +1 closed (right) -> -1 open (left)
      ctx.save();
      ctx.scale(hingeCos, 1);

      if (hingeCos >= 0) {
        // Front cover facing viewer before opening past 90deg
        drawRoundedRect(0, -nbH / 2, halfW + 2, nbH, 9);
        const coverGrad = ctx.createLinearGradient(0, -nbH / 2, halfW, nbH / 2);
        coverGrad.addColorStop(0, "#8B5CF6");
        coverGrad.addColorStop(1, "#38BDF8");
        ctx.fillStyle = coverGrad;
        ctx.fill();

        // Cute white bookmark stripe + chevron mark on closed notebook cover
        ctx.fillStyle = "rgba(255, 255, 255, 0.35)";
        ctx.fillRect(10, -nbH / 2, 7, nbH);
        ctx.strokeStyle = "rgba(255, 255, 255, 0.85)";
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.moveTo(34, -2);
        ctx.lineTo(48, -12);
        ctx.lineTo(62, -2);
        ctx.stroke();
      } else {
        // Flipped open left page (note scaleX is negative, draw cleanly in [0..halfW] mirrored!)
        drawRoundedRect(0, -nbH / 2 + 2, halfW, nbH - 4, 7);
        ctx.fillStyle = "rgba(255, 255, 255, 0.97)";
        ctx.fill();
        ctx.strokeStyle = "rgba(139, 92, 246, 0.38)";
        ctx.lineWidth = 1.2;
        ctx.stroke();

        // Ruled lines on left opened page
        ctx.strokeStyle = "rgba(56, 189, 248, 0.3)";
        ctx.lineWidth = 1.2;
        for (let r = 0; r < 4; r++) {
          const ly = -nbH / 2 + 12 + r * 11;
          ctx.beginPath();
          ctx.moveTo(10, ly);
          ctx.lineTo(halfW - 14, ly);
          ctx.stroke();
        }
      }
      ctx.restore();

      // Spiral binding rings along the notebook spine (x = 0)
      for (let ry = -nbH / 2 + 9; ry <= nbH / 2 - 9; ry += 11) {
        drawRoundedRect(-5, ry - 2, 10, 4, 2);
        ctx.fillStyle = "#64748B";
        ctx.fill();
      }

      // Student Hands Resting / Turning Cover -> Writing
      const handOffset = (1 - bookOpenP) * 26;
      ctx.fillStyle = "rgba(253, 210, 178, 0.98)";
      ctx.beginPath();
      ctx.arc(-18 - 20 * bookOpenP, 26, 8.5, 0, Math.PI * 2); // left hand stabilizing
      ctx.fill();
      ctx.beginPath();
      ctx.arc(38 + handOffset * 0.4, 22 - Math.sin(bookOpenP * Math.PI) * 14, 8.5, 0, Math.PI * 2); // right hand
      ctx.fill();
      ctx.restore();

      // --- 4. Topio Study App Tablet Appearing Beside Notebook as User Scrolls ---
      if (appSyncP > 0.02) {
        ctx.save();
        const tabX = 114;
        const tabY = 44 + (1 - appSyncP) * 38;
        ctx.translate(tabX, tabY);
        ctx.rotate(-0.08 * appSyncP);
        ctx.globalAlpha = clamp01(appSyncP * 1.25);

        // Tablet Frame
        drawRoundedRect(-50, -38, 100, 74, 12);
        ctx.fillStyle = "#1E1B4B";
        ctx.fill();
        drawRoundedRect(-45, -33, 90, 64, 8);
        ctx.fillStyle = "#F8FAFF";
        ctx.fill();

        // Topio App Header Bar inside Tablet
        drawRoundedRect(-45, -33, 90, 14, 6);
        const uiHead = ctx.createLinearGradient(-45, -33, 45, -33);
        uiHead.addColorStop(0, "#7C3AED");
        uiHead.addColorStop(1, "#0EA5E9");
        ctx.fillStyle = uiHead;
        ctx.fill();

        // Two-Half Cheat Sheet + Test Cards inside Tablet Screen
        drawRoundedRect(-40, -14, 38, 38, 4);
        ctx.fillStyle = "rgba(139, 92, 246, 0.16)";
        ctx.fill();
        drawRoundedRect(2, -14, 38, 38, 4);
        ctx.fillStyle = "rgba(244, 114, 182, 0.18)";
        ctx.fill();

        // Sync magic beam particles flowing from open notebook -> Topio Tablet
        for (let d = 0; d < 5; d++) {
          const phase = ((t * 0.8 + d * 0.22) % 1);
          const bx = -105 + phase * 82;
          const by = 14 - Math.sin(phase * Math.PI) * 32;
          ctx.beginPath();
          ctx.arc(bx, by, 3.2 - phase * 1.2, 0, Math.PI * 2);
          ctx.fillStyle = d % 2 === 0 ? "rgba(139, 92, 246, 0.72)" : "rgba(56, 189, 248, 0.72)";
          ctx.fill();
        }
        ctx.restore();
      }

      // --- 5. Exam-Ready Completion Badges Orbiting Gently at Scroll End ---
      if (masteryP > 0.05) {
        const pills = [
          { x: -158, y: -54, label: "Notes ✓", color: "#7C3AED" },
          { x: 152, y: -42, label: "A4 Sheet ✓", color: "#DB2777" },
          { x: 136, y: -96, label: "Exam Ready", color: "#0284C7" },
        ];
        pills.forEach((pill, pi) => {
          ctx.save();
          ctx.globalAlpha = masteryP * 0.88;
          ctx.translate(pill.x, pill.y + Math.sin(t * 1.6 + pi) * 4);
          drawRoundedRect(-38, -12, 76, 24, 12);
          ctx.fillStyle = "rgba(255, 255, 255, 0.92)";
          ctx.fill();
          ctx.strokeStyle = `${pill.color}55`;
          ctx.lineWidth = 1.2;
          ctx.stroke();
          ctx.fillStyle = pill.color;
          ctx.font = "700 10px 'Plus Jakarta Sans', sans-serif";
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(pill.label, 0, 1);
          ctx.restore();
        });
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

      // 4. Interactive 4-Act Student Studying Story (Closed Notebook -> Open Spread -> Topio App)
      drawStudentStudyStory(
        w * 0.5,
        h * (0.43 + Math.cos(p * Math.PI * 1.4) * 0.04),
        p,
        t,
        w,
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

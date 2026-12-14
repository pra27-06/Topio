"use client";

import { Minus, Plus, RotateCcw, SlidersHorizontal } from "lucide-react";
import {
  useEffect,
  useMemo,
  useRef,
  useState,
  type MouseEvent as ReactMouseEvent,
  type WheelEvent as ReactWheelEvent,
} from "react";

import type { PlotColor, VisualGraphSpec } from "@/lib/schemas";

const COLOR_HEX: Record<PlotColor, string> = {
  cyan: "#38bdf8",
  orange: "#f97316",
  emerald: "#22c55e",
  violet: "#a78bfa",
  rose: "#fb7185",
};

// --- Safe Recursive-Descent Math Expression Parser (Zero eval) ---
type Token =
  | { type: "num"; value: number }
  | { type: "id"; value: string }
  | { type: "op"; value: string }
  | { type: "lparen" }
  | { type: "rparen" };

const MATH_FUNCS: Record<string, (v: number) => number> = {
  sin: Math.sin,
  cos: Math.cos,
  tan: Math.tan,
  asin: Math.asin,
  acos: Math.acos,
  atan: Math.atan,
  sinh: Math.sinh,
  cosh: Math.cosh,
  tanh: Math.tanh,
  exp: Math.exp,
  ln: Math.log,
  log: Math.log,
  log10: Math.log10,
  log2: Math.log2,
  sqrt: Math.sqrt,
  cbrt: Math.cbrt,
  abs: Math.abs,
  floor: Math.floor,
  ceil: Math.ceil,
};

function tokenizeMath(expr: string): Token[] {
  const s = expr.replace(/\*\*/g, "^").replace(/−/g, "-").trim();
  const tokens: Token[] = [];
  let i = 0;
  while (i < s.length) {
    const ch = s[i];
    if (/\s/.test(ch)) {
      i++;
      continue;
    }
    if (/[0-9.]/.test(ch)) {
      let j = i;
      while (j < s.length && /[0-9.eE]/.test(s[j])) {
        if ((s[j] === "e" || s[j] === "E") && (s[j + 1] === "+" || s[j + 1] === "-")) {
          j += 2;
        } else {
          j++;
        }
      }
      const val = Number(s.slice(i, j));
      if (!Number.isFinite(val)) return [];
      tokens.push({ type: "num", value: val });
      i = j;
      continue;
    }
    if (/[a-zA-Z_]/.test(ch)) {
      let j = i;
      while (j < s.length && /[a-zA-Z0-9_]/.test(s[j])) j++;
      tokens.push({ type: "id", value: s.slice(i, j).toLowerCase() });
      i = j;
      continue;
    }
    if ("+-*/^".includes(ch)) {
      tokens.push({ type: "op", value: ch });
      i++;
      continue;
    }
    if (ch === "(") {
      tokens.push({ type: "lparen" });
      i++;
      continue;
    }
    if (ch === ")") {
      tokens.push({ type: "rparen" });
      i++;
      continue;
    }
    i++;
  }

  // Insert implicit multiplication: `2x`, `2(x)`, `(x)(x)`, `x(sin(x))`
  const withMult: Token[] = [];
  for (let k = 0; k < tokens.length; k++) {
    const prev = tokens[k - 1];
    const cur = tokens[k];
    if (prev && cur) {
      const prevIsVal = prev.type === "num" || prev.type === "rparen" || (prev.type === "id" && !(prev.value in MATH_FUNCS));
      const curStartsVal = cur.type === "num" || cur.type === "lparen" || cur.type === "id";
      if (prevIsVal && curStartsVal) {
        withMult.push({ type: "op", value: "*" });
      }
    }
    withMult.push(cur);
  }
  return withMult;
}

export function evaluateMathExpr(expr: string | null | undefined, xVal: number, yVal = 0): number | null {
  if (!expr) return null;
  const tokens = tokenizeMath(expr);
  if (tokens.length === 0) return null;
  let pos = 0;

  function parseExpr(): number {
    let left = parseTerm();
    while (pos < tokens.length) {
      const tok = tokens[pos];
      if (tok.type !== "op" || (tok.value !== "+" && tok.value !== "-")) break;
      pos++;
      const right = parseTerm();
      left = tok.value === "+" ? left + right : left - right;
    }
    return left;
  }

  function parseTerm(): number {
    let left = parsePower();
    while (pos < tokens.length) {
      const tok = tokens[pos];
      if (tok.type !== "op" || (tok.value !== "*" && tok.value !== "/")) break;
      pos++;
      const right = parsePower();
      left = tok.value === "*" ? left * right : left / right;
    }
    return left;
  }

  function parsePower(): number {
    const base = parseUnary();
    const tok = tokens[pos];
    if (tok && tok.type === "op" && tok.value === "^") {
      pos++;
      const exp = parsePower();
      return Math.pow(base, exp);
    }
    return base;
  }

  function parseUnary(): number {
    const tok = tokens[pos];
    if (tok && tok.type === "op" && (tok.value === "+" || tok.value === "-")) {
      pos++;
      const v = parseUnary();
      return tok.value === "-" ? -v : v;
    }
    return parsePrimary();
  }

  function parsePrimary(): number {
    const tok = tokens[pos];
    if (!tok) return Number.NaN;
    if (tok.type === "num") {
      pos++;
      return tok.value;
    }
    if (tok.type === "id") {
      pos++;
      if (tok.value === "x") return xVal;
      if (tok.value === "y") return yVal;
      if (tok.value === "pi") return Math.PI;
      if (tok.value === "e") return Math.E;
      if (tok.value === "tau") return Math.PI * 2;
      const fn = MATH_FUNCS[tok.value];
      if (fn) {
        const arg = parsePrimary();
        return fn(arg);
      }
      return Number.NaN;
    }
    if (tok.type === "lparen") {
      pos++;
      const val = parseExpr();
      if (tokens[pos]?.type === "rparen") pos++;
      return val;
    }
    return Number.NaN;
  }

  const res = parseExpr();
  return Number.isFinite(res) ? res : null;
}

function niceStep(range: number, targetTicks = 6): number {
  const raw = Math.abs(range) / Math.max(1, targetTicks);
  if (raw <= 0) return 1;
  const pow = Math.pow(10, Math.floor(Math.log10(raw)));
  const norm = raw / pow;
  if (norm < 1.5) return pow;
  if (norm < 3.5) return 2 * pow;
  if (norm < 7.5) return 5 * pow;
  return 10 * pow;
}

function fmtTick(n: number): string {
  if (Math.abs(n) < 1e-9) return "0";
  if (Math.abs(n) >= 1000 || (Math.abs(n) > 0 && Math.abs(n) < 0.01)) {
    return n.toExponential(1);
  }
  return Number(n.toFixed(2)).toString();
}

export function VisualGraphCanvas({ spec }: { spec: VisualGraphSpec }) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [viewport, setViewport] = useState(() => ({
    xMin: spec.x_min,
    xMax: spec.x_max,
    yMin: spec.y_min,
    yMax: spec.y_max,
  }));
  const [hiddenCurves, setHiddenCurves] = useState<Record<number, boolean>>({});
  const [slices, setSlices] = useState<number>(spec.shaded_region?.slices ?? 4);
  const [shadedMode, setShadedMode] = useState<"smooth" | "trapezoids" | "simpson">(
    spec.shaded_region?.mode ?? "trapezoids",
  );
  const [tangentX, setTangentX] = useState<number>(spec.interactive_tangent_x ?? (spec.x_min + spec.x_max) / 2);
  const [hoverInfo, setHoverInfo] = useState<{ x: number; y: number } | null>(null);
  const dragRef = useRef<{ active: boolean; startX: number; startY: number; vp: typeof viewport }>({
    active: false,
    startX: 0,
    startY: 0,
    vp: { xMin: spec.x_min, xMax: spec.x_max, yMin: spec.y_min, yMax: spec.y_max },
  });

  // Reset state cleanly if spec changes
  useEffect(() => {
    setViewport({ xMin: spec.x_min, xMax: spec.x_max, yMin: spec.y_min, yMax: spec.y_max });
    setSlices(spec.shaded_region?.slices ?? 4);
    setShadedMode(spec.shaded_region?.mode ?? "trapezoids");
    setTangentX(spec.interactive_tangent_x ?? (spec.x_min + spec.x_max) / 2);
  }, [spec]);

  const integralEstimate = useMemo(() => {
    if (!spec.shaded_region) return null;
    const curve = spec.curves[spec.shaded_region.curve_index] ?? spec.curves[0];
    if (!curve?.expression) return null;
    const { a, b } = spec.shaded_region;
    const n = shadedMode === "simpson" && slices % 2 === 1 ? slices + 1 : slices;
    const h = (b - a) / n;
    let sum = 0;
    for (let i = 0; i <= n; i++) {
      const fx = evaluateMathExpr(curve.expression, a + i * h);
      if (fx === null) return null;
      if (shadedMode === "simpson") {
        const w = i === 0 || i === n ? 1 : i % 2 === 1 ? 4 : 2;
        sum += w * fx;
      } else {
        const w = i === 0 || i === n ? 0.5 : 1;
        sum += w * fx;
      }
    }
    return shadedMode === "simpson" ? (h / 3) * sum : h * sum;
  }, [spec, slices, shadedMode]);

  const tangentStats = useMemo(() => {
    if (spec.interactive_tangent_x === null || spec.interactive_tangent_x === undefined) return null;
    const curve = spec.curves[0];
    if (!curve?.expression) return null;
    const fx = evaluateMathExpr(curve.expression, tangentX);
    const h = 1e-4;
    const fPlus = evaluateMathExpr(curve.expression, tangentX + h);
    const fMinus = evaluateMathExpr(curve.expression, tangentX - h);
    if (fx === null || fPlus === null || fMinus === null) return null;
    const slope = (fPlus - fMinus) / (2 * h);
    const xNext = Math.abs(slope) > 1e-7 ? tangentX - fx / slope : null;
    return { fx, slope, xNext };
  }, [spec, tangentX]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const width = canvas.clientWidth || 640;
    const height = canvas.clientHeight || 320;
    canvas.width = Math.floor(width * dpr);
    canvas.height = Math.floor(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const padL = 48;
    const padR = 18;
    const padT = 18;
    const padB = 34;
    const plotW = Math.max(40, width - padL - padR);
    const plotH = Math.max(40, height - padT - padB);

    const { xMin, xMax, yMin, yMax } = viewport;
    const toPxX = (x: number) => padL + ((x - xMin) / Math.max(1e-9, xMax - xMin)) * plotW;
    const toPxY = (y: number) => padT + ((yMax - y) / Math.max(1e-9, yMax - yMin)) * plotH;

    // Background frame (#0b1220 CalcMethods studio dark plot)
    ctx.fillStyle = "#0b1220";
    ctx.fillRect(0, 0, width, height);

    ctx.save();
    ctx.beginPath();
    ctx.rect(padL, padT, plotW, plotH);
    ctx.clip();

    // Gridlines
    const xStep = niceStep(xMax - xMin, 7);
    const yStep = niceStep(yMax - yMin, 6);
    ctx.lineWidth = 1;
    ctx.strokeStyle = "#1e293b";

    const xStart = Math.ceil(xMin / xStep) * xStep;
    for (let x = xStart; x <= xMax + 1e-9; x += xStep) {
      const px = toPxX(x);
      ctx.beginPath();
      ctx.moveTo(px, padT);
      ctx.lineTo(px, padT + plotH);
      ctx.stroke();
    }
    const yStart = Math.ceil(yMin / yStep) * yStep;
    for (let y = yStart; y <= yMax + 1e-9; y += yStep) {
      const py = toPxY(y);
      ctx.beginPath();
      ctx.moveTo(padL, py);
      ctx.lineTo(padL + plotW, py);
      ctx.stroke();
    }

    // Zero Axes
    ctx.strokeStyle = "#475569";
    ctx.lineWidth = 1.25;
    if (xMin <= 0 && xMax >= 0) {
      const px0 = toPxX(0);
      ctx.beginPath();
      ctx.moveTo(px0, padT);
      ctx.lineTo(px0, padT + plotH);
      ctx.stroke();
    }
    if (yMin <= 0 && yMax >= 0) {
      const py0 = toPxY(0);
      ctx.beginPath();
      ctx.moveTo(padL, py0);
      ctx.lineTo(padL + plotW, py0);
      ctx.stroke();
    }

    // ODE Slope Field ticks if provided
    if (spec.slope_field_dy_dx) {
      ctx.strokeStyle = "rgba(148, 163, 184, 0.35)";
      ctx.lineWidth = 1.1;
      const cols = 14;
      const rows = 9;
      for (let i = 0; i <= cols; i++) {
        const xv = xMin + (i / cols) * (xMax - xMin);
        for (let j = 0; j <= rows; j++) {
          const yv = yMin + (j / rows) * (yMax - yMin);
          const slope = evaluateMathExpr(spec.slope_field_dy_dx, xv, yv);
          if (slope === null) continue;
          const cx = toPxX(xv);
          const cy = toPxY(yv);
          const pxPerX = plotW / Math.max(1e-9, xMax - xMin);
          const pxPerY = plotH / Math.max(1e-9, yMax - yMin);
          const angle = Math.atan2(-slope * pxPerY, pxPerX);
          const len = 7.5;
          ctx.beginPath();
          ctx.moveTo(cx - Math.cos(angle) * len, cy - Math.sin(angle) * len);
          ctx.lineTo(cx + Math.cos(angle) * len, cy + Math.sin(angle) * len);
          ctx.stroke();
        }
      }
    }

    // Shaded integration region (Trapezoids / Simpson / Smooth)
    if (spec.shaded_region) {
      const shCurve = spec.curves[spec.shaded_region.curve_index] ?? spec.curves[0];
      if (shCurve?.expression) {
        const { a, b } = spec.shaded_region;
        const n = Math.max(1, shadedMode === "simpson" && slices % 2 === 1 ? slices + 1 : slices);
        const h = (b - a) / n;
        const pyZero = toPxY(0);

        ctx.fillStyle = "rgba(34, 197, 94, 0.18)";
        if (shadedMode === "trapezoids") {
          for (let i = 0; i < n; i++) {
            const x0 = a + i * h;
            const x1 = x0 + h;
            const y0 = evaluateMathExpr(shCurve.expression, x0);
            const y1 = evaluateMathExpr(shCurve.expression, x1);
            if (y0 === null || y1 === null) continue;
            ctx.beginPath();
            ctx.moveTo(toPxX(x0), pyZero);
            ctx.lineTo(toPxX(x0), toPxY(y0));
            ctx.lineTo(toPxX(x1), toPxY(y1));
            ctx.lineTo(toPxX(x1), pyZero);
            ctx.closePath();
            ctx.fill();
          }
        } else {
          ctx.beginPath();
          ctx.moveTo(toPxX(a), pyZero);
          const samples = 64;
          for (let s = 0; s <= samples; s++) {
            const xs = a + (s / samples) * (b - a);
            const ys = evaluateMathExpr(shCurve.expression, xs);
            if (ys !== null) ctx.lineTo(toPxX(xs), toPxY(ys));
          }
          ctx.lineTo(toPxX(b), pyZero);
          ctx.closePath();
          ctx.fill();
        }

        // Crisp orange vertical slice dividers & green top sample markers
        for (let i = 0; i <= n; i++) {
          const xi = a + i * h;
          const yi = evaluateMathExpr(shCurve.expression, xi);
          if (yi === null) continue;
          const px = toPxX(xi);
          const py = toPxY(yi);
          ctx.strokeStyle = "rgba(249, 115, 22, 0.72)";
          ctx.lineWidth = 1.25;
          ctx.beginPath();
          ctx.moveTo(px, pyZero);
          ctx.lineTo(px, py);
          ctx.stroke();

          ctx.fillStyle = "#22c55e";
          ctx.beginPath();
          ctx.arc(px, py, 3.6, 0, Math.PI * 2);
          ctx.fill();
        }
      }
    }

    // Curves & Series
    spec.curves.forEach((curve, cIdx) => {
      if (hiddenCurves[cIdx]) return;
      const stroke = COLOR_HEX[curve.color] || COLOR_HEX.cyan;
      ctx.strokeStyle = stroke;
      ctx.fillStyle = stroke;
      ctx.lineWidth = 2.4;
      ctx.setLineDash(curve.dashed ? [6, 5] : []);

      if (curve.expression && spec.graph_kind === "function_plot") {
        const samples = 220;
        let started = false;
        ctx.beginPath();
        for (let s = 0; s <= samples; s++) {
          const xv = xMin + (s / samples) * (xMax - xMin);
          const yv = evaluateMathExpr(curve.expression, xv);
          if (yv === null || Math.abs(yv) > (yMax - yMin) * 8 + 100) {
            started = false;
            continue;
          }
          const px = toPxX(xv);
          const py = toPxY(yv);
          if (!started) {
            ctx.moveTo(px, py);
            started = true;
          } else {
            ctx.lineTo(px, py);
          }
        }
        ctx.stroke();
      } else if (curve.points.length > 0) {
        if (spec.plot_style === "bar") {
          const pyZero = toPxY(Math.max(yMin, Math.min(yMax, 0)));
          const barW = Math.max(8, Math.min(28, (plotW / Math.max(1, curve.points.length)) * 0.45));
          curve.points.forEach((pt) => {
            const px = toPxX(pt.x) - barW / 2;
            const py = toPxY(pt.y);
            ctx.fillStyle = `${stroke}cc`;
            ctx.fillRect(px, Math.min(py, pyZero), barW, Math.abs(pyZero - py));
          });
        } else {
          if (spec.plot_style === "line") {
            ctx.beginPath();
            curve.points.forEach((pt, idx) => {
              const px = toPxX(pt.x);
              const py = toPxY(pt.y);
              if (idx === 0) ctx.moveTo(px, py);
              else ctx.lineTo(px, py);
            });
            ctx.stroke();
          }
          ctx.setLineDash([]);
          curve.points.forEach((pt) => {
            ctx.beginPath();
            ctx.arc(toPxX(pt.x), toPxY(pt.y), 3.6, 0, Math.PI * 2);
            ctx.fill();
          });
        }
      }
      ctx.setLineDash([]);
    });

    // Interactive Tangent Explorer
    if (tangentStats && spec.curves[0]?.expression) {
      const px0 = toPxX(tangentX);
      const py0 = toPxY(tangentStats.fx);
      const pyAxis = toPxY(0);

      // Vertical dashed projection to curve
      ctx.strokeStyle = "rgba(148, 163, 184, 0.7)";
      ctx.setLineDash([4, 4]);
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(px0, pyAxis);
      ctx.lineTo(px0, py0);
      ctx.stroke();

      // Tangent line across viewport
      const yAtMin = tangentStats.fx + tangentStats.slope * (xMin - tangentX);
      const yAtMax = tangentStats.fx + tangentStats.slope * (xMax - tangentX);
      ctx.strokeStyle = "#f97316";
      ctx.lineWidth = 1.8;
      ctx.setLineDash([7, 4]);
      ctx.beginPath();
      ctx.moveTo(toPxX(xMin), toPxY(yAtMin));
      ctx.lineTo(toPxX(xMax), toPxY(yAtMax));
      ctx.stroke();
      ctx.setLineDash([]);

      // Highlight dot on x-axis and curve
      ctx.fillStyle = "#f97316";
      ctx.beginPath();
      ctx.arc(px0, pyAxis, 5.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 1.8;
      ctx.stroke();

      ctx.fillStyle = "#f97316";
      ctx.beginPath();
      ctx.arc(px0, py0, 4.5, 0, Math.PI * 2);
      ctx.fill();

      if (tangentStats.xNext !== null && tangentStats.xNext >= xMin && tangentStats.xNext <= xMax) {
        const pxNext = toPxX(tangentStats.xNext);
        ctx.fillStyle = "#22c55e";
        ctx.beginPath();
        ctx.arc(pxNext, pyAxis, 4.8, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // Highlight Points with collision-avoidant label offsets
    ctx.font = "600 11px ui-monospace, SFMono-Regular, Menlo, monospace";
    const placedBoxes: Array<{ x0: number; y0: number; x1: number; y1: number }> = [];
    spec.highlight_points.forEach((hp) => {
      const px = toPxX(hp.x);
      const py = toPxY(hp.y);
      const fill = COLOR_HEX[hp.color] || COLOR_HEX.emerald;
      ctx.fillStyle = fill;
      ctx.beginPath();
      ctx.arc(px, py, 5, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#0b1220";
      ctx.lineWidth = 1.5;
      ctx.stroke();

      const lblW = Math.max(28, ctx.measureText(hp.label).width + 6);
      const lblH = 14;
      const candidates: Array<[number, number, CanvasTextAlign]> = [
        [8, -8, "left"],
        [8, 15, "left"],
        [-8, -8, "right"],
        [-8, 15, "right"],
        [8, -22, "left"],
        [8, 28, "left"],
        [-8, -22, "right"],
        [-8, 28, "right"],
      ];
      let chosen: { tx: number; ty: number; align: CanvasTextAlign; box: { x0: number; y0: number; x1: number; y1: number } } | null = null;
      for (const [dx, dy, align] of candidates) {
        const tx = px + dx;
        const ty = py + dy;
        const x0 = align === "left" ? tx : tx - lblW;
        const x1 = x0 + lblW;
        const y0 = ty - lblH + 2;
        const y1 = ty + 2;
        if (x0 < padL + 2 || x1 > padL + plotW - 2 || y0 < padT + 2 || y1 > padT + plotH - 2) continue;
        const collides = placedBoxes.some((b) => !(x1 < b.x0 || x0 > b.x1 || y1 < b.y0 || y0 > b.y1));
        if (!collides) {
          chosen = { tx, ty, align, box: { x0, y0, x1, y1 } };
          break;
        }
      }
      if (!chosen) {
        const tx = Math.min(Math.max(px + 8, padL + 4), padL + plotW - lblW - 2);
        const ty = Math.min(Math.max(py - 8 + placedBoxes.length * 15, padT + 14), padT + plotH - 4);
        chosen = { tx, ty, align: "left", box: { x0: tx, y0: ty - lblH + 2, x1: tx + lblW, y1: ty + 2 } };
      }
      placedBoxes.push(chosen.box);
      ctx.save();
      ctx.textAlign = chosen.align;
      ctx.lineWidth = 3;
      ctx.strokeStyle = "#0b1220";
      ctx.strokeText(hp.label, chosen.tx, chosen.ty);
      ctx.fillStyle = "#f8fafc";
      ctx.fillText(hp.label, chosen.tx, chosen.ty);
      ctx.restore();
    });

    // Hover crosshair
    if (hoverInfo) {
      const hpx = toPxX(hoverInfo.x);
      const hpy = toPxY(hoverInfo.y);
      ctx.strokeStyle = "rgba(226, 232, 240, 0.35)";
      ctx.lineWidth = 1;
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(hpx, padT);
      ctx.lineTo(hpx, padT + plotH);
      ctx.moveTo(padL, hpy);
      ctx.lineTo(padL + plotW, hpy);
      ctx.stroke();
      ctx.setLineDash([]);
    }

    ctx.restore();

    // Axis ticks outside clip
    ctx.fillStyle = "#94a3b8";
    ctx.font = "500 10px ui-monospace, SFMono-Regular, Menlo, monospace";
    ctx.textAlign = "center";
    for (let x = xStart; x <= xMax + 1e-9; x += xStep) {
      const px = toPxX(x);
      if (px >= padL && px <= padL + plotW) {
        ctx.fillText(fmtTick(x), px, height - 12);
      }
    }
    ctx.textAlign = "right";
    for (let y = yStart; y <= yMax + 1e-9; y += yStep) {
      const py = toPxY(y);
      if (py >= padT + 4 && py <= padT + plotH) {
        ctx.fillText(fmtTick(y), padL - 6, py + 3);
      }
    }

    // Plot border
    ctx.strokeStyle = "#1e293b";
    ctx.lineWidth = 1;
    ctx.strokeRect(padL, padT, plotW, plotH);
  }, [spec, viewport, hiddenCurves, slices, shadedMode, tangentX, tangentStats, hoverInfo]);

  function zoomBy(factor: number) {
    setViewport((vp) => {
      const cx = (vp.xMin + vp.xMax) / 2;
      const cy = (vp.yMin + vp.yMax) / 2;
      const hx = ((vp.xMax - vp.xMin) / 2) * factor;
      const hy = ((vp.yMax - vp.yMin) / 2) * factor;
      return { xMin: cx - hx, xMax: cx + hx, yMin: cy - hy, yMax: cy + hy };
    });
  }

  function handleReset() {
    setViewport({ xMin: spec.x_min, xMax: spec.x_max, yMin: spec.y_min, yMax: spec.y_max });
    setSlices(spec.shaded_region?.slices ?? 4);
    setTangentX(spec.interactive_tangent_x ?? (spec.x_min + spec.x_max) / 2);
  }

  function handleMouseDown(e: ReactMouseEvent<HTMLCanvasElement>) {
    dragRef.current = { active: true, startX: e.clientX, startY: e.clientY, vp: viewport };
  }

  function handleMouseMove(e: ReactMouseEvent<HTMLCanvasElement>) {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const padL = 48;
    const padR = 18;
    const padT = 18;
    const padB = 34;
    const plotW = Math.max(40, rect.width - padL - padR);
    const plotH = Math.max(40, rect.height - padT - padB);

    if (dragRef.current.active) {
      const dxPx = e.clientX - dragRef.current.startX;
      const dyPx = e.clientY - dragRef.current.startY;
      const { xMin, xMax, yMin, yMax } = dragRef.current.vp;
      const dx = (dxPx / plotW) * (xMax - xMin);
      const dy = (dyPx / plotH) * (yMax - yMin);
      setViewport({
        xMin: xMin - dx,
        xMax: xMax - dx,
        yMin: yMin + dy,
        yMax: yMax + dy,
      });
    } else {
      const relX = (e.clientX - rect.left - padL) / plotW;
      const relY = (e.clientY - rect.top - padT) / plotH;
      if (relX >= 0 && relX <= 1 && relY >= 0 && relY <= 1) {
        setHoverInfo({
          x: viewport.xMin + relX * (viewport.xMax - viewport.xMin),
          y: viewport.yMax - relY * (viewport.yMax - viewport.yMin),
        });
      } else {
        setHoverInfo(null);
      }
    }
  }

  function handleWheel(e: ReactWheelEvent<HTMLCanvasElement>) {
    e.preventDefault();
    zoomBy(e.deltaY > 0 ? 1.15 : 0.87);
  }

  return (
    <div className="space-y-2.5 rounded-2xl border border-slate-200 bg-white/95 p-3.5 shadow-xs">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            <span className="rounded-md bg-sky-100 px-2 py-0.5 font-mono text-[10px] font-bold text-sky-900">
              Visual Graph Studio
            </span>
            <h4 className="text-sm font-extrabold text-slate-900">{spec.title}</h4>
          </div>
          {spec.subtitle && <p className="mt-0.5 text-xs text-slate-500">{spec.subtitle}</p>}
        </div>

        {/* Interactive Legend Toggles */}
        <div className="flex flex-wrap items-center gap-1.5">
          {spec.curves.map((c, idx) => {
            const hidden = Boolean(hiddenCurves[idx]);
            return (
              <button
                key={idx}
                type="button"
                onClick={() => setHiddenCurves((prev) => ({ ...prev, [idx]: !prev[idx] }))}
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-bold transition ${
                  hidden
                    ? "border-slate-200 bg-slate-100 text-slate-400 line-through"
                    : "border-slate-200 bg-white text-slate-800 hover:bg-slate-50"
                }`}
              >
                <span
                  className="h-2.5 w-2.5 rounded-full"
                  style={{ backgroundColor: COLOR_HEX[c.color] || COLOR_HEX.cyan }}
                />
                {c.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Topic-Specific Interactive Sliders (Shaded Slices or Tangent Explorer) */}
      {(spec.shaded_region || tangentStats) && (
        <div className="flex flex-wrap items-center gap-4 rounded-xl border border-slate-200/80 bg-slate-50/90 px-3 py-2 text-xs">
          {spec.shaded_region && (
            <div className="flex flex-wrap items-center gap-3">
              <span className="inline-flex items-center gap-1 font-bold text-slate-700">
                <SlidersHorizontal className="h-3.5 w-3.5 text-orange-600" />
                Slices n = {slices}
              </span>
              <input
                type="range"
                min={1}
                max={24}
                step={1}
                value={slices}
                onChange={(e) => setSlices(Number(e.target.value))}
                className="h-1.5 w-28 accent-orange-600"
              />
              <div className="inline-flex rounded-lg bg-white p-0.5 border border-slate-200">
                {(["trapezoids", "simpson", "smooth"] as const).map((m) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => setShadedMode(m)}
                    className={`rounded-md px-2 py-0.5 text-[11px] font-bold capitalize ${
                      shadedMode === m ? "bg-slate-900 text-white" : "text-slate-600 hover:text-slate-900"
                    }`}
                  >
                    {m}
                  </button>
                ))}
              </div>
              {integralEstimate !== null && (
                <span className="rounded-md bg-emerald-100 px-2 py-0.5 font-mono text-[11px] font-bold text-emerald-900">
                  Area ≈ {integralEstimate.toFixed(4)}
                </span>
              )}
            </div>
          )}

          {tangentStats && (
            <div className="flex flex-wrap items-center gap-3">
              <span className="font-bold text-slate-700">
                Tangent x₀ = {tangentX.toFixed(2)}
              </span>
              <input
                type="range"
                min={spec.x_min}
                max={spec.x_max}
                step={(spec.x_max - spec.x_min) / 100}
                value={tangentX}
                onChange={(e) => setTangentX(Number(e.target.value))}
                className="h-1.5 w-32 accent-orange-600"
              />
              <span className="font-mono text-[11px] text-slate-700">
                f(x₀)={tangentStats.fx.toFixed(2)} · f&apos;(x₀)={tangentStats.slope.toFixed(2)}
                {tangentStats.xNext !== null ? ` · x₁=${tangentStats.xNext.toFixed(3)}` : ""}
              </span>
            </div>
          )}
        </div>
      )}

      {/* Dark Interactive Plot Frame */}
      <div className="overflow-hidden rounded-xl border border-slate-800 bg-[#0b1220]">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/90 px-3 py-1.5 font-mono text-[11px] text-slate-300">
          <span>
            Domain [{viewport.xMin.toFixed(1)}, {viewport.xMax.toFixed(1)}] · {spec.x_label} vs {spec.y_label}
            {hoverInfo ? ` · (${hoverInfo.x.toFixed(2)}, ${hoverInfo.y.toFixed(2)})` : " · Drag to pan · Scroll to zoom"}
          </span>
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => zoomBy(0.8)}
              title="Zoom in"
              className="rounded p-1 text-slate-300 hover:bg-slate-800 hover:text-white"
            >
              <Plus className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => zoomBy(1.25)}
              title="Zoom out"
              className="rounded p-1 text-slate-300 hover:bg-slate-800 hover:text-white"
            >
              <Minus className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={handleReset}
              title="Reset view"
              className="rounded p-1 text-slate-300 hover:bg-slate-800 hover:text-white"
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        <canvas
          ref={canvasRef}
          onMouseDown={handleMouseDown}
          onMouseMove={handleMouseMove}
          onMouseUp={() => {
            dragRef.current.active = false;
          }}
          onMouseLeave={() => {
            dragRef.current.active = false;
            setHoverInfo(null);
          }}
          onWheel={handleWheel}
          className="h-64 w-full cursor-grab active:cursor-grabbing"
        />
      </div>

      {spec.key_takeaway && (
        <div className="rounded-xl border border-emerald-200/80 bg-emerald-50/70 px-3 py-2 text-xs text-slate-800">
          <strong className="text-emerald-900">What this graph shows:</strong> {spec.key_takeaway}
        </div>
      )}
    </div>
  );
}

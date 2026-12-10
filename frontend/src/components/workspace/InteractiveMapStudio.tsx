"use client";

import {
  ChevronLeft,
  ChevronRight,
  Eye,
  EyeOff,
  MapPin,
  Minus,
  Navigation,
  Pause,
  Play,
  Plus,
  RotateCcw,
} from "lucide-react";
import {
  useEffect,
  useMemo,
  useRef,
  useState,
  type MouseEvent as ReactMouseEvent,
  type WheelEvent as ReactWheelEvent,
} from "react";

import geoOutlinesRaw from "@/lib/geoOutlines.json";
import type { InteractiveMapMarker, InteractiveMapSpec, PlotColor } from "@/lib/schemas";

interface GeoOutlinesData {
  world: [number, number][][];
  india: [number, number][][];
  india_neighbors: [number, number][][];
}

const geoOutlines = geoOutlinesRaw as GeoOutlinesData;

const COLOR_HEX: Record<PlotColor, string> = {
  cyan: "#0284c7",
  orange: "#ea580c",
  emerald: "#059669",
  violet: "#7c3aed",
  rose: "#e11d48",
};

const INDIA_BOUNDS = { minLon: 66.5, maxLon: 98.5, minLat: 5.5, maxLat: 37.8 };
const WORLD_BOUNDS = { minLon: -170.0, maxLon: 180.0, minLat: -58.0, maxLat: 78.0 };

export function InteractiveMapStudio({ spec }: { spec: InteractiveMapSpec }) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [selectedCategory, setSelectedCategory] = useState<string>("All");
  const [activeMarkerIdx, setActiveMarkerIdx] = useState<number>(0);
  const [quizHideLabels, setQuizHideLabels] = useState<boolean>(false);
  const [autoTour, setAutoTour] = useState<boolean>(false);
  const [camera, setCamera] = useState(() => ({
    centerLon: spec.region === "india" ? spec.center_lon || 79.0 : spec.center_lon || 10.0,
    centerLat: spec.region === "india" ? spec.center_lat || 22.5 : spec.center_lat || 20.0,
    zoom: Math.max(0.75, spec.initial_zoom || 1.0),
  }));

  const animRef = useRef<number | null>(null);
  const dragRef = useRef<{
    active: boolean;
    moved: boolean;
    startX: number;
    startY: number;
    startLon: number;
    startLat: number;
  }>({
    active: false,
    moved: false,
    startX: 0,
    startY: 0,
    startLon: camera.centerLon,
    startLat: camera.centerLat,
  });

  const categories = useMemo(() => {
    const cats = Array.from(new Set(spec.markers.map((m) => m.category || "Location")));
    return ["All", ...cats];
  }, [spec.markers]);

  const visibleMarkers = useMemo(() => {
    if (selectedCategory === "All") return spec.markers;
    return spec.markers.filter((m) => (m.category || "Location") === selectedCategory);
  }, [spec.markers, selectedCategory]);

  const activeMarker: InteractiveMapMarker | undefined =
    visibleMarkers[Math.min(activeMarkerIdx, Math.max(0, visibleMarkers.length - 1))];

  useEffect(() => {
    setSelectedCategory("All");
    setActiveMarkerIdx(0);
    setAutoTour(false);
    setCamera({
      centerLon: spec.region === "india" ? spec.center_lon || 79.0 : spec.center_lon || 10.0,
      centerLat: spec.region === "india" ? spec.center_lat || 22.5 : spec.center_lat || 20.0,
      zoom: Math.max(0.75, spec.initial_zoom || 1.0),
    });
  }, [spec]);

  function animateCameraTo(targetLon: number, targetLat: number, targetZoom: number) {
    if (animRef.current) cancelAnimationFrame(animRef.current);
    const startLon = camera.centerLon;
    const startLat = camera.centerLat;
    const startZoom = camera.zoom;
    const startTime = performance.now();
    const duration = 420;

    function tick(now: number) {
      const t = Math.min(1, (now - startTime) / duration);
      const ease = 1 - Math.pow(1 - t, 3);
      setCamera({
        centerLon: startLon + (targetLon - startLon) * ease,
        centerLat: startLat + (targetLat - startLat) * ease,
        zoom: startZoom + (targetZoom - startZoom) * ease,
      });
      if (t < 1) {
        animRef.current = requestAnimationFrame(tick);
      }
    }
    animRef.current = requestAnimationFrame(tick);
  }

  function focusMarker(idx: number) {
    if (visibleMarkers.length === 0) return;
    const wrapped = (idx + visibleMarkers.length) % visibleMarkers.length;
    setActiveMarkerIdx(wrapped);
    const m = visibleMarkers[wrapped];
    if (m) {
      animateCameraTo(m.lon, m.lat, Math.max(camera.zoom, 1.55));
    }
  }

  useEffect(() => {
    if (!autoTour || visibleMarkers.length <= 1) return;
    const id = window.setInterval(() => {
      setActiveMarkerIdx((prev) => {
        const next = (prev + 1) % visibleMarkers.length;
        const m = visibleMarkers[next];
        if (m) animateCameraTo(m.lon, m.lat, 1.6);
        return next;
      });
    }, 2800);
    return () => window.clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoTour, visibleMarkers]);

  function getScaleParams(width: number, height: number) {
    const base = spec.region === "india" ? INDIA_BOUNDS : WORLD_BOUNDS;
    const cosLat = spec.region === "india" ? Math.cos((22.0 * Math.PI) / 180) : 1.0;
    const lonSpan = (base.maxLon - base.minLon) / camera.zoom;
    const latSpan = (base.maxLat - base.minLat) / camera.zoom;
    const scaleX = width / (lonSpan * cosLat);
    const scaleY = height / latSpan;
    const pxPerDegLat = Math.min(scaleX, scaleY);
    const pxPerDegLon = pxPerDegLat * cosLat;
    return { pxPerDegLon, pxPerDegLat };
  }

  function projectPoint(lat: number, lon: number, width: number, height: number) {
    const { pxPerDegLon, pxPerDegLat } = getScaleParams(width, height);
    return {
      x: width / 2 + (lon - camera.centerLon) * pxPerDegLon,
      y: height / 2 - (lat - camera.centerLat) * pxPerDegLat,
    };
  }

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rawCtx = canvas.getContext("2d");
    if (!rawCtx) return;
    const ctx: CanvasRenderingContext2D = rawCtx;

    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const width = canvas.clientWidth || 640;
    const height = canvas.clientHeight || 340;
    canvas.width = Math.floor(width * dpr);
    canvas.height = Math.floor(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    // Sea backdrop gradient
    const bg = ctx.createLinearGradient(0, 0, 0, height);
    bg.addColorStop(0, "#eff6ff");
    bg.addColorStop(1, "#dbeafe");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, width, height);

    // Subtle lat/lon graticule grid
    ctx.strokeStyle = "rgba(148, 163, 184, 0.28)";
    ctx.lineWidth = 0.9;
    const stepDeg = spec.region === "india" ? 5 : 30;
    for (let lon = -180; lon <= 180; lon += stepDeg) {
      const pTop = projectPoint(85, lon, width, height);
      const pBot = projectPoint(-85, lon, width, height);
      ctx.beginPath();
      ctx.moveTo(pTop.x, pTop.y);
      ctx.lineTo(pBot.x, pBot.y);
      ctx.stroke();
    }
    for (let lat = -60; lat <= 80; lat += stepDeg) {
      const pL = projectPoint(lat, -180, width, height);
      const pR = projectPoint(lat, 180, width, height);
      ctx.beginPath();
      ctx.moveTo(pL.x, pL.y);
      ctx.lineTo(pR.x, pR.y);
      ctx.stroke();
    }

    function drawRing(ring: [number, number][], fill: string, stroke: string, lineWidth = 1) {
      if (ring.length < 3) return;
      ctx.beginPath();
      ring.forEach(([lon, lat], i) => {
        const pt = projectPoint(lat, lon, width, height);
        if (i === 0) ctx.moveTo(pt.x, pt.y);
        else ctx.lineTo(pt.x, pt.y);
      });
      ctx.closePath();
      ctx.fillStyle = fill;
      ctx.fill();
      ctx.strokeStyle = stroke;
      ctx.lineWidth = lineWidth;
      ctx.stroke();
    }

    if (spec.region === "india") {
      geoOutlines.india_neighbors.forEach((ring) =>
        drawRing(ring, "#f1f5f9", "#cbd5e1", 0.9),
      );
      geoOutlines.india.forEach((ring) =>
        drawRing(ring, "#fefce8", "#78350f", 1.6),
      );
    } else {
      geoOutlines.world.forEach((ring) =>
        drawRing(ring, "#fefce8", "#94a3b8", 1.0),
      );
    }

    // Highlighted Map Zones (Soils, Empires, Climate Regions)
    spec.zones.forEach((z) => {
      if (z.points.length < 3) return;
      const color = COLOR_HEX[z.color] || COLOR_HEX.emerald;
      ctx.beginPath();
      let sumX = 0;
      let sumY = 0;
      z.points.forEach((p, idx) => {
        const pt = projectPoint(p.lat, p.lon, width, height);
        sumX += pt.x;
        sumY += pt.y;
        if (idx === 0) ctx.moveTo(pt.x, pt.y);
        else ctx.lineTo(pt.x, pt.y);
      });
      ctx.closePath();
      ctx.fillStyle = `${color}30`;
      ctx.fill();
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.6;
      ctx.setLineDash([4, 3]);
      ctx.stroke();
      ctx.setLineDash([]);

      if (!quizHideLabels) {
        ctx.fillStyle = "#0f172a";
        ctx.font = "700 10px system-ui, sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(z.label, sumX / z.points.length, sumY / z.points.length);
      }
    });

    // Routes (Marches, Rivers, Rail Corridors, Trade Links)
    spec.routes.forEach((r) => {
      if (r.points.length < 2) return;
      const color = COLOR_HEX[r.color] || COLOR_HEX.orange;
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.6;
      ctx.setLineDash([7, 4]);
      ctx.beginPath();
      r.points.forEach((p, i) => {
        const pt = projectPoint(p.lat, p.lon, width, height);
        if (i === 0) ctx.moveTo(pt.x, pt.y);
        else ctx.lineTo(pt.x, pt.y);
      });
      ctx.stroke();
      ctx.setLineDash([]);
    });

    // Markers (Interactive clickable pins)
    visibleMarkers.forEach((m, idx) => {
      const pt = projectPoint(m.lat, m.lon, width, height);
      const isSelected = activeMarker?.marker_id === m.marker_id;
      if (isSelected) {
        ctx.fillStyle = "rgba(234, 88, 12, 0.22)";
        ctx.beginPath();
        ctx.arc(pt.x, pt.y, 15, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.fillStyle = isSelected ? "#ea580c" : "#6d28d9";
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, isSelected ? 7.5 : 6, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 2;
      ctx.stroke();

      // Number badge or name label
      ctx.font = "700 10px ui-sans-serif, system-ui, sans-serif";
      const text = quizHideLabels ? `#${idx + 1}` : m.label;
      const padX = 5;
      const wText = ctx.measureText(text).width + padX * 2;
      const lx = pt.x - wText / 2;
      const ly = pt.y - 24;
      ctx.fillStyle = isSelected ? "#0f172a" : "rgba(255, 255, 255, 0.92)";
      ctx.fillRect(lx, ly, wText, 16);
      ctx.strokeStyle = isSelected ? "#ea580c" : "#cbd5e1";
      ctx.lineWidth = 1;
      ctx.strokeRect(lx, ly, wText, 16);
      ctx.fillStyle = isSelected ? "#ffffff" : "#0f172a";
      ctx.textAlign = "center";
      ctx.fillText(text, pt.x, ly + 11.5);
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [spec, camera, visibleMarkers, activeMarker, quizHideLabels]);

  function handleMouseDown(e: ReactMouseEvent<HTMLCanvasElement>) {
    if (animRef.current) cancelAnimationFrame(animRef.current);
    setAutoTour(false);
    dragRef.current = {
      active: true,
      moved: false,
      startX: e.clientX,
      startY: e.clientY,
      startLon: camera.centerLon,
      startLat: camera.centerLat,
    };
  }

  function handleMouseMove(e: ReactMouseEvent<HTMLCanvasElement>) {
    if (!dragRef.current.active) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const dx = e.clientX - dragRef.current.startX;
    const dy = e.clientY - dragRef.current.startY;
    if (Math.hypot(dx, dy) > 4) dragRef.current.moved = true;
    const { pxPerDegLon, pxPerDegLat } = getScaleParams(canvas.clientWidth || 640, canvas.clientHeight || 340);
    setCamera((prev) => ({
      ...prev,
      centerLon: Math.max(-180, Math.min(180, dragRef.current.startLon - dx / pxPerDegLon)),
      centerLat: Math.max(-80, Math.min(82, dragRef.current.startLat + dy / pxPerDegLat)),
    }));
  }

  function handleMouseUp(e: ReactMouseEvent<HTMLCanvasElement>) {
    const wasClick = !dragRef.current.moved;
    dragRef.current.active = false;
    if (!wasClick || !canvasRef.current) return;

    const rect = canvasRef.current.getBoundingClientRect();
    const clickX = e.clientX - rect.left;
    const clickY = e.clientY - rect.top;
    let bestIdx = -1;
    let bestDist = 24;
    visibleMarkers.forEach((m, idx) => {
      const pt = projectPoint(m.lat, m.lon, rect.width, rect.height);
      const d = Math.hypot(pt.x - clickX, pt.y - clickY);
      if (d < bestDist) {
        bestDist = d;
        bestIdx = idx;
      }
    });
    if (bestIdx >= 0) focusMarker(bestIdx);
  }

  function handleWheel(e: ReactWheelEvent<HTMLCanvasElement>) {
    e.preventDefault();
    setAutoTour(false);
    setCamera((prev) => ({
      ...prev,
      zoom: Math.max(0.75, Math.min(7.5, prev.zoom * (e.deltaY > 0 ? 0.88 : 1.14))),
    }));
  }

  function resetMap() {
    setAutoTour(false);
    animateCameraTo(
      spec.region === "india" ? spec.center_lon || 79.0 : spec.center_lon || 10.0,
      spec.region === "india" ? spec.center_lat || 22.5 : spec.center_lat || 20.0,
      Math.max(0.75, spec.initial_zoom || 1.0),
    );
  }

  return (
    <div className="space-y-3 rounded-2xl border border-sky-200 bg-white/95 p-3.5 shadow-xs">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            <span className="inline-flex items-center gap-1 rounded-md bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-900">
              <Navigation className="h-3 w-3" /> Interactive {spec.region === "india" ? "India" : "World"} Map
            </span>
            <h4 className="text-sm font-extrabold text-slate-900">{spec.title}</h4>
          </div>
          <p className="mt-0.5 text-[11px] text-slate-500">
            Drag anywhere to move · Scroll to zoom · Click any pin or use Story Tour to explore locations
          </p>
        </div>

        <button
          type="button"
          onClick={() => setQuizHideLabels((v) => !v)}
          className={`inline-flex items-center gap-1.5 rounded-xl border px-2.5 py-1 text-[11px] font-bold transition ${
            quizHideLabels
              ? "border-amber-300 bg-amber-100 text-amber-950"
              : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
          }`}
        >
          {quizHideLabels ? <Eye className="h-3.5 w-3.5" /> : <EyeOff className="h-3.5 w-3.5" />}
          {quizHideLabels ? "Reveal Map Names" : "Quiz Yourself (Hide Names)"}
        </button>
      </div>

      {/* Category Pills & Story Tour Bar */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          {categories.map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => {
                setSelectedCategory(cat);
                setActiveMarkerIdx(0);
              }}
              className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold transition ${
                selectedCategory === cat
                  ? "bg-violet-600 text-white"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200"
              }`}
            >
              {cat}
            </button>
          ))}
        </div>

        {visibleMarkers.length > 0 && (
          <div className="flex items-center gap-1 rounded-xl border border-slate-200 bg-slate-50 p-0.5 text-[11px] font-bold">
            <button
              type="button"
              onClick={() => focusMarker(activeMarkerIdx - 1)}
              className="rounded-lg p-1 text-slate-700 hover:bg-white"
              title="Previous location"
            >
              <ChevronLeft className="h-3.5 w-3.5" />
            </button>
            <span className="px-2 text-slate-700">
              Pin {activeMarkerIdx + 1} / {visibleMarkers.length}
            </span>
            <button
              type="button"
              onClick={() => focusMarker(activeMarkerIdx + 1)}
              className="rounded-lg p-1 text-slate-700 hover:bg-white"
              title="Next location"
            >
              <ChevronRight className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setAutoTour((t) => !t)}
              className={`inline-flex items-center gap-1 rounded-lg px-2 py-0.5 ${
                autoTour ? "bg-orange-600 text-white" : "bg-white text-slate-800 hover:bg-slate-100"
              }`}
            >
              {autoTour ? <Pause className="h-3 w-3" /> : <Play className="h-3 w-3" />}
              {autoTour ? "Pause" : "Tour"}
            </button>
          </div>
        )}
      </div>

      {/* Interactive Movable Canvas */}
      <div className="relative overflow-hidden rounded-xl border border-sky-200 bg-sky-50">
        <canvas
          ref={canvasRef}
          onMouseDown={handleMouseDown}
          onMouseMove={handleMouseMove}
          onMouseUp={handleMouseUp}
          onMouseLeave={() => {
            dragRef.current.active = false;
          }}
          onWheel={handleWheel}
          className="h-72 w-full cursor-grab active:cursor-grabbing"
        />

        {/* Floating Zoom/Reset Controls */}
        <div className="absolute right-2.5 top-2.5 flex flex-col gap-1 rounded-xl border border-slate-200/90 bg-white/95 p-1 shadow-sm">
          <button
            type="button"
            onClick={() => setCamera((p) => ({ ...p, zoom: Math.min(7.5, p.zoom * 1.3) }))}
            className="rounded-lg p-1 text-slate-700 hover:bg-slate-100"
            title="Zoom in"
          >
            <Plus className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => setCamera((p) => ({ ...p, zoom: Math.max(0.75, p.zoom / 1.3) }))}
            className="rounded-lg p-1 text-slate-700 hover:bg-slate-100"
            title="Zoom out"
          >
            <Minus className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={resetMap}
            className="rounded-lg p-1 text-slate-700 hover:bg-slate-100"
            title="Reset view"
          >
            <RotateCcw className="h-3.5 w-3.5" />
          </button>
        </div>

        {/* Zoom Level HUD */}
        <div className="pointer-events-none absolute bottom-2 left-2.5 rounded-lg bg-slate-900/80 px-2 py-0.5 font-mono text-[10px] text-white">
          Zoom {camera.zoom.toFixed(1)}x · Center ({camera.centerLat.toFixed(1)}°, {camera.centerLon.toFixed(1)}°)
        </div>
      </div>

      {/* Selected Pin Spotlight + Quick Pin Jump Chips */}
      {activeMarker && (
        <div className="rounded-xl border border-violet-200 bg-violet-50/70 p-3 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-1.5 font-extrabold text-violet-950">
              <MapPin className="h-3.5 w-3.5 text-orange-600" />
              {quizHideLabels ? `Pin #${activeMarkerIdx + 1} — Answer: ${activeMarker.label}` : activeMarker.label}
            </div>
            <span className="rounded-full bg-white px-2 py-0.5 font-mono text-[10px] font-bold text-slate-600">
              {activeMarker.category} · {activeMarker.lat.toFixed(2)}°N, {activeMarker.lon.toFixed(2)}°E
            </span>
          </div>
          <p className="mt-1 text-slate-700">{activeMarker.description}</p>
          {activeMarker.exam_significance && (
            <p className="mt-1 text-[11px] font-semibold text-emerald-900">
              <strong>Board Exam Point:</strong> {activeMarker.exam_significance}
            </p>
          )}
        </div>
      )}

      {visibleMarkers.length > 1 && (
        <div className="flex flex-wrap gap-1.5">
          {visibleMarkers.map((m, idx) => (
            <button
              key={m.marker_id}
              type="button"
              onClick={() => focusMarker(idx)}
              className={`rounded-lg border px-2 py-1 text-[11px] font-semibold transition ${
                activeMarkerIdx === idx
                  ? "border-orange-500 bg-orange-50 text-orange-900"
                  : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              {quizHideLabels ? `Pin #${idx + 1}` : m.label}
            </button>
          ))}
        </div>
      )}

      {spec.study_tip && (
        <div className="rounded-xl border border-amber-200 bg-amber-50/70 px-3 py-1.5 text-[11px] text-amber-950">
          <strong>Map Memory Tip:</strong> {spec.study_tip}
        </div>
      )}
    </div>
  );
}

"use client";

import {
  ChevronDown,
  ChevronUp,
  Download,
  FileCheck2,
  Image as ImageIcon,
  MoveHorizontal,
  Sparkles,
} from "lucide-react";
import { useMemo, useRef, useState } from "react";

import {
  resolveExportUrl,
  type ExtractedQuestionItem,
  type XeroxPdfResponse,
} from "@/lib/api-client";

interface XeroxSplitComparisonProps {
  xerox: XeroxPdfResponse;
  questions: ExtractedQuestionItem[];
}

export function XeroxSplitComparison({ xerox, questions }: XeroxSplitComparisonProps) {
  const [sliderPct, setSliderPct] = useState<number>(44);
  const [activePage, setActivePage] = useState<number>(1);
  const [questionsOpen, setQuestionsOpen] = useState<boolean>(true);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const draggingRef = useRef<boolean>(false);

  const activePreview = useMemo(() => {
    const match = xerox.page_previews?.find((p) => p.page_number === activePage);
    if (match) return match;
    return {
      page_number: 1,
      before_url: xerox.before_preview_url,
      after_url: xerox.after_preview_url,
    };
  }, [xerox, activePage]);

  const beforeSrc = resolveExportUrl(activePreview.before_url) ?? activePreview.before_url;
  const afterSrc = resolveExportUrl(activePreview.after_url) ?? activePreview.after_url;
  const downloadPdfUrl = resolveExportUrl(xerox.xerox_pdf_url) ?? xerox.xerox_pdf_url;

  const groupedByUnit = useMemo(() => {
    const map = new Map<string, ExtractedQuestionItem[]>();
    for (const q of questions) {
      const unitKey = q.unit?.trim() || "General";
      const list = map.get(unitKey) ?? [];
      list.push(q);
      map.set(unitKey, list);
    }
    return Array.from(map.entries());
  }, [questions]);

  function updateFromClientX(clientX: number) {
    const el = containerRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    if (rect.width <= 0) return;
    const pct = ((clientX - rect.left) / rect.width) * 100;
    setSliderPct(Math.max(6, Math.min(94, pct)));
  }

  return (
    <div className="space-y-2.5 rounded-2xl border border-emerald-200/90 bg-white/95 p-3 shadow-xs">
      {/* Header Stats & Xerox Download */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-0.5 text-[10px] font-extrabold text-emerald-800">
            <Sparkles className="h-3 w-3" />
            Xerox Crisp Mode
          </span>
          <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-800">
            {xerox.xerox_size_kb} KB · Crisp
            {xerox.compression_saved_pct > 0 ? ` (−${xerox.compression_saved_pct}%)` : ""}
          </span>
          <span className="text-[10px] font-medium text-slate-500">
            Raw {xerox.raw_size_kb} KB · {xerox.page_count}p
          </span>
        </div>

        <a
          href={downloadPdfUrl}
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-2.5 py-1 text-[11px] font-bold text-white shadow-xs transition hover:bg-emerald-700"
        >
          <Download className="h-3 w-3" />
          Download Xerox PDF
        </a>
      </div>

      {/* Multi-page quick switcher */}
      {xerox.page_previews && xerox.page_previews.length > 1 && (
        <div className="flex flex-wrap items-center gap-1">
          <span className="text-[10px] font-bold text-slate-500">Compare Page:</span>
          {xerox.page_previews.map((p) => (
            <button
              key={p.page_number}
              type="button"
              onClick={() => setActivePage(p.page_number)}
              className={`rounded-lg px-2 py-0.5 text-[10px] font-bold transition ${
                activePage === p.page_number
                  ? "bg-emerald-600 text-white"
                  : "border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100"
              }`}
            >
              P{p.page_number}
            </button>
          ))}
        </div>
      )}

      {/* Draggable Campus iQ-style Before/After Split Comparison Slider */}
      <div
        ref={containerRef}
        onPointerDown={(e) => {
          draggingRef.current = true;
          (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
          updateFromClientX(e.clientX);
        }}
        onPointerMove={(e) => {
          if (!draggingRef.current) return;
          updateFromClientX(e.clientX);
        }}
        onPointerUp={() => {
          draggingRef.current = false;
        }}
        onPointerCancel={() => {
          draggingRef.current = false;
        }}
        className="relative h-64 w-full cursor-ew-resize select-none overflow-hidden rounded-xl border border-slate-200 bg-slate-100 sm:h-72"
      >
        {/* Base Layer: After (Crisp White Xeroxed Page) */}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={afterSrc}
          alt="Xeroxed crisp page"
          draggable={false}
          className="pointer-events-none absolute inset-0 h-full w-full bg-white object-contain"
        />

        {/* Left Clipped Layer: Before (Raw Photo) */}
        <div
          className="pointer-events-none absolute inset-0 overflow-hidden"
          style={{ clipPath: `inset(0 ${100 - sliderPct}% 0 0)` }}
        >
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={beforeSrc}
            alt="Raw uploaded photo"
            draggable={false}
            className="h-full w-full object-contain"
          />
        </div>

        {/* Left & Right Corner Badges */}
        <span className="pointer-events-none absolute top-2 left-2 rounded-md bg-slate-900/80 px-2 py-0.5 font-mono text-[9px] font-extrabold tracking-wide text-amber-200 uppercase shadow-xs">
          RAW PHOTO
        </span>
        <span className="pointer-events-none absolute top-2 right-2 rounded-full bg-emerald-100/95 px-2.5 py-0.5 text-[10px] font-extrabold text-emerald-900 shadow-xs">
          {xerox.xerox_size_kb} KB • Crisp
        </span>

        {/* Center Draggable Divider */}
        <div
          className="pointer-events-none absolute inset-y-0 w-0.5 bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.75)]"
          style={{ left: `${sliderPct}%` }}
        >
          <div className="absolute top-1/2 left-1/2 flex h-8 w-8 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border-2 border-white bg-emerald-600 text-white shadow-md">
            <MoveHorizontal className="h-4 w-4" />
          </div>
        </div>
      </div>

      <p className="text-center text-[10px] font-medium text-slate-500">
        Drag the center handle left or right · Shadows removed &amp; printed diagrams isolated
      </p>

      {/* Collapsible Sequential Question Checklist */}
      {questions.length > 0 && (
        <div className="rounded-xl border border-slate-200/90 bg-slate-50/75">
          <button
            type="button"
            onClick={() => setQuestionsOpen((prev) => !prev)}
            className="flex w-full items-center justify-between px-3 py-2 text-left text-xs font-extrabold text-slate-800"
          >
            <span className="inline-flex items-center gap-1.5">
              <FileCheck2 className="h-4 w-4 text-emerald-600" />
              Extracted Questions Detected ({questions.length} Questions)
            </span>
            {questionsOpen ? (
              <ChevronUp className="h-4 w-4 text-slate-500" />
            ) : (
              <ChevronDown className="h-4 w-4 text-slate-500" />
            )}
          </button>

          {questionsOpen && (
            <div className="max-h-56 space-y-2 overflow-y-auto border-t border-slate-200/80 px-3 py-2">
              {groupedByUnit.map(([unitName, items]) => (
                <div key={unitName} className="space-y-1">
                  <div className="text-[10px] font-extrabold tracking-wider text-violet-700 uppercase">
                    {unitName} ({items.length})
                  </div>
                  <div className="space-y-1">
                    {items.map((q) => (
                      <div
                        key={`${q.question_number}-${q.page_number}`}
                        className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-[11px]"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-1">
                          <span className="font-extrabold text-slate-900">
                            {q.question_number}
                          </span>
                          <div className="flex items-center gap-1">
                            <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[9px] font-bold text-slate-700">
                              {q.topic_tag}
                            </span>
                            {q.marks > 0 && (
                              <span className="rounded bg-violet-100 px-1.5 py-0.5 text-[9px] font-bold text-violet-800">
                                {q.marks}M
                              </span>
                            )}
                            {q.has_diagram && (
                              <span className="inline-flex items-center gap-0.5 rounded bg-sky-100 px-1.5 py-0.5 text-[9px] font-bold text-sky-800">
                                <ImageIcon className="h-2.5 w-2.5" />
                                Fig
                              </span>
                            )}
                          </div>
                        </div>
                        <p className="mt-0.5 line-clamp-2 text-[10px] leading-snug text-slate-600">
                          {q.question_text}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

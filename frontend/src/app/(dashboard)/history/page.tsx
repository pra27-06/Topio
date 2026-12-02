"use client";

import { Download, FileText, FolderClock, Image as ImageIcon, Presentation } from "lucide-react";
import { useEffect, useState } from "react";

import { loadHistoryItems, resolveExportUrl, type HistoryItem } from "@/lib/api-client";

export default function LibraryHistoryPage() {
  const [items, setItems] = useState<HistoryItem[]>([]);

  useEffect(() => {
    setItems(loadHistoryItems());
  }, []);

  return (
    <div className="glass-card p-5">
      <div className="mb-4 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-100 text-sky-700">
            <FolderClock className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-base font-extrabold text-slate-900">
              Generation Library &amp; Cached Exports
            </h1>
            <p className="text-xs text-slate-500">
              Re-download your generated PDFs, editable PPTX decks, and 9:16 Cheat Sheets
            </p>
          </div>
        </div>
      </div>

      {items.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-200 bg-white/60 py-14 text-center text-xs text-slate-500">
          No generated documents yet in this session. Head to <strong>Generate</strong> to upload
          PDFs and create your first export.
        </div>
      ) : (
        <div className="space-y-2.5">
          {items.map((item) => {
            const pdfHref = resolveExportUrl(item.exports.pdf_url);
            const pptxHref = resolveExportUrl(item.exports.pptx_url);
            const pngHref = resolveExportUrl(item.exports.png_url);
            return (
              <div
                key={item.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-white/90 bg-white/85 px-4 py-3 shadow-xs"
              >
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="rounded-full bg-violet-100 px-2 py-0.5 text-[10px] font-bold text-violet-800">
                      {item.output_kind}
                    </span>
                    <span className="rounded-full bg-sky-100 px-2 py-0.5 text-[10px] font-bold text-sky-800">
                      {item.language}
                    </span>
                    {item.cache_hit && (
                      <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800">
                        Cache Hit
                      </span>
                    )}
                  </div>
                  <div className="mt-1 truncate text-sm font-bold text-slate-900">{item.title}</div>
                  <div className="text-[11px] text-slate-500">
                    {item.subject} · {new Date(item.created_at).toLocaleString()}
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  {pdfHref && (
                    <a
                      href={pdfHref}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-xl bg-violet-600 px-3 py-1.5 text-xs font-bold text-white hover:bg-violet-700"
                    >
                      <FileText className="h-3.5 w-3.5" /> PDF <Download className="h-3 w-3" />
                    </a>
                  )}
                  {pptxHref && (
                    <a
                      href={pptxHref}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-xl bg-sky-600 px-3 py-1.5 text-xs font-bold text-white hover:bg-sky-700"
                    >
                      <Presentation className="h-3.5 w-3.5" /> PPTX <Download className="h-3 w-3" />
                    </a>
                  )}
                  {pngHref && (
                    <a
                      href={pngHref}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-xl bg-pink-600 px-3 py-1.5 text-xs font-bold text-white hover:bg-pink-700"
                    >
                      <ImageIcon className="h-3.5 w-3.5" /> 9:16 PNG <Download className="h-3 w-3" />
                    </a>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

"use client";

import { Download, FileSpreadsheet, FileText, Image as ImageIcon, Presentation } from "lucide-react";

import { MathText } from "@/components/workspace/MathText";
import { resolveExportUrl, type ExportUrls } from "@/lib/api-client";
import type { CheatSheetDocument } from "@/lib/schemas";

interface ExportAndPreviewPanelProps {
  exports: ExportUrls | null;
  cheatSheetDoc: CheatSheetDocument | null;
  hasPdfs: boolean;
  generating: boolean;
  onQuickGenerateCheatSheet: () => void;
}

export function ExportAndPreviewPanel({
  exports,
  cheatSheetDoc,
  hasPdfs,
  generating,
  onQuickGenerateCheatSheet,
}: ExportAndPreviewPanelProps) {
  const pdfHref = resolveExportUrl(exports?.pdf_url);
  const pptxHref = resolveExportUrl(exports?.pptx_url);
  const pngHref = resolveExportUrl(exports?.png_url);

  return (
    <div className="space-y-4">
      {/* One-Click Export Action Bar */}
      <div className="glass-card p-4">
        <h2 className="mb-3 text-sm font-bold text-slate-900">One-Click Exports</h2>
        <div className="grid gap-2">
          <a
            href={pdfHref || "#"}
            target={pdfHref ? "_blank" : undefined}
            rel="noreferrer"
            aria-disabled={!pdfHref}
            onClick={(e) => {
              if (!pdfHref) e.preventDefault();
            }}
            className={`flex items-center justify-between rounded-xl px-3.5 py-2.5 text-xs font-bold transition ${
              pdfHref
                ? "bg-violet-600 text-white shadow-xs hover:bg-violet-700"
                : "cursor-not-allowed bg-slate-100 text-slate-400"
            }`}
          >
            <span className="inline-flex items-center gap-2">
              <FileText className="h-4 w-4" /> Export PDF (Print-Ready)
            </span>
            <Download className="h-3.5 w-3.5" />
          </a>

          <a
            href={pptxHref || "#"}
            target={pptxHref ? "_blank" : undefined}
            rel="noreferrer"
            aria-disabled={!pptxHref}
            onClick={(e) => {
              if (!pptxHref) e.preventDefault();
            }}
            className={`flex items-center justify-between rounded-xl px-3.5 py-2.5 text-xs font-bold transition ${
              pptxHref
                ? "bg-sky-600 text-white shadow-xs hover:bg-sky-700"
                : "cursor-not-allowed bg-slate-100 text-slate-400"
            }`}
          >
            <span className="inline-flex items-center gap-2">
              <Presentation className="h-4 w-4" /> Export PPTX (Editable)
            </span>
            <Download className="h-3.5 w-3.5" />
          </a>

          <a
            href={pngHref || "#"}
            target={pngHref ? "_blank" : undefined}
            rel="noreferrer"
            aria-disabled={!pngHref}
            onClick={(e) => {
              if (!pngHref) e.preventDefault();
            }}
            className={`flex items-center justify-between rounded-xl px-3.5 py-2.5 text-xs font-bold transition ${
              pngHref
                ? "bg-pink-600 text-white shadow-xs hover:bg-pink-700"
                : "cursor-not-allowed bg-slate-100 text-slate-400"
            }`}
          >
            <span className="inline-flex items-center gap-2">
              <ImageIcon className="h-4 w-4" /> Save A4 Sheet PNG
            </span>
            <Download className="h-3.5 w-3.5" />
          </a>
        </div>
      </div>

      {/* Floating A4 Vertical Revision Poster Preview */}
      <div className="glass-card border-pink-200/80 bg-[#FCE7F3]/55 p-4">
        <div className="mb-2.5 flex items-center justify-between">
          <div className="inline-flex items-center gap-1.5 text-xs font-extrabold text-pink-950">
            <FileSpreadsheet className="h-4 w-4 text-pink-600" />
            A4 Vertical Poster
          </div>
          <span className="rounded-full bg-white/90 px-2 py-0.5 text-[10px] font-bold text-pink-800">
            Full Page A4
          </span>
        </div>

        <div className="mx-auto aspect-[210/297] w-full max-w-[290px] overflow-y-auto rounded-2xl border-2 border-slate-300 bg-white p-2.5 text-[10px] leading-snug text-slate-800 shadow-lg">
          {pngHref ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={pngHref}
              alt="A4 Vertical Cheat Sheet Preview"
              className="h-full w-full rounded-lg object-contain"
            />
          ) : cheatSheetDoc ? (
            <div className="space-y-2">
              <div className="border-b-2 border-violet-600 pb-1">
                <div className="text-[9px] font-bold uppercase text-violet-700">
                  {cheatSheetDoc.subject}
                </div>
                <div className="text-xs font-extrabold text-slate-900">{cheatSheetDoc.title}</div>
              </div>
              {cheatSheetDoc.topic_revisions && cheatSheetDoc.topic_revisions.length > 0 && (
                <div className="rounded-lg bg-violet-50 p-1.5">
                  <div className="font-bold text-violet-900">
                    All Topics ({cheatSheetDoc.topic_revisions.length})
                  </div>
                  {cheatSheetDoc.topic_revisions.map((t, i) => (
                    <div key={i} className="mt-1">
                      <span className="font-semibold">
                        {i + 1}. {t.topic_name}:
                      </span>{" "}
                      {t.summary_points.slice(0, 2).join(" • ")}
                    </div>
                  ))}
                </div>
              )}
              {cheatSheetDoc.formula_cards.length > 0 && (
                <div className="rounded-lg bg-amber-50 p-1.5">
                  <div className="font-bold text-amber-900">Key Formulas</div>
                  {cheatSheetDoc.formula_cards.slice(0, 4).map((f, i) => (
                    <div key={i} className="mt-1">
                      <span className="font-semibold">{f.name}:</span>{" "}
                      <MathText text={f.latex} />
                    </div>
                  ))}
                </div>
              )}
              <div>
                <div className="font-bold text-violet-800">Definitions</div>
                <ul className="list-disc pl-3.5">
                  {cheatSheetDoc.key_definitions.slice(0, 4).map((d, i) => (
                    <li key={i}>
                      <strong>{d.term}:</strong> {d.concise_definition}
                    </li>
                  ))}
                </ul>
              </div>
              <div>
                <div className="font-bold text-sky-800">High-Yield Points</div>
                <ul className="list-disc pl-3.5">
                  {cheatSheetDoc.high_yield_points.slice(0, 4).map((p, i) => (
                    <li key={i}>{p}</li>
                  ))}
                </ul>
              </div>
            </div>
          ) : (
            <div className="flex h-full flex-col items-center justify-center gap-2 text-center text-slate-500">
              <FileSpreadsheet className="h-8 w-8 text-pink-300" />
              <p className="px-2 text-[11px] font-medium">
                Full-page vertical A4 colorful revision poster in Simple English.
              </p>
              <button
                type="button"
                disabled={!hasPdfs || generating}
                onClick={onQuickGenerateCheatSheet}
                className={`rounded-xl px-3 py-1.5 text-[11px] font-bold text-white transition ${
                  hasPdfs && !generating
                    ? "bg-pink-600 hover:bg-pink-700"
                    : "cursor-not-allowed bg-slate-300"
                }`}
              >
                Generate A4 Cheat Sheet
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

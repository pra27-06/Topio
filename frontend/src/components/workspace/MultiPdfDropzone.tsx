"use client";

import { FileText, Image as ImageIcon, Loader2, UploadCloud, X } from "lucide-react";
import { useRef, useState, type DragEvent } from "react";

import { ingestPdfs, type IngestResponse } from "@/lib/api-client";

interface MultiPdfDropzoneProps {
  ingestResult: IngestResponse | null;
  onIngestComplete: (res: IngestResponse | null) => void;
}

export function MultiPdfDropzone({ ingestResult, onIngestComplete }: MultiPdfDropzoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleFiles(fileList: FileList | null) {
    if (!fileList || fileList.length === 0) return;
    const pdfs = Array.from(fileList).filter(
      (f) => f.type === "application/pdf" || f.name.toLowerCase().endsWith(".pdf"),
    );
    if (pdfs.length === 0) {
      setError("Please select valid PDF files.");
      return;
    }

    setError(null);
    setUploading(true);
    try {
      const res = await ingestPdfs(pdfs);
      onIngestComplete(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to process PDFs.");
    } finally {
      setUploading(false);
    }
  }

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragging(false);
    void handleFiles(e.dataTransfer.files);
  }

  return (
    <div className="glass-card p-4">
      <div className="mb-2.5 flex items-center justify-between">
        <h2 className="text-sm font-bold text-slate-900">1. Multi-PDF Source Upload</h2>
        {ingestResult && (
          <span className="inline-flex items-center gap-1 rounded-full bg-sky-100 px-2.5 py-0.5 text-[11px] font-bold text-sky-800">
            <ImageIcon className="h-3 w-3" />
            {ingestResult.diagrams.length} Diagrams Cropped
          </span>
        )}
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        className={`cursor-pointer rounded-xl border-2 border-dashed p-4 text-center transition ${
          dragging
            ? "border-violet-500 bg-violet-50/80"
            : "border-violet-200 bg-white/60 hover:border-violet-400 hover:bg-violet-50/40"
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          multiple
          accept="application/pdf,.pdf"
          className="hidden"
          onChange={(e) => void handleFiles(e.target.files)}
        />
        {uploading ? (
          <div className="flex flex-col items-center gap-1.5 py-2 text-violet-700">
            <Loader2 className="h-6 w-6 animate-spin" />
            <span className="text-xs font-semibold">
              Extracting text &amp; cropping textbook diagrams...
            </span>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-1 py-1">
            <UploadCloud className="h-6 w-6 text-violet-500" />
            <p className="text-xs font-bold text-slate-800">
              Drop 1 or more textbook / syllabus PDFs
            </p>
            <p className="text-[11px] text-slate-500">
              Combine chapters for one test or set of notes
            </p>
          </div>
        )}
      </div>

      {error && (
        <p className="mt-2 rounded-lg bg-rose-50 px-3 py-1.5 text-xs font-medium text-rose-700">
          {error}
        </p>
      )}

      {ingestResult && (
        <div className="mt-3 space-y-1.5">
          <div className="flex items-center justify-between text-[11px] font-semibold text-slate-500">
            <span>{ingestResult.pdf_count} PDF(s) Ready</span>
            <button
              type="button"
              onClick={() => onIngestComplete(null)}
              className="inline-flex items-center gap-0.5 text-slate-500 hover:text-rose-600"
            >
              <X className="h-3 w-3" /> Clear
            </button>
          </div>
          {ingestResult.documents.map((doc) => (
            <div
              key={doc.sha256_hash}
              className="flex items-center justify-between rounded-xl border border-slate-200/80 bg-white/85 px-3 py-2 text-xs"
            >
              <div className="flex min-w-0 items-center gap-2">
                <FileText className="h-4 w-4 shrink-0 text-violet-600" />
                <div className="min-w-0">
                  <p className="truncate font-semibold text-slate-800">{doc.filename}</p>
                  <p className="truncate text-[11px] text-slate-500">{doc.chapter_title}</p>
                </div>
              </div>
              <span className="ml-2 shrink-0 rounded-md bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-600">
                {doc.page_count}p
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

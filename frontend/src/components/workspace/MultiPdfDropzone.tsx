"use client";

import {
  ClipboardList,
  FileText,
  Image as ImageIcon,
  Loader2,
  UploadCloud,
  X,
} from "lucide-react";
import { useRef, useState, type DragEvent } from "react";

import { ingestPdfs, type IngestResponse } from "@/lib/api-client";

interface MultiPdfDropzoneProps {
  ingestResult: IngestResponse | null;
  onIngestComplete: (res: IngestResponse | null) => void;
  syllabusTitle: string;
  setSyllabusTitle: (title: string) => void;
  syllabusText: string;
  setSyllabusText: (text: string) => void;
}

export function MultiPdfDropzone({
  ingestResult,
  onIngestComplete,
  syllabusTitle,
  setSyllabusTitle,
  syllabusText,
  setSyllabusText,
}: MultiPdfDropzoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [sourceTab, setSourceTab] = useState<"pdf" | "syllabus">("pdf");
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const hasPdfs = Boolean(ingestResult && ingestResult.documents.length > 0);
  const hasSyllabus = syllabusText.trim().length >= 10;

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
      <div className="mb-2.5 flex items-center justify-between gap-2">
        <h2 className="text-sm font-bold text-slate-900">1. Source Input (PDF or Syllabus)</h2>
        {ingestResult && (
          <span className="inline-flex items-center gap-1 rounded-full bg-sky-100 px-2 py-0.5 text-[10px] font-bold text-sky-800">
            <ImageIcon className="h-3 w-3" />
            {ingestResult.diagrams.length} Diagrams
          </span>
        )}
      </div>

      {/* Mode Switch: Upload PDFs vs Paste Written Syllabus */}
      <div className="mb-3 grid grid-cols-2 gap-1 rounded-xl bg-slate-100/90 p-1">
        <button
          type="button"
          onClick={() => setSourceTab("pdf")}
          className={`inline-flex items-center justify-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-bold transition ${
            sourceTab === "pdf"
              ? "bg-white text-violet-900 shadow-xs"
              : "text-slate-600 hover:text-slate-900"
          }`}
        >
          <UploadCloud className="h-3.5 w-3.5" />
          Upload PDFs
          {hasPdfs && <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />}
        </button>
        <button
          type="button"
          onClick={() => setSourceTab("syllabus")}
          className={`inline-flex items-center justify-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-bold transition ${
            sourceTab === "syllabus"
              ? "bg-white text-sky-900 shadow-xs"
              : "text-slate-600 hover:text-slate-900"
          }`}
        >
          <ClipboardList className="h-3.5 w-3.5" />
          Written Syllabus
          {hasSyllabus && <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />}
        </button>
      </div>

      {sourceTab === "pdf" ? (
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
                Or switch to Written Syllabus tab to paste text directly
              </p>
            </div>
          )}
        </div>
      ) : (
        <div className="space-y-2.5">
          <div>
            <label className="mb-1 block text-[11px] font-bold text-slate-700">
              Unit / Module Title (Optional)
            </label>
            <input
              type="text"
              value={syllabusTitle}
              onChange={(e) => setSyllabusTitle(e.target.value)}
              placeholder="e.g., Unit 1–3: Operating Systems"
              className="w-full rounded-xl border border-slate-200 bg-white/90 px-3 py-1.5 text-xs font-medium text-slate-900 outline-none focus:border-sky-400 focus:ring-2 focus:ring-sky-100"
            />
          </div>
          <div>
            <div className="mb-1 flex items-center justify-between">
              <label className="text-[11px] font-bold text-slate-700">
                Paste Written Syllabus / Topics
              </label>
              {syllabusText.trim().length > 0 && (
                <button
                  type="button"
                  onClick={() => {
                    setSyllabusTitle("");
                    setSyllabusText("");
                  }}
                  className="inline-flex items-center gap-0.5 text-[11px] font-semibold text-slate-500 hover:text-rose-600"
                >
                  <X className="h-3 w-3" /> Clear
                </button>
              )}
            </div>
            <textarea
              rows={7}
              value={syllabusText}
              onChange={(e) => setSyllabusText(e.target.value)}
              placeholder={
                "Copy & paste your college or school syllabus here...\nExample:\nUnit 1: Process Management, FCFS, SJF, Round Robin Scheduling, Deadlocks.\nUnit 2: Paging, Segmentation, Virtual Memory, Page Replacement."
              }
              className="w-full rounded-xl border border-slate-200 bg-white/90 p-2.5 text-xs leading-relaxed text-slate-900 outline-none focus:border-sky-400 focus:ring-2 focus:ring-sky-100"
            />
            <div className="mt-1 flex items-center justify-between text-[10px] font-medium text-slate-500">
              <span>Generates strictly from these syllabus topics</span>
              <span>
                {hasSyllabus
                  ? "Ready"
                  : `${Math.max(0, 10 - syllabusText.trim().length)} more chars`}
              </span>
            </div>
          </div>
        </div>
      )}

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

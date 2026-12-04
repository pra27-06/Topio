"use client";

import {
  AlertTriangle,
  BookOpenCheck,
  Building2,
  CheckCircle2,
  Download,
  Eye,
  FileCheck2,
  FileSpreadsheet,
  FileText,
  GraduationCap,
  Heart,
  Loader2,
  Lock,
  Maximize2,
  Presentation,
  School,
  ShieldCheck,
  Sparkles,
  Trash2,
  Users,
  Wand2,
  X,
  Zap,
} from "lucide-react";
import { useState } from "react";

import { MathText } from "@/components/workspace/MathText";
import { MultiPdfDropzone } from "@/components/workspace/MultiPdfDropzone";
import { NotesReader } from "@/components/workspace/NotesReader";
import { PaperReader } from "@/components/workspace/PaperReader";
import { PptSlidesReader } from "@/components/workspace/PptSlidesReader";
import { useWorkspace } from "@/components/workspace/WorkspaceProvider";
import {
  appendHistoryItem,
  DEFAULT_BRANDING,
  generateOutput,
  loadBrandingConfig,
  QuotaExceededError,
  resolveExportUrl,
  type GenerateResponse,
  type IngestResponse,
} from "@/lib/api-client";
import type { CheatSheetDocument, OutputKind } from "@/lib/schemas";

const SCHOOL_SUBJECT_PRESETS = ["Science", "Mathematics", "Physics", "Chemistry", "Social Science"];

async function computeTextSha256(text: string): Promise<string> {
  if (typeof window !== "undefined" && window.crypto?.subtle) {
    const encoded = new TextEncoder().encode(text);
    const digest = await window.crypto.subtle.digest("SHA-256", encoded);
    return Array.from(new Uint8Array(digest))
      .map((b) => b.toString(16).padStart(2, "0"))
      .join("");
  }
  let hash = 2166136261;
  for (let i = 0; i < text.length; i += 1) {
    hash ^= text.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  return `fnv1a_${(hash >>> 0).toString(16)}`;
}

export default function WorkspacePage() {
  const {
    mode,
    setMode,
    studioTrack,
    setStudioTrack,
    accountRole,
    language,
    setLanguage,
    outputKind,
    setOutputKind,
    outputView,
    setOutputView,
    setQuotaRemaining,
  } = useWorkspace();

  const [ingestResult, setIngestResult] = useState<IngestResponse | null>(null);
  const [syllabusTitle, setSyllabusTitle] = useState<string>("");
  const [syllabusText, setSyllabusText] = useState<string>("");
  const [classLevel, setClassLevel] = useState<number>(10);
  const [subject, setSubject] = useState<string>("Science");
  const [totalMarks, setTotalMarks] = useState<number>(40);
  const [difficulty, setDifficulty] = useState<"Easy" | "Medium" | "Board-Level">("Board-Level");

  const [generating, setGenerating] = useState(false);
  const [loadingStage, setLoadingStage] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [quotaBlockedMsg, setQuotaBlockedMsg] = useState<string | null>(null);

  const [result, setResult] = useState<GenerateResponse | null>(null);
  const [lastCheatSheet, setLastCheatSheet] = useState<CheatSheetDocument | null>(null);
  const [previewExpanded, setPreviewExpanded] = useState(false);

  const trimmedSyllabus = syllabusText.trim();
  const hasSyllabus = trimmedSyllabus.length >= 10;
  const hasPdfs = Boolean(ingestResult && ingestResult.documents.length > 0);
  const hasSources = hasPdfs || hasSyllabus;

  // Derived active button out of the 4 user-requested options: Notes | PPT | Cheat Sheet | Question Paper
  const activeFormatKey: "notes" | "ppt" | "cheat_sheet" | "question_paper" =
    outputKind === "cheat_sheet"
      ? "cheat_sheet"
      : outputKind === "cbse_paper"
        ? "question_paper"
        : outputView === "ppt"
          ? "ppt"
          : "notes";

  function selectFormat(fmt: "notes" | "ppt" | "cheat_sheet" | "question_paper") {
    if (fmt === "notes") {
      setOutputView("notes");
      setOutputKind(mode === "college_ug" ? "college_notes" : "school_notes");
    } else if (fmt === "ppt") {
      setOutputView("ppt");
      setOutputKind(mode === "college_ug" ? "college_notes" : "school_notes");
    } else if (fmt === "cheat_sheet") {
      setOutputKind("cheat_sheet");
    } else {
      setOutputKind("cbse_paper");
    }
  }

  async function runGeneration(overrideOutputKind?: OutputKind) {
    const targetKind = overrideOutputKind ?? outputKind;
    if (!hasSources) {
      setErrorMsg("Select NCERT chapters, upload PDFs, or paste your written syllabus first.");
      return;
    }

    setErrorMsg(null);
    setQuotaBlockedMsg(null);
    setGenerating(true);
    setLoadingStage("Checking hash cache & quota...");

    try {
      const branding = accountRole === "teacher" ? loadBrandingConfig() : DEFAULT_BRANDING;
      const stageTimer = window.setTimeout(() => {
        setLoadingStage("Generating & rendering PDF/PPTX...");
      }, 900);

      const inputHashes: string[] = ingestResult
        ? ingestResult.documents.map((d) => d.sha256_hash)
        : [];
      const chapters: { name: string; content: string }[] = ingestResult
        ? ingestResult.documents.map((d) => ({
            name: d.chapter_title || d.filename,
            content: d.full_text,
          }))
        : [];

      if (hasSyllabus) {
        const cleanTitle = syllabusTitle.trim() || `${subject.trim() || "Written"} Syllabus`;
        const syllabusHash = await computeTextSha256(`${cleanTitle}\n${trimmedSyllabus}`);
        inputHashes.push(`syllabus_${syllabusHash}`);
        chapters.push({ name: cleanTitle, content: trimmedSyllabus });
      }

      const combinedParts: string[] = [];
      if (ingestResult?.combined_text_for_prompt) {
        combinedParts.push(ingestResult.combined_text_for_prompt);
      }
      if (hasSyllabus) {
        const cleanTitle = syllabusTitle.trim() || `${subject.trim() || "Written"} Syllabus`;
        combinedParts.push(`=== WRITTEN SYLLABUS: ${cleanTitle} ===\n${trimmedSyllabus}`);
      }

      const res = await generateOutput({
        mode,
        class_level: mode === "school_cbse" ? classLevel : null,
        subject: subject.trim() || "General Studies",
        language,
        output_kind: targetKind,
        total_marks: totalMarks,
        difficulty,
        input_pdf_hashes: inputHashes,
        chapters,
        combined_text: combinedParts.join("\n\n"),
        ingestion_diagrams: ingestResult?.diagrams ?? [],
        branding,
      });

      window.clearTimeout(stageTimer);
      setResult(res);
      if (res.payload.document.doc_type === "cheat_sheet") {
        setLastCheatSheet(res.payload.document);
      }
      if (!res.cache_hit) {
        setQuotaRemaining(res.quota_remaining, res.daily_limit);
      }

      appendHistoryItem({
        id: res.job_id || res.request_hash,
        created_at: new Date().toISOString(),
        title: res.payload.meta.title,
        subject: res.payload.meta.subject,
        mode,
        output_kind: targetKind,
        language: res.payload.meta.language,
        cache_hit: res.cache_hit,
        job_id: res.job_id,
        exports: res.exports,
      });
    } catch (err) {
      if (err instanceof QuotaExceededError) {
        setQuotaBlockedMsg(err.message);
      } else {
        setErrorMsg(err instanceof Error ? err.message : "Failed to generate content.");
      }
    } finally {
      setGenerating(false);
      setLoadingStage("");
    }
  }

  const activeDoc = result?.payload.document;
  const pdfHref = resolveExportUrl(result?.exports.pdf_url);
  const pptxHref = resolveExportUrl(result?.exports.pptx_url);
  const pngHref = resolveExportUrl(result?.exports.png_url);
  const isCheatSheet = activeFormatKey === "cheat_sheet";

  const previewBody =
    result && activeDoc ? (
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200/70 pb-2.5">
          <div className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600">
            <BookOpenCheck className="h-4 w-4 text-violet-600" />
            <span>Generated via {result.payload.meta.model_used}</span>
          </div>
          {result.cache_hit && (
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-800">
              <CheckCircle2 className="h-3.5 w-3.5" />
              Cache Hit · ₹0 Cost · 0 Credits Used
            </span>
          )}
        </div>

        {/* Export Action Pills */}
        {(pdfHref || pptxHref || pngHref) && (
          <div className="flex flex-wrap gap-2">
            {pdfHref && (
              <a
                href={pdfHref}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-xl bg-violet-600 px-3 py-1.5 text-xs font-bold text-white shadow-xs transition hover:bg-violet-700"
              >
                <FileText className="h-3.5 w-3.5" />
                Download PDF
                <Download className="h-3 w-3" />
              </a>
            )}
            {pptxHref && (
              <a
                href={pptxHref}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3 py-1.5 text-xs font-bold text-white shadow-xs transition hover:bg-indigo-700"
              >
                <Presentation className="h-3.5 w-3.5" />
                Download PPTX
                <Download className="h-3 w-3" />
              </a>
            )}
            {pngHref && (
              <a
                href={pngHref}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-xl bg-pink-600 px-3 py-1.5 text-xs font-bold text-white shadow-xs transition hover:bg-pink-700"
              >
                <FileSpreadsheet className="h-3.5 w-3.5" />
                Save Cheat Sheet PNG
                <Download className="h-3 w-3" />
              </a>
            )}
          </div>
        )}

        {activeDoc.doc_type === "cbse_paper" ? (
          <PaperReader doc={activeDoc} branding={result.payload.branding} />
        ) : activeDoc.doc_type === "cheat_sheet" ? (
          <div className="space-y-4">
            <div className="rounded-2xl border border-pink-200 bg-pink-50/75 p-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="text-sm font-extrabold text-pink-950">
                    {activeDoc.title} — Vertical A4 Cheat Sheet
                  </h3>
                  <p className="mt-0.5 text-[11px] text-pink-800">
                    Full-page vertical A4 colorful revision sheet in Simple English.
                  </p>
                </div>
                {activeDoc.topic_revisions && activeDoc.topic_revisions.length > 0 && (
                  <span className="rounded-full bg-white px-2.5 py-0.5 text-[10px] font-bold text-pink-900 shadow-xs">
                    {activeDoc.topic_revisions.length} Topics
                  </span>
                )}
              </div>
            </div>

            {pngHref && (
              <div className="flex justify-center rounded-2xl border border-slate-200 bg-slate-50/80 p-3">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={pngHref}
                  alt={`${activeDoc.title} Cheat Sheet`}
                  className="max-h-[700px] w-auto rounded-xl border border-slate-300 bg-white shadow-md"
                />
              </div>
            )}

            {activeDoc.topic_revisions && activeDoc.topic_revisions.length > 0 && (
              <div className="grid gap-2 sm:grid-cols-2">
                {activeDoc.topic_revisions.map((tr, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl border border-slate-200 bg-white/90 p-3 text-xs"
                  >
                    <div className="font-extrabold text-slate-900">
                      {idx + 1}. {tr.topic_name}
                    </div>
                    {tr.key_equation_or_flow && (
                      <div className="mt-1 rounded bg-violet-50 px-2 py-1 text-[11px] font-semibold text-violet-800">
                        <MathText text={tr.key_equation_or_flow} />
                      </div>
                    )}
                    <ul className="mt-1 list-disc space-y-0.5 pl-4 text-[11px] text-slate-700">
                      {tr.summary_points.map((pt, pi) => (
                        <li key={pi}>{pt}</li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            )}
          </div>
        ) : activeFormatKey === "ppt" ? (
          <PptSlidesReader doc={activeDoc} pptxUrl={pptxHref} />
        ) : (
          <NotesReader
            doc={activeDoc}
            diagrams={result.payload.diagrams}
            combinedHash={ingestResult?.combined_hash}
            requestHash={result.request_hash}
            onGenerateTestPaper={() => void runGeneration("cbse_paper")}
          />
        )}
      </div>
    ) : null;

  return (
    <div className="space-y-4">
      {/* Expanded Full-Width Reading Modal */}
      {previewExpanded && previewBody && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-3 backdrop-blur-sm sm:p-6">
          <div className="flex max-h-[92vh] w-full max-w-5xl flex-col overflow-hidden rounded-3xl border border-white/80 bg-white shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3">
              <div className="flex items-center gap-2 text-sm font-extrabold text-slate-900">
                <Eye className="h-4 w-4 text-violet-600" />
                <span>Full-Screen Reading View</span>
              </div>
              <button
                type="button"
                onClick={() => setPreviewExpanded(false)}
                className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-bold text-slate-700 hover:bg-slate-100"
              >
                <X className="inline h-3.5 w-3.5 mr-1" />
                Close
              </button>
            </div>
            <div className="flex-1 overflow-y-auto p-5">{previewBody}</div>
          </div>
        </div>
      )}

      {quotaBlockedMsg && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-300 bg-amber-50/90 p-3.5 text-xs text-amber-950">
          <div className="flex items-center gap-2.5">
            <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600" />
            <div>
              <span className="font-extrabold">Daily Limit Reached:</span> {quotaBlockedMsg}
            </div>
          </div>
        </div>
      )}

      {errorMsg && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50/90 px-4 py-3 text-xs font-semibold text-rose-800">
          {errorMsg}
        </div>
      )}

      {/* Bento Soft-Lavender Hero Banner (Full Width — No Duplicate Top-Right Plan Box) */}
      <section className="relative overflow-hidden rounded-3xl border border-violet-100/90 bg-gradient-to-r from-[#EEE9FF] via-[#F2EEFF] to-[#E6F1FF] px-5 py-4 shadow-xs sm:px-7 sm:py-5">
        <div className="flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-center">
          <div className="space-y-1.5">
            <h1 className="text-xl font-extrabold tracking-tight text-slate-900 sm:text-2xl">
              Turn your study material into{" "}
              <span className="bg-gradient-to-r from-violet-600 to-indigo-600 bg-clip-text text-transparent">
                exam-ready content
              </span>{" "}
              <Sparkles className="inline h-5 w-5 text-amber-500" />
            </h1>
            <p className="text-xs font-semibold text-slate-600 sm:text-sm">
              Notes &nbsp;•&nbsp; PPT Answers &nbsp;•&nbsp; Cheat Sheets &nbsp;•&nbsp; Question Papers
            </p>
            <div className="h-1 w-28 rounded-full bg-gradient-to-r from-violet-500 to-indigo-400" />
          </div>

          {/* Cheerful Topio Study Companion Badge */}
          <div className="hidden shrink-0 items-center gap-3 rounded-2xl border border-white/90 bg-white/75 px-3.5 py-2.5 shadow-xs sm:flex">
            <svg viewBox="0 0 64 64" className="h-12 w-12" aria-hidden="true">
              <circle cx="32" cy="32" r="28" fill="#EDE9FE" />
              <circle cx="32" cy="27" r="11" fill="#FDE68A" stroke="#312E81" strokeWidth="2" />
              <path
                d="M21 25 C22 14, 42 14, 43 25 C40 20, 24 20, 21 25 Z"
                fill="#4338CA"
              />
              <circle cx="28.5" cy="27" r="1.4" fill="#1E1B4B" />
              <circle cx="35.5" cy="27" r="1.4" fill="#1E1B4B" />
              <path d="M29 31 Q32 33.5 35 31" stroke="#1E1B4B" strokeWidth="1.6" fill="none" strokeLinecap="round" />
              <rect x="20" y="39" width="24" height="16" rx="5" fill="#7C3AED" />
              <rect x="25" y="42" width="14" height="10" rx="2" fill="#FFFFFF" />
              <path d="M32 44 V50 M29.5 46.5 L32 44 L34.5 46.5" stroke="#6D28D9" strokeWidth="1.8" strokeLinecap="round" fill="none" />
            </svg>
            <div className="text-left">
              <div className="text-xs font-extrabold text-slate-900">Zero-Prompt Studio</div>
              <div className="text-[10px] font-semibold text-violet-700">
                Ready for CBSE &amp; B.Tech
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Main Bento 2-Pane Desk: Left Config Controls + Right Live Preview */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        {/* Left Control Desk */}
        <div className="space-y-4 xl:col-span-7">
          {/* 1. Role-Scoped Choose Your Track */}
          <div className="rounded-3xl border border-white/90 bg-white/85 p-4 shadow-xs backdrop-blur-md">
            <div className="mb-2.5 flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-xs font-extrabold text-slate-900">
                <Users className="h-4 w-4 text-violet-600" />
                <span>Choose Your Track</span>
              </div>
              {accountRole === "teacher" && (
                <div className="inline-flex rounded-xl bg-slate-100 p-0.5 text-[10px] font-bold">
                  <button
                    type="button"
                    onClick={() => setMode("school_cbse")}
                    className={`rounded-lg px-2.5 py-1 transition ${
                      mode === "school_cbse"
                        ? "bg-indigo-600 text-white shadow-xs"
                        : "text-slate-600 hover:text-slate-900"
                    }`}
                  >
                    School / CBSE (NCERT)
                  </button>
                  <button
                    type="button"
                    onClick={() => setMode("college_ug")}
                    className={`rounded-lg px-2.5 py-1 transition ${
                      mode === "college_ug"
                        ? "bg-sky-600 text-white shadow-xs"
                        : "text-slate-600 hover:text-slate-900"
                    }`}
                  >
                    Coaching / College Upload
                  </button>
                </div>
              )}
            </div>

            {accountRole === "teacher" ? (
              <div className="rounded-2xl border-2 border-indigo-500 bg-indigo-50/75 p-3.5 shadow-xs">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 text-white">
                      <Building2 className="h-5 w-5" />
                    </span>
                    <div>
                      <div className="text-sm font-extrabold text-slate-900">
                        Teacher (School / Coaching)
                      </div>
                      <p className="text-[11px] font-medium text-slate-600">
                        Create question papers, answer keys, notes, PPTs &amp; cheat sheets using NCERT or your own PDFs
                      </p>
                    </div>
                  </div>
                  <CheckCircle2 className="h-5 w-5 shrink-0 text-indigo-600" />
                </div>
              </div>
            ) : (
              <div className="grid grid-cols-2 gap-3">
                <button
                  type="button"
                  onClick={() => setStudioTrack("school_student")}
                  className={`relative flex flex-col items-center justify-center rounded-2xl border-2 p-3.5 text-center transition ${
                    studioTrack === "school_student"
                      ? "border-violet-500 bg-violet-50/75 shadow-xs"
                      : "border-slate-200/80 bg-white hover:border-violet-300 hover:bg-violet-50/30"
                  }`}
                >
                  {studioTrack === "school_student" && (
                    <CheckCircle2 className="absolute top-2.5 right-2.5 h-4 w-4 text-violet-600" />
                  )}
                  <span
                    className={`mb-1.5 flex h-10 w-10 items-center justify-center rounded-xl ${
                      studioTrack === "school_student"
                        ? "bg-violet-600 text-white"
                        : "bg-violet-100 text-violet-700"
                    }`}
                  >
                    <School className="h-5 w-5" />
                  </span>
                  <span className="text-sm font-extrabold text-slate-900">School (6–12)</span>
                  <span className="mt-0.5 text-[11px] font-medium text-slate-500">
                    NCERT Books &amp; Syllabus
                  </span>
                </button>

                <button
                  type="button"
                  onClick={() => setStudioTrack("college_student")}
                  className={`relative flex flex-col items-center justify-center rounded-2xl border-2 p-3.5 text-center transition ${
                    studioTrack === "college_student"
                      ? "border-sky-500 bg-sky-50/75 shadow-xs"
                      : "border-slate-200/80 bg-white hover:border-sky-300 hover:bg-sky-50/30"
                  }`}
                >
                  {studioTrack === "college_student" && (
                    <CheckCircle2 className="absolute top-2.5 right-2.5 h-4 w-4 text-sky-600" />
                  )}
                  <span
                    className={`mb-1.5 flex h-10 w-10 items-center justify-center rounded-xl ${
                      studioTrack === "college_student"
                        ? "bg-sky-600 text-white"
                        : "bg-sky-100 text-sky-700"
                    }`}
                  >
                    <GraduationCap className="h-5 w-5" />
                  </span>
                  <span className="text-sm font-extrabold text-slate-900">College</span>
                  <span className="mt-0.5 text-[11px] font-medium text-slate-500">
                    B.Tech / Engineering
                  </span>
                </button>
              </div>
            )}
          </div>

          {/* 2. Select Your Source (Bento MultiPdfDropzone) */}
          <div className="rounded-3xl border border-white/90 bg-white/85 p-4 shadow-xs backdrop-blur-md">
            <MultiPdfDropzone
              classLevel={classLevel}
              setClassLevel={setClassLevel}
              subject={subject}
              setSubject={setSubject}
              ingestResult={ingestResult}
              onIngestComplete={setIngestResult}
              syllabusTitle={syllabusTitle}
              setSyllabusTitle={setSyllabusTitle}
              syllabusText={syllabusText}
              setSyllabusText={setSyllabusText}
            />
          </div>

          {/* 3. Output Format (Notes | PPT | Cheat Sheet | Question Paper) + Language */}
          <div className="rounded-3xl border border-white/90 bg-white/85 p-4 shadow-xs backdrop-blur-md space-y-4">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-12 md:items-start">
              {/* Output Format Pills */}
              <div className="space-y-2 md:col-span-8">
                <div className="flex items-center gap-1.5 text-xs font-extrabold text-slate-900">
                  <Wand2 className="h-4 w-4 text-violet-600" />
                  <span>Output Format</span>
                </div>
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                  <button
                    type="button"
                    onClick={() => selectFormat("notes")}
                    className={`flex flex-col items-start rounded-xl border px-3 py-2 text-left transition ${
                      activeFormatKey === "notes"
                        ? "border-violet-500 bg-violet-50 text-violet-950 ring-2 ring-violet-200/80"
                        : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    <span className="inline-flex items-center gap-1.5 text-xs font-extrabold">
                      <FileText className="h-3.5 w-3.5 text-violet-600" />
                      Notes
                    </span>
                    <span className="mt-0.5 text-[10px] font-medium text-slate-500">
                      Zoom &amp; read
                    </span>
                  </button>

                  <button
                    type="button"
                    onClick={() => selectFormat("ppt")}
                    className={`flex flex-col items-start rounded-xl border px-3 py-2 text-left transition ${
                      activeFormatKey === "ppt"
                        ? "border-indigo-500 bg-indigo-50 text-indigo-950 ring-2 ring-indigo-200/80"
                        : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    <span className="inline-flex items-center gap-1.5 text-xs font-extrabold">
                      <Presentation className="h-3.5 w-3.5 text-indigo-600" />
                      PPT
                    </span>
                    <span className="mt-0.5 text-[10px] font-medium text-slate-500">
                      Exam answers
                    </span>
                  </button>

                  <button
                    type="button"
                    onClick={() => selectFormat("cheat_sheet")}
                    className={`flex flex-col items-start rounded-xl border px-3 py-2 text-left transition ${
                      activeFormatKey === "cheat_sheet"
                        ? "border-pink-500 bg-pink-50 text-pink-950 ring-2 ring-pink-200/80"
                        : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    <span className="inline-flex items-center gap-1.5 text-xs font-extrabold">
                      <FileSpreadsheet className="h-3.5 w-3.5 text-pink-600" />
                      Cheat Sheet
                    </span>
                    <span className="mt-0.5 text-[10px] font-medium text-slate-500">
                      Vertical A4
                    </span>
                  </button>

                  <button
                    type="button"
                    onClick={() => selectFormat("question_paper")}
                    className={`flex flex-col items-start rounded-xl border px-3 py-2 text-left transition ${
                      activeFormatKey === "question_paper"
                        ? "border-sky-500 bg-sky-50 text-sky-950 ring-2 ring-sky-200/80"
                        : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    <span className="inline-flex items-center gap-1.5 text-xs font-extrabold">
                      <FileCheck2 className="h-3.5 w-3.5 text-sky-600" />
                      Question Paper
                    </span>
                    <span className="mt-0.5 text-[10px] font-medium text-slate-500">
                      5–100M &amp; key
                    </span>
                  </button>
                </div>
              </div>

              {/* Language Selector */}
              <div className="space-y-2 md:col-span-4">
                <div className="text-xs font-extrabold text-slate-900">Language</div>
                {isCheatSheet ? (
                  <div
                    title="Cheat Sheets are always generated in Simple English for maximum clarity."
                    className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl border border-pink-200 bg-pink-50 px-3 py-2.5 text-xs font-bold text-pink-800"
                  >
                    <Lock className="h-3.5 w-3.5" />
                    Simple English
                  </div>
                ) : (
                  <div className="grid grid-cols-2 rounded-xl bg-slate-100 p-1">
                    <button
                      type="button"
                      onClick={() => setLanguage("Hinglish")}
                      className={`rounded-lg px-2.5 py-2 text-xs font-bold transition ${
                        language === "Hinglish"
                          ? "bg-violet-600 text-white shadow-xs"
                          : "text-slate-600 hover:text-slate-900"
                      }`}
                    >
                      Hinglish
                    </button>
                    <button
                      type="button"
                      onClick={() => setLanguage("Formal English")}
                      className={`rounded-lg px-2.5 py-2 text-xs font-bold transition ${
                        language === "Formal English"
                          ? "bg-violet-600 text-white shadow-xs"
                          : "text-slate-600 hover:text-slate-900"
                      }`}
                    >
                      English
                    </button>
                  </div>
                )}
              </div>
            </div>

            {/* Subject & Class Fine-Tuning + Question Paper Options */}
            <div className="grid grid-cols-1 gap-3 border-t border-slate-100 pt-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-[11px] font-bold text-slate-600">
                  {mode === "school_cbse" ? "Subject (or Preset)" : "Subject / Engineering Unit"}
                </label>
                <input
                  type="text"
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  placeholder={
                    mode === "school_cbse"
                      ? "e.g., Science, Mathematics"
                      : "e.g., Digital Electronics, DBMS"
                  }
                  className="w-full rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-900 outline-none focus:border-violet-400"
                />
                {mode === "school_cbse" && (
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {SCHOOL_SUBJECT_PRESETS.map((preset) => (
                      <button
                        key={preset}
                        type="button"
                        onClick={() => setSubject(preset)}
                        className={`rounded-full px-2 py-0.5 text-[10px] font-bold transition ${
                          subject === preset
                            ? "bg-violet-100 text-violet-800"
                            : "bg-slate-100 text-slate-600 hover:bg-slate-200/70"
                        }`}
                      >
                        {preset}
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {mode === "school_cbse" && (
                <div>
                  <label className="mb-1 block text-[11px] font-bold text-slate-600">
                    Class Level
                  </label>
                  <div className="grid grid-cols-7 gap-1">
                    {[6, 7, 8, 9, 10, 11, 12].map((cls) => (
                      <button
                        key={cls}
                        type="button"
                        onClick={() => setClassLevel(cls)}
                        className={`rounded-lg py-1.5 text-xs font-bold transition ${
                          classLevel === cls
                            ? "bg-violet-600 text-white shadow-xs"
                            : "bg-slate-100 text-slate-700 hover:bg-violet-50"
                        }`}
                      >
                        {cls}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {outputKind === "cbse_paper" && (
              <div className="grid grid-cols-1 gap-3 rounded-2xl border border-sky-200 bg-sky-50/55 p-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-[11px] font-bold text-sky-950">
                    Paper Marks (Preset or Custom 5–100)
                  </label>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {([10, 20, 40, 80] as const).map((m) => (
                      <button
                        key={m}
                        type="button"
                        onClick={() => setTotalMarks(m)}
                        className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                          totalMarks === m
                            ? "bg-sky-600 text-white"
                            : "bg-white text-slate-700 hover:bg-sky-100"
                        }`}
                      >
                        {m}M
                      </button>
                    ))}
                    <input
                      type="number"
                      min={5}
                      max={100}
                      value={totalMarks}
                      onChange={(e) => {
                        const val = parseInt(e.target.value, 10);
                        if (!Number.isNaN(val)) {
                          setTotalMarks(Math.min(100, Math.max(5, val)));
                        }
                      }}
                      className="w-16 rounded-lg border border-sky-200 bg-white px-2 py-1 text-xs font-bold text-slate-900 outline-none"
                    />
                  </div>
                </div>

                <div>
                  <label className="mb-1 block text-[11px] font-bold text-sky-950">
                    Difficulty Calibration
                  </label>
                  <div className="grid grid-cols-3 gap-1">
                    {(["Easy", "Medium", "Board-Level"] as const).map((d) => (
                      <button
                        key={d}
                        type="button"
                        onClick={() => setDifficulty(d)}
                        className={`rounded-lg px-2 py-1.5 text-[11px] font-bold transition ${
                          difficulty === d
                            ? "bg-sky-600 text-white"
                            : "bg-white text-slate-700 hover:bg-sky-100"
                        }`}
                      >
                        {mode === "college_ug" && d === "Board-Level" ? "University" : d}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Primary CTA Button */}
            <button
              type="button"
              disabled={!hasSources || generating}
              onClick={() => void runGeneration()}
              className={`flex w-full items-center justify-center gap-2 rounded-2xl px-5 py-3 text-sm font-extrabold text-white shadow-sm transition ${
                !hasSources || generating
                  ? "cursor-not-allowed bg-slate-300"
                  : "bg-gradient-to-r from-violet-600 via-indigo-600 to-violet-600 hover:brightness-105"
              }`}
            >
              {generating ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>{loadingStage || "Generating..."}</span>
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  <span>Generate Content →</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* Right Live Preview Pane */}
        <div className="xl:col-span-5">
          <div className="flex h-full min-h-[560px] flex-col rounded-3xl border border-white/90 bg-white/90 p-4 shadow-xs backdrop-blur-md">
            <div className="mb-3 flex items-center justify-between gap-2 border-b border-slate-100 pb-2.5">
              <div className="flex items-center gap-2 text-xs font-extrabold text-slate-900">
                <Eye className="h-4 w-4 text-violet-600" />
                <span>Live Preview</span>
              </div>
              <div className="flex items-center gap-1.5">
                {result && (
                  <>
                    <button
                      type="button"
                      onClick={() => setPreviewExpanded(true)}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-bold text-slate-700 hover:bg-slate-50"
                    >
                      <Maximize2 className="h-3 w-3" />
                      Expand
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setResult(null);
                        setLastCheatSheet(null);
                      }}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-bold text-slate-500 hover:text-rose-600"
                    >
                      <Trash2 className="h-3 w-3" />
                      Clear
                    </button>
                  </>
                )}
              </div>
            </div>

            {previewBody ? (
              <div className="flex-1 overflow-y-auto pr-1">{previewBody}</div>
            ) : lastCheatSheet ? (
              <div className="space-y-2 rounded-2xl border border-pink-200 bg-pink-50/55 p-3 text-xs">
                <div className="font-extrabold text-pink-900">{lastCheatSheet.title}</div>
                <p className="text-[11px] text-pink-800">
                  Last generated Cheat Sheet preview ready. Generate again to refresh exports.
                </p>
              </div>
            ) : (
              <div className="flex flex-1 flex-col items-center justify-center px-3 py-6 text-center">
                {/* Illustrated Study Kit SVG */}
                <div className="mb-5 flex h-44 w-full max-w-[270px] items-center justify-center rounded-3xl bg-gradient-to-br from-[#F3EFFF] via-[#EFF4FF] to-[#FCEEFF] p-4">
                  <svg viewBox="0 0 180 120" className="h-full w-full" aria-hidden="true">
                    <rect x="34" y="16" width="84" height="88" rx="10" fill="#FFFFFF" stroke="#DDD6FE" strokeWidth="2" />
                    <rect x="44" y="26" width="38" height="8" rx="4" fill="#EDE9FE" />
                    <path d="M52 24 L56 18 L60 24" stroke="#7C3AED" strokeWidth="2.5" strokeLinecap="round" fill="none" />
                    <line x1="44" y1="44" x2="104" y2="44" stroke="#E2E8F0" strokeWidth="4" strokeLinecap="round" />
                    <line x1="44" y1="54" x2="94" y2="54" stroke="#E2E8F0" strokeWidth="4" strokeLinecap="round" />
                    <rect x="86" y="34" width="60" height="44" rx="8" fill="#8B5CF6" />
                    <polygon points="112,48 112,64 125,56" fill="#FFFFFF" />
                    <rect x="26" y="64" width="70" height="42" rx="8" fill="#FFFFFF" stroke="#C4B5FD" strokeWidth="2" />
                    <path d="M35 76 L39 80 L45 73" stroke="#7C3AED" strokeWidth="2" fill="none" strokeLinecap="round" />
                    <line x1="51" y1="77" x2="84" y2="77" stroke="#CBD5E1" strokeWidth="3.5" strokeLinecap="round" />
                    <path d="M35 90 L39 94 L45 87" stroke="#7C3AED" strokeWidth="2" fill="none" strokeLinecap="round" />
                    <line x1="51" y1="91" x2="80" y2="91" stroke="#CBD5E1" strokeWidth="3.5" strokeLinecap="round" />
                  </svg>
                </div>

                <h2 className="text-base font-extrabold text-slate-900">
                  Your AI study studio is ready!
                </h2>
                <p className="mt-1 max-w-xs text-xs text-slate-500">
                  Select your source, pick Notes, PPT, Cheat Sheet, or Question Paper, and click{" "}
                  <strong>Generate Content</strong>.
                </p>

                {/* 4 Feature Pills matching Concept 4 */}
                <div className="mt-6 grid w-full grid-cols-2 gap-2 sm:grid-cols-4">
                  <div className="rounded-xl border border-slate-100 bg-slate-50/80 p-2 text-center">
                    <Zap className="mx-auto mb-1 h-4 w-4 text-amber-500" />
                    <div className="text-[10px] font-bold text-slate-700">Super Fast</div>
                  </div>
                  <div className="rounded-xl border border-slate-100 bg-slate-50/80 p-2 text-center">
                    <ShieldCheck className="mx-auto mb-1 h-4 w-4 text-emerald-500" />
                    <div className="text-[10px] font-bold text-slate-700">Accurate</div>
                  </div>
                  <div className="rounded-xl border border-slate-100 bg-slate-50/80 p-2 text-center">
                    <FileCheck2 className="mx-auto mb-1 h-4 w-4 text-sky-500" />
                    <div className="text-[10px] font-bold text-slate-700">Exam-Focused</div>
                  </div>
                  <div className="rounded-xl border border-slate-100 bg-slate-50/80 p-2 text-center">
                    <Heart className="mx-auto mb-1 h-4 w-4 text-rose-500" />
                    <div className="text-[10px] font-bold text-slate-700">Made for You</div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

"use client";

import { AlertTriangle, BookOpenCheck, CheckCircle2, Sparkles } from "lucide-react";
import { useState } from "react";

import { ExportAndPreviewPanel } from "@/components/workspace/ExportAndPreviewPanel";
import { MultiPdfDropzone } from "@/components/workspace/MultiPdfDropzone";
import { NotesReader } from "@/components/workspace/NotesReader";
import { OutputConfigPanel } from "@/components/workspace/OutputConfigPanel";
import { PaperReader } from "@/components/workspace/PaperReader";
import { useWorkspace } from "@/components/workspace/WorkspaceProvider";
import {
  appendHistoryItem,
  generateOutput,
  loadBrandingConfig,
  QuotaExceededError,
  resolveExportUrl,
  type GenerateResponse,
  type IngestResponse,
} from "@/lib/api-client";
import type { CheatSheetDocument, OutputKind } from "@/lib/schemas";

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
  const { mode, setMode, studioTrack, language, outputKind, setOutputKind, setQuotaRemaining } =
    useWorkspace();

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

  const hasPdfs = Boolean(ingestResult && ingestResult.documents.length > 0);
  const trimmedSyllabus = syllabusText.trim();
  const hasSyllabus = trimmedSyllabus.length >= 10;
  const hasSources = hasPdfs || hasSyllabus;

  async function runGeneration(kindOverride?: OutputKind) {
    if (!hasSources) return;

    const targetKind = kindOverride ?? outputKind;
    if (kindOverride) setOutputKind(kindOverride);

    setErrorMsg(null);
    setQuotaBlockedMsg(null);
    setGenerating(true);
    setLoadingStage("Checking hash cache & quota...");

    try {
      const branding = loadBrandingConfig();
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

  return (
    <div className="space-y-4">
      {quotaBlockedMsg && (
        <div className="glass-card flex flex-wrap items-center justify-between gap-3 border-amber-300 bg-amber-50/90 p-4 text-xs text-amber-950">
          <div className="flex items-center gap-2.5">
            <AlertTriangle className="h-5 w-5 shrink-0 text-amber-600" />
            <div>
              <div className="font-extrabold">429 — Daily Free Limit Reached</div>
              <p className="text-amber-800">{quotaBlockedMsg}</p>
            </div>
          </div>
          <span className="rounded-xl bg-amber-200/80 px-3 py-1.5 font-bold text-amber-950">
            Institute Pro: ₹1,500–₹2,000/mo
          </span>
        </div>
      )}

      {errorMsg && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50/90 px-4 py-3 text-xs font-semibold text-rose-800">
          {errorMsg}
        </div>
      )}

      {studioTrack === "teacher" && (
        <div className="glass-card flex flex-wrap items-center justify-between gap-2 border-indigo-200/80 bg-indigo-50/65 px-4 py-2.5 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-indigo-600 px-2.5 py-0.5 text-[10px] font-extrabold text-white">
              Teacher &amp; Coaching Studio
            </span>
            <span className="font-semibold text-indigo-950">
              Select NCERT Class, Subject &amp; multiple Chapters below—or upload your own school / coaching / college PDFs for 5–100M tests &amp; slides.
            </span>
          </div>
          <div className="inline-flex rounded-lg bg-white/85 p-0.5 text-[11px] font-bold">
            <button
              type="button"
              onClick={() => setMode("school_cbse")}
              className={`rounded-md px-2.5 py-1 transition ${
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
              className={`rounded-md px-2.5 py-1 transition ${
                mode === "college_ug"
                  ? "bg-sky-600 text-white shadow-xs"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Coaching / College Upload
            </button>
          </div>
        </div>
      )}

      {/* 3-Column Bento Workspace */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        {/* Left Column — Controls & Multi-PDF Ingestion */}
        <div className="space-y-4 xl:col-span-3">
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
          <OutputConfigPanel
            classLevel={classLevel}
            setClassLevel={setClassLevel}
            subject={subject}
            setSubject={setSubject}
            totalMarks={totalMarks}
            setTotalMarks={setTotalMarks}
            difficulty={difficulty}
            setDifficulty={setDifficulty}
            canGenerate={hasSources}
            generating={generating}
            loadingStage={loadingStage}
            onGenerate={() => void runGeneration()}
          />
        </div>

        {/* Center Column — Interactive KaTeX Reader */}
        <div className="xl:col-span-6">
          <div className="glass-card min-h-[620px] p-5">
            {result && activeDoc ? (
              <div className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200/70 pb-3">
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

                {activeDoc.doc_type === "cbse_paper" ? (
                  <PaperReader doc={activeDoc} branding={result.payload.branding} />
                ) : activeDoc.doc_type === "cheat_sheet" ? (
                  <div className="space-y-4">
                    <div className="rounded-2xl border border-pink-200 bg-pink-50/70 p-4">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <h3 className="text-base font-extrabold text-pink-950">
                            {activeDoc.title} — Full-Page A4 Vertical Cheat Sheet
                          </h3>
                          <p className="mt-0.5 text-xs text-pink-800">
                            Every chapter topic packed onto one vertical A4 colorful revision poster. Download A4 PDF or High-DPI PNG on the right.
                          </p>
                        </div>
                        {activeDoc.topic_revisions && activeDoc.topic_revisions.length > 0 && (
                          <span className="rounded-full bg-white px-2.5 py-1 text-[11px] font-bold text-pink-900 shadow-xs">
                            {activeDoc.topic_revisions.length} Topics Covered
                          </span>
                        )}
                      </div>
                    </div>

                    {(() => {
                      const cheatPngUrl = resolveExportUrl(result.exports.png_url);
                      if (!cheatPngUrl) return null;
                      return (
                        <div className="flex justify-center rounded-2xl border border-slate-200 bg-slate-50/80 p-4">
                          {/* eslint-disable-next-line @next/next/no-img-element */}
                          <img
                            src={cheatPngUrl}
                            alt={`${activeDoc.title} A4 Cheat Sheet`}
                            className="max-h-[820px] w-auto rounded-xl border border-slate-300 bg-white shadow-md"
                          />
                        </div>
                      );
                    })()}

                    {activeDoc.topic_revisions && activeDoc.topic_revisions.length > 0 && (
                      <div className="grid gap-2.5 md:grid-cols-2">
                        {activeDoc.topic_revisions.map((tr, idx) => (
                          <div
                            key={idx}
                            className="rounded-xl border border-slate-200 bg-white/80 p-3 text-xs shadow-xs"
                          >
                            <div className="font-extrabold text-slate-900">
                              {idx + 1}. {tr.topic_name}
                            </div>
                            {tr.key_equation_or_flow && (
                              <div className="mt-1 rounded bg-violet-50 px-2 py-1 text-[11px] font-semibold text-violet-800">
                                {tr.key_equation_or_flow}
                              </div>
                            )}
                            <ul className="mt-1.5 list-disc space-y-0.5 pl-4 text-[11px] text-slate-700">
                              {tr.summary_points.map((pt, pi) => (
                                <li key={pi}>{pt}</li>
                              ))}
                            </ul>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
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
            ) : (
              <div className="flex h-[540px] flex-col items-center justify-center text-center">
                <div className="mb-3 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-violet-100 to-sky-100 text-violet-700">
                  <Sparkles className="h-7 w-7" />
                </div>
                <h2 className="text-lg font-extrabold text-slate-900">
                  Zero-Prompt Study Material Workspace
                </h2>
                <p className="mt-1.5 max-w-md text-xs leading-relaxed text-slate-500">
                  Pick NCERT chapters or upload PDFs/syllabus on the left, choose{" "}
                  <strong>School (6–12)</strong>, <strong>Teacher</strong>, or{" "}
                  <strong>College</strong> in the top bar, and get print-ready notes, editable PPTX
                  slides, vertical A4 cheat sheets, or custom test papers on Try #1.
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Right Column — A4 Cheat Sheet Preview & One-Click Exports */}
        <div className="xl:col-span-3">
          <ExportAndPreviewPanel
            exports={result?.exports ?? null}
            cheatSheetDoc={lastCheatSheet}
            hasPdfs={hasSources}
            generating={generating}
            onQuickGenerateCheatSheet={() => void runGeneration("cheat_sheet")}
          />
        </div>
      </div>
    </div>
  );
}

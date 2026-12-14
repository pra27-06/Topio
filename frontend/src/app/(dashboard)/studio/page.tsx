"use client";

import {
  AlertTriangle,
  BookOpenCheck,
  Building2,
  CheckCircle2,
  ClipboardCheck,
  Download,
  Eye,
  FileCheck2,
  FileSpreadsheet,
  FileText,
  GraduationCap,
  Heart,
  Loader2,
  Lock,
  MapPin,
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
import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { AssignmentReader } from "@/components/workspace/AssignmentReader";
import type { CollegeSelectionMeta } from "@/components/workspace/CollegeSyllabusSelector";
import { MathText } from "@/components/workspace/MathText";
import { MultiPdfDropzone } from "@/components/workspace/MultiPdfDropzone";
import { NotesReader } from "@/components/workspace/NotesReader";
import { PaperReader } from "@/components/workspace/PaperReader";
import { PptSlidesReader } from "@/components/workspace/PptSlidesReader";
import { useWorkspace } from "@/components/workspace/WorkspaceProvider";
import {
  appendHistoryItem,
  DEFAULT_BRANDING,
  generateOutputWithPolling,
  loadBrandingConfig,
  QuotaExceededError,
  resolveExportUrl,
  saveActiveTestSeries,
  warmUpBackend,
  type ExtractedQuestionItem,
  type GenerateResponse,
  type IngestResponse,
  type XeroxPdfResponse,
} from "@/lib/api-client";
import type { CheatSheetDocument, DiagramAsset, OutputKind } from "@/lib/schemas";

const SCHOOL_SUBJECT_PRESETS = [
  "Science",
  "Mathematics",
  "Physics",
  "Chemistry",
  "Geography",
  "History",
  "Social Science",
];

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
    isAuthenticated,
    language,
    setLanguage,
    outputKind,
    setOutputKind,
    outputView,
    setOutputView,
    setQuotaRemaining,
    setChatStudyContext,
  } = useWorkspace();

  const [ingestResult, setIngestResult] = useState<IngestResponse | null>(null);
  const [syllabusTitle, setSyllabusTitle] = useState<string>("");
  const [syllabusText, setSyllabusText] = useState<string>("");
  const [pyqText, setPyqText] = useState<string>("");
  const [pyqHashes, setPyqHashes] = useState<string[]>([]);
  const [xeroxResult, setXeroxResult] = useState<XeroxPdfResponse | null>(null);
  const [extractedQuestions, setExtractedQuestions] = useState<ExtractedQuestionItem[]>([]);
  const [extraDiagrams, setExtraDiagrams] = useState<DiagramAsset[]>([]);
  const [collegeMeta, setCollegeMeta] = useState<CollegeSelectionMeta>({
    university: null,
    branch: null,
    semester: null,
    unit_code: null,
  });
  const [classLevel, setClassLevel] = useState<number>(10);
  const [subject, setSubject] = useState<string>("Science");
  const [totalMarks, setTotalMarks] = useState<number>(40);
  const [difficulty, setDifficulty] = useState<"Easy" | "Medium" | "Board-Level">("Board-Level");
  const [selectedMapChapters, setSelectedMapChapters] = useState<string[]>([]);
  const [customMapChaptersInput, setCustomMapChaptersInput] = useState<string>("");

  const [generating, setGenerating] = useState(false);
  const [loadingStage, setLoadingStage] = useState("");
  const [elapsedSec, setElapsedSec] = useState(0);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [quotaBlockedMsg, setQuotaBlockedMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!generating) {
      setElapsedSec(0);
      return;
    }
    const timer = window.setInterval(() => {
      setElapsedSec((prev) => prev + 1);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [generating]);

  const [result, setResult] = useState<GenerateResponse | null>(null);
  const [lastCheatSheet, setLastCheatSheet] = useState<CheatSheetDocument | null>(null);
  const [previewExpanded, setPreviewExpanded] = useState(false);
  const [savedBranding, setSavedBranding] = useState(DEFAULT_BRANDING);
  const [applyTestBranding, setApplyTestBranding] = useState(true);

  useEffect(() => {
    void warmUpBackend();
    const loaded = loadBrandingConfig();
    setSavedBranding(loaded);
    setApplyTestBranding(loaded.enabled);
    if (typeof window !== "undefined") {
      const params = new URLSearchParams(window.location.search);
      if (params.get("format") === "question_paper") {
        setOutputKind("cbse_paper");
      }
    }
  }, [setOutputKind]);

  const prevModeRef = useRef(mode);
  useEffect(() => {
    setSubject((prev) => {
      if (mode === "college_ug" && prev.trim() === "Science") {
        return "";
      }
      if (mode === "school_cbse" && prev.trim() === "") {
        return "Science";
      }
      return prev;
    });
    if (prevModeRef.current !== mode) {
      prevModeRef.current = mode;
      // Do not keep an unrelated School preview or NCERT PDFs lingering after switching to College (or vice versa)
      setResult(null);
      setLastCheatSheet(null);
      setIngestResult(null);
      setErrorMsg(null);
      setQuotaBlockedMsg(null);
    }
  }, [mode]);

  // Keep active study materials synced into Topio AI Doubt Solver context
  useEffect(() => {
    const parts: string[] = [];
    if (syllabusText.trim()) {
      parts.push(`SYLLABUS (${syllabusTitle.trim() || subject}):\n${syllabusText.trim()}`);
    }
    if (ingestResult?.combined_text_for_prompt) {
      parts.push(`UPLOADED PDFs:\n${ingestResult.combined_text_for_prompt}`);
    }
    if (mode === "college_ug" && pyqText.trim()) {
      parts.push(`PYQ REFERENCE:\n${pyqText.trim()}`);
    }
    if (result?.payload?.document) {
      try {
        parts.push(
          `GENERATED STUDY MATERIAL (${result.payload.meta.title}):\n${JSON.stringify(result.payload.document).slice(0, 8000)}`,
        );
      } catch {
        // ignore serialization error
      }
    }
    if (parts.length === 0) {
      setChatStudyContext(null);
      return;
    }
    const title =
      result?.payload?.meta?.title ||
      syllabusTitle.trim() ||
      ingestResult?.documents?.[0]?.chapter_title ||
      subject ||
      "Active Study Material";
    setChatStudyContext({
      title,
      subject: subject.trim() || "General Studies",
      text: parts.join("\n\n").slice(0, 18000),
    });
  }, [ingestResult, mode, pyqText, result, setChatStudyContext, subject, syllabusText, syllabusTitle]);

  const trimmedSyllabus = syllabusText.trim();
  const hasSyllabus = trimmedSyllabus.length >= 10;
  const hasPdfs = Boolean(ingestResult && ingestResult.documents.length > 0);
  const hasPyqSource = pyqText.trim().length >= 10 || extractedQuestions.length > 0;
  const hasSources = hasPdfs || hasSyllabus || hasPyqSource;

  // Derived active button out of Output Formats (+ Assignment Solutions for College students)
  const showCollegeAssignments = studioTrack === "college_student";
  const isMapSubject =
    mode === "school_cbse" &&
    /\b(geo|geography|history|social\s*science|sst)\b/i.test(subject);
  const availableMapChapters = (ingestResult?.documents ?? [])
    .map((doc) => doc.chapter_title.trim())
    .filter(Boolean);

  function toggleMapChapter(chTitle: string) {
    setSelectedMapChapters((prev) =>
      prev.includes(chTitle) ? prev.filter((item) => item !== chTitle) : [...prev, chTitle],
    );
  }
  const activeFormatKey: "notes" | "ppt" | "cheat_sheet" | "question_paper" | "assignment_solutions" =
    outputKind === "assignment_solutions"
      ? "assignment_solutions"
      : outputKind === "cheat_sheet"
        ? "cheat_sheet"
        : outputKind === "cbse_paper"
          ? "question_paper"
          : outputView === "ppt"
            ? "ppt"
            : "notes";

  function selectFormat(
    fmt: "notes" | "ppt" | "cheat_sheet" | "question_paper" | "assignment_solutions",
  ) {
    if (fmt === "notes") {
      setOutputView("notes");
      setOutputKind(mode === "college_ug" ? "college_notes" : "school_notes");
    } else if (fmt === "ppt") {
      setOutputView("ppt");
      setOutputKind(mode === "college_ug" ? "college_notes" : "school_notes");
    } else if (fmt === "cheat_sheet") {
      setOutputKind("cheat_sheet");
    } else if (fmt === "assignment_solutions") {
      setOutputKind("assignment_solutions");
    } else {
      setOutputKind("cbse_paper");
    }
  }

  async function runGeneration(overrideOutputKind?: OutputKind) {
    if (!isAuthenticated) {
      setErrorMsg("Please log in or create an account to generate study material.");
      return;
    }
    const targetKind = overrideOutputKind ?? outputKind;
    if (!hasSources) {
      setErrorMsg("Select NCERT chapters, upload PDFs, or paste your written syllabus first.");
      return;
    }

    setErrorMsg(null);
    setQuotaBlockedMsg(null);
    if (!overrideOutputKind) {
      setResult(null);
      setLastCheatSheet(null);
    }
    setGenerating(true);
    setLoadingStage("Checking hash cache & quota...");

    try {
      // Institute branding & optional logo connect ONLY to Teacher Question Papers / Test Series
      const branding =
        accountRole === "teacher" && targetKind === "cbse_paper" && applyTestBranding
          ? loadBrandingConfig()
          : DEFAULT_BRANDING;

      const inputHashes: string[] = ingestResult
        ? ingestResult.documents.map((d) => d.sha256_hash)
        : [];
      const chapters: { name: string; content: string }[] = ingestResult
        ? ingestResult.documents.map((d) => ({
            name: d.chapter_title || d.filename,
            content: d.full_text,
          }))
        : [];

      const effectiveSubject =
        mode === "college_ug" && (!subject.trim() || subject.trim() === "Science")
          ? syllabusTitle.trim() ||
            (ingestResult?.documents?.[0]?.chapter_title ?? "").slice(0, 80) ||
            "Engineering Studies"
          : subject.trim() || "General Studies";

      if (hasSyllabus) {
        const cleanTitle = syllabusTitle.trim() || `${effectiveSubject || "Written"} Syllabus`;
        const syllabusHash = await computeTextSha256(`${cleanTitle}\n${trimmedSyllabus}`);
        inputHashes.push(`syllabus_${syllabusHash}`);
        chapters.push({ name: cleanTitle, content: trimmedSyllabus });
      }
      if (!hasPdfs && !hasSyllabus && hasPyqSource) {
        const qpTitle =
          syllabusTitle.trim() || xeroxResult?.filename || `${effectiveSubject} Question Paper`;
        const qpContent = pyqText.trim() || xeroxResult?.combined_text_for_prompt || "";
        const qpHash =
          pyqHashes[0] ||
          xeroxResult?.source_hash ||
          (await computeTextSha256(qpContent || qpTitle));
        inputHashes.push(`qpaper_${qpHash}`);
        chapters.push({ name: qpTitle, content: qpContent || qpTitle });
      }

      const combinedParts: string[] = [];
      if (ingestResult?.combined_text_for_prompt) {
        combinedParts.push(ingestResult.combined_text_for_prompt);
      }
      if (hasSyllabus) {
        const cleanTitle = syllabusTitle.trim() || `${effectiveSubject || "Written"} Syllabus`;
        combinedParts.push(`=== WRITTEN SYLLABUS: ${cleanTitle} ===\n${trimmedSyllabus}`);
      }
      if (!hasPdfs && !hasSyllabus && hasPyqSource && pyqText.trim()) {
        combinedParts.push(pyqText.trim());
      }

      const activePyqText = mode === "college_ug" && pyqText.trim() ? pyqText.trim() : null;
      const activePyqHashes = activePyqText ? pyqHashes : [];
      const activeMapChapters =
        mode === "school_cbse" &&
        targetKind === "cbse_paper" &&
        isMapSubject
          ? Array.from(
              new Set([
                ...selectedMapChapters,
                ...customMapChaptersInput
                  .split(",")
                  .map((s) => s.trim())
                  .filter(Boolean),
              ]),
            )
          : [];

      const mergedDiagrams = [
        ...(ingestResult?.diagrams ?? []),
        ...extraDiagrams.filter(
          (ed) => !(ingestResult?.diagrams ?? []).some((d) => d.diagram_id === ed.diagram_id),
        ),
      ];

      const payloadWithoutBranding = {
        mode,
        class_level: mode === "school_cbse" ? classLevel : null,
        subject: effectiveSubject,
        language,
        output_kind: targetKind,
        total_marks: totalMarks,
        difficulty,
        input_pdf_hashes: inputHashes,
        chapters,
        combined_text: combinedParts.join("\n\n"),
        reference_paper_text: activePyqText,
        reference_paper_hashes: activePyqHashes,
        ...(activeMapChapters.length > 0 ? { map_chapters: activeMapChapters } : {}),
        ingestion_diagrams: mergedDiagrams,
        ...(extractedQuestions.length > 0 ? { extracted_questions: extractedQuestions } : {}),
        ...(mode === "college_ug" && collegeMeta.university ? collegeMeta : {}),
      };

      const res = await generateOutputWithPolling(
        {
          ...payloadWithoutBranding,
          branding,
        },
        {
          onStage: (stage) => setLoadingStage(stage),
        },
      );

      setResult(res);
      if (res.payload.document.doc_type === "cheat_sheet") {
        setLastCheatSheet(res.payload.document);
      } else if (res.payload.document.doc_type === "cbse_paper") {
        saveActiveTestSeries({
          saved_at: new Date().toISOString(),
          request_payload: payloadWithoutBranding,
          paper: res.payload.document,
          exports: res.exports,
        });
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
            {activeDoc.doc_type === "cbse_paper" && accountRole === "teacher" && (
              <Link
                href="/branding"
                className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-extrabold text-indigo-800 transition hover:bg-indigo-100"
              >
                <Building2 className="h-3.5 w-3.5" />
                Stamp Institute Name / Branding →
              </Link>
            )}
          </div>
        )}

        {activeDoc.doc_type === "cbse_paper" ? (
          <PaperReader doc={activeDoc} branding={result.payload.branding} />
        ) : activeDoc.doc_type === "assignment_solutions" ? (
          <AssignmentReader doc={activeDoc} />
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

            {activeDoc.code_syntax_blocks && activeDoc.code_syntax_blocks.length > 0 && (
              <div className="grid gap-2.5 sm:grid-cols-2">
                {activeDoc.code_syntax_blocks.map((syn, idx) => (
                  <div
                    key={idx}
                    className="overflow-hidden rounded-xl border border-indigo-200 bg-white/95 text-xs shadow-xs"
                  >
                    <div className="flex items-center justify-between bg-indigo-50 px-3 py-1.5 font-extrabold text-indigo-950">
                      <span>{syn.title}</span>
                      <span className="rounded bg-indigo-600 px-1.5 py-0.5 text-[10px] font-bold text-white uppercase">
                        {syn.language}
                      </span>
                    </div>
                    <pre className="overflow-x-auto bg-slate-900 p-2.5 font-mono text-[11px] leading-relaxed text-slate-100">
                      <code>{syn.syntax_snippet}</code>
                    </pre>
                    {syn.purpose_note && (
                      <p className="border-t border-slate-100 bg-slate-50 px-3 py-1.5 text-[11px] text-slate-600">
                        {syn.purpose_note}
                      </p>
                    )}
                  </div>
                ))}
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
    <div className="space-y-3">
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
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-rose-200 bg-rose-50/95 px-4 py-3 text-xs font-semibold text-rose-800 shadow-xs">
          <div className="flex min-w-0 items-center gap-2">
            <AlertTriangle className="h-4 w-4 shrink-0 text-rose-600" />
            <span className="break-words">{errorMsg}</span>
          </div>
          <div className="flex shrink-0 items-center gap-1.5">
            {hasSources && !generating && (
              <button
                type="button"
                onClick={() => void runGeneration()}
                className="rounded-lg bg-rose-600 px-2.5 py-1 text-[11px] font-bold text-white transition hover:bg-rose-700"
              >
                Retry Generate
              </button>
            )}
            <button
              type="button"
              onClick={() => setErrorMsg(null)}
              aria-label="Dismiss error"
              className="rounded-lg p-1 text-rose-500 transition hover:bg-rose-100 hover:text-rose-800"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      )}

      {/* Bento Soft-Lavender Hero Banner with Animated Winking Girl Mascot */}
      <section className="relative overflow-hidden rounded-2xl border border-violet-200/80 bg-gradient-to-r from-[#ECE7FF] via-[#F3EFFF] to-[#E5F0FF] px-5 py-3 shadow-xs sm:px-6 sm:py-3.5">
        <div className="flex flex-col items-start justify-between gap-3 sm:flex-row sm:items-center">
          <div className="relative z-10 max-w-xl space-y-1">
            <h1 className="text-lg font-extrabold tracking-tight text-slate-900 sm:text-[22px] sm:leading-snug">
              Turn your study material into{" "}
              <span className="bg-gradient-to-r from-violet-600 to-indigo-600 bg-clip-text text-transparent">
                exam-ready content
              </span>{" "}
              <Sparkles className="animate-sparkle-twinkle inline h-4 w-4 text-amber-500" />
            </h1>
            <p className="text-xs font-semibold text-slate-600">
              Notes &nbsp;•&nbsp; PPT Answers &nbsp;•&nbsp; Cheat Sheets &nbsp;•&nbsp; Question Papers
            </p>
            <svg viewBox="0 0 180 14" className="h-2.5 w-36 text-violet-500" aria-hidden="true">
              <path
                d="M2 10 Q 90 1, 178 9"
                fill="none"
                stroke="currentColor"
                strokeWidth="3"
                strokeLinecap="round"
              />
            </svg>
          </div>

          {/* Animated Winking Topio Girl Mascot + Twinkling Sparkles */}
          <div className="relative hidden shrink-0 items-end justify-end sm:flex">
            <span className="animate-sparkle-twinkle absolute top-1 -left-4 text-violet-500">✦</span>
            <span
              className="animate-sparkle-twinkle absolute top-5 right-0 text-amber-400"
              style={{ animationDelay: "0.9s" }}
            >
              ✦
            </span>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/topio-girl-mascot.png"
              alt="Topio cheerful student mascot"
              className="animate-girl-lively -mb-3.5 h-28 w-auto object-contain drop-shadow-md sm:h-32"
            />
          </div>
        </div>
      </section>

      {/* Main Bento 2-Pane Desk: Left Unified Controls + Right Live Preview */}
      <div className="grid grid-cols-1 gap-3 xl:grid-cols-12">
        {/* Left Control Desk — Single Compact Unified Bento Card */}
        <div className="xl:col-span-7">
          <div className="space-y-3 rounded-2xl border border-white/95 bg-white/92 p-3.5 shadow-xs backdrop-blur-md">
            {/* 1. Role-Scoped Choose Your Track */}
            <div>
              <div className="mb-2 flex items-center justify-between gap-2">
                <div className="flex items-center gap-1.5 text-xs font-extrabold text-slate-900">
                  <Users className="h-4 w-4 text-violet-600" />
                  <span>Choose Your Track</span>
                </div>
                {accountRole === "teacher" && (
                  <div className="inline-flex rounded-xl bg-slate-100 p-0.5 text-[10px] font-bold">
                    <button
                      type="button"
                      onClick={() => setMode("school_cbse")}
                      className={`rounded-lg px-2 py-1 transition ${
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
                      className={`rounded-lg px-2 py-1 transition ${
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
                <div className="rounded-xl border-2 border-indigo-500 bg-indigo-50/75 px-3 py-2.5 shadow-xs">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2.5">
                      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-white">
                        <Building2 className="h-4 w-4" />
                      </span>
                      <div>
                        <div className="text-xs font-extrabold text-slate-900">
                          Teacher (School / Coaching)
                        </div>
                        <p className="text-[10px] font-medium text-slate-600">
                          Generate question papers, answer keys, notes, PPTs &amp; cheat sheets
                        </p>
                      </div>
                    </div>
                    <CheckCircle2 className="h-4 w-4 shrink-0 text-indigo-600" />
                  </div>
                </div>
              ) : (
                <div className="grid grid-cols-2 gap-2.5">
                  <button
                    type="button"
                    onClick={() => setStudioTrack("school_student")}
                    className={`relative flex items-center gap-2.5 rounded-xl border-2 px-3 py-2 text-left transition ${
                      studioTrack === "school_student"
                        ? "border-violet-500 bg-violet-50/80 shadow-xs"
                        : "border-slate-200/80 bg-white hover:border-violet-300 hover:bg-violet-50/30"
                    }`}
                  >
                    {studioTrack === "school_student" && (
                      <CheckCircle2 className="absolute top-2 right-2 h-3.5 w-3.5 text-violet-600" />
                    )}
                    <span
                      className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${
                        studioTrack === "school_student"
                          ? "bg-violet-600 text-white"
                          : "bg-violet-100 text-violet-700"
                      }`}
                    >
                      <School className="h-4 w-4" />
                    </span>
                    <div>
                      <div className="text-xs font-extrabold text-slate-900">School (6–12)</div>
                      <div className="text-[10px] font-medium text-slate-500">NCERT &amp; Syllabus</div>
                    </div>
                  </button>

                  <button
                    type="button"
                    onClick={() => setStudioTrack("college_student")}
                    className={`relative flex items-center gap-2.5 rounded-xl border-2 px-3 py-2 text-left transition ${
                      studioTrack === "college_student"
                        ? "border-sky-500 bg-sky-50/80 shadow-xs"
                        : "border-slate-200/80 bg-white hover:border-sky-300 hover:bg-sky-50/30"
                    }`}
                  >
                    {studioTrack === "college_student" && (
                      <CheckCircle2 className="absolute top-2 right-2 h-3.5 w-3.5 text-sky-600" />
                    )}
                    <span
                      className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${
                        studioTrack === "college_student"
                          ? "bg-sky-600 text-white"
                          : "bg-sky-100 text-sky-700"
                      }`}
                    >
                      <GraduationCap className="h-4 w-4" />
                    </span>
                    <div>
                      <div className="text-xs font-extrabold text-slate-900">College</div>
                      <div className="text-[10px] font-medium text-slate-500">B.Tech / Engineering</div>
                    </div>
                  </button>
                </div>
              )}
            </div>

            <div className="border-t border-slate-100 pt-2.5">
              {/* 2. Select Your Source (Bento MultiPdfDropzone) */}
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
                pyqText={pyqText}
                setPyqText={setPyqText}
                pyqHashes={pyqHashes}
                setPyqHashes={setPyqHashes}
                xeroxResult={xeroxResult}
                setXeroxResult={setXeroxResult}
                extractedQuestions={extractedQuestions}
                setExtractedQuestions={setExtractedQuestions}
                setExtraDiagrams={setExtraDiagrams}
                onCollegeMetaChange={setCollegeMeta}
              />
            </div>

            {/* 3. Output Format (Full Width — Notes | PPT | Cheat Sheet | Question Paper | Assignments) */}
            <div className="space-y-3 border-t border-slate-100 pt-2.5">
              <div className="space-y-2">
                <div className="flex items-center gap-1.5 text-xs font-extrabold text-slate-900">
                  <Wand2 className="h-4 w-4 text-violet-600" />
                  <span>Output Format</span>
                </div>
                <div
                  className={`grid grid-cols-2 gap-2 ${
                    showCollegeAssignments ? "sm:grid-cols-5" : "sm:grid-cols-4"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => selectFormat("notes")}
                    className={`flex min-w-0 flex-col items-start overflow-hidden rounded-xl border px-2.5 py-2 text-left transition ${
                      activeFormatKey === "notes"
                        ? "border-violet-500 bg-violet-50 text-violet-950 ring-2 ring-violet-200/80"
                        : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    <span className="inline-flex max-w-full items-center gap-1 text-xs font-extrabold">
                      <FileText className="h-3.5 w-3.5 shrink-0 text-violet-600" />
                      <span className="truncate">Notes</span>
                    </span>
                    <span className="mt-0.5 truncate text-[10px] font-medium text-slate-500">
                      Zoom &amp; read
                    </span>
                  </button>

                  <button
                    type="button"
                    onClick={() => selectFormat("ppt")}
                    className={`flex min-w-0 flex-col items-start overflow-hidden rounded-xl border px-2.5 py-2 text-left transition ${
                      activeFormatKey === "ppt"
                        ? "border-indigo-500 bg-indigo-50 text-indigo-950 ring-2 ring-indigo-200/80"
                        : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    <span className="inline-flex max-w-full items-center gap-1 text-xs font-extrabold">
                      <Presentation className="h-3.5 w-3.5 shrink-0 text-indigo-600" />
                      <span className="truncate">PPT</span>
                    </span>
                    <span className="mt-0.5 truncate text-[10px] font-medium text-slate-500">
                      Exam answers
                    </span>
                  </button>

                  <button
                    type="button"
                    onClick={() => selectFormat("cheat_sheet")}
                    className={`flex min-w-0 flex-col items-start overflow-hidden rounded-xl border px-2.5 py-2 text-left transition ${
                      activeFormatKey === "cheat_sheet"
                        ? "border-pink-500 bg-pink-50 text-pink-950 ring-2 ring-pink-200/80"
                        : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    <span className="inline-flex max-w-full items-center gap-1 text-xs font-extrabold">
                      <FileSpreadsheet className="h-3.5 w-3.5 shrink-0 text-pink-600" />
                      <span className="truncate">Cheat Sheet</span>
                    </span>
                    <span className="mt-0.5 truncate text-[10px] font-medium text-slate-500">
                      Vertical A4
                    </span>
                  </button>

                  <button
                    type="button"
                    onClick={() => selectFormat("question_paper")}
                    className={`flex min-w-0 flex-col items-start overflow-hidden rounded-xl border px-2.5 py-2 text-left transition ${
                      activeFormatKey === "question_paper"
                        ? "border-sky-500 bg-sky-50 text-sky-950 ring-2 ring-sky-200/80"
                        : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    <span className="inline-flex max-w-full items-center gap-1 text-xs font-extrabold">
                      <FileCheck2 className="h-3.5 w-3.5 shrink-0 text-sky-600" />
                      <span className="truncate">Question Paper</span>
                    </span>
                    <span className="mt-0.5 truncate text-[10px] font-medium text-slate-500">
                      5–100M &amp; key
                    </span>
                  </button>

                  {showCollegeAssignments && (
                    <button
                      type="button"
                      onClick={() => selectFormat("assignment_solutions")}
                      className={`col-span-2 flex min-w-0 flex-col items-start overflow-hidden rounded-xl border px-2.5 py-2 text-left transition sm:col-span-1 ${
                        activeFormatKey === "assignment_solutions"
                          ? "border-emerald-500 bg-emerald-50 text-emerald-950 ring-2 ring-emerald-200/80"
                          : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      <span className="inline-flex max-w-full items-center gap-1 text-xs font-extrabold">
                        <ClipboardCheck className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
                        <span className="truncate">Assignments</span>
                      </span>
                      <span className="mt-0.5 truncate text-[10px] font-medium text-slate-500">
                        Upload &amp; solve
                      </span>
                    </button>
                  )}
                </div>
                {showCollegeAssignments && activeFormatKey === "assignment_solutions" && (
                  <p className="rounded-xl border border-emerald-200 bg-emerald-50/75 px-3 py-1.5 text-[11px] font-semibold text-emerald-900">
                    Upload your assignment PDF (or paste questions) above — get concise point-wise
                    solutions covering every criterion, step-by-step derivations, and verified final answers.
                  </p>
                )}
              </div>

              {/* Subject & Language Side-by-Side Row */}
              <div className="grid grid-cols-1 gap-3 border-t border-slate-100 pt-3 sm:grid-cols-12">
                <div className="sm:col-span-7">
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
                    className="w-full rounded-xl border border-slate-200 bg-white/90 px-3 py-2 text-xs font-semibold text-slate-900 outline-none focus:border-violet-400 focus:ring-2 focus:ring-violet-100"
                  />
                </div>

                <div className="sm:col-span-5">
                  <div className="mb-1 text-[11px] font-bold text-slate-600">Language</div>
                  {isCheatSheet ? (
                    <div
                      title="Cheat Sheets are always generated in Simple English for maximum clarity."
                      className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl border border-pink-200 bg-pink-50 px-3 py-2 text-xs font-bold text-pink-800"
                    >
                      <Lock className="h-3.5 w-3.5" />
                      Simple English
                    </div>
                  ) : (
                    <div className="grid grid-cols-2 rounded-xl bg-slate-100 p-1">
                      <button
                        type="button"
                        onClick={() => setLanguage("Hinglish")}
                        className={`rounded-lg px-2.5 py-1.5 text-xs font-bold transition ${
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
                        className={`rounded-lg px-2.5 py-1.5 text-xs font-bold transition ${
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

              {/* School Presets & Class Level (shown when in School mode) */}
              {mode === "school_cbse" && (
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <div className="mb-1 text-[11px] font-bold text-slate-600">Subject Presets</div>
                    <div className="flex flex-wrap gap-1">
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
                  </div>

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
                </div>
              )}

            {outputKind === "cbse_paper" && (
              <div className="space-y-2.5">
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

                {isMapSubject && (
                  <div className="rounded-2xl border border-amber-200/90 bg-amber-50/70 p-3 text-[11px]">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5 font-extrabold text-amber-950">
                        <MapPin className="h-3.5 w-3.5 text-amber-600" />
                        <span>Map Question Chapters (Geography &amp; History · Classes 6–12)</span>
                      </div>
                      {availableMapChapters.length > 0 && (
                        <div className="flex items-center gap-2 text-[10px] font-bold">
                          <button
                            type="button"
                            onClick={() => setSelectedMapChapters(availableMapChapters)}
                            className="text-amber-800 hover:underline"
                          >
                            Select All
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setSelectedMapChapters([]);
                              setCustomMapChaptersInput("");
                            }}
                            className="text-slate-500 hover:text-rose-600"
                          >
                            Clear
                          </button>
                        </div>
                      )}
                    </div>
                    <p className="mt-0.5 text-[10px] text-amber-800/90">
                      Pick the specific chapter(s) to take CBSE Map Skill-Based questions from (optional).
                    </p>
                    {availableMapChapters.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {availableMapChapters.map((chTitle) => {
                          const active = selectedMapChapters.includes(chTitle);
                          return (
                            <button
                              key={chTitle}
                              type="button"
                              onClick={() => toggleMapChapter(chTitle)}
                              className={`inline-flex items-center gap-1 rounded-lg border px-2 py-1 text-[10px] font-bold transition ${
                                active
                                  ? "border-amber-600 bg-amber-600 text-white shadow-xs"
                                  : "border-amber-200 bg-white text-slate-700 hover:bg-amber-100/70"
                              }`}
                            >
                              <MapPin className="h-2.5 w-2.5" />
                              <span className="max-w-[200px] truncate">{chTitle}</span>
                            </button>
                          );
                        })}
                      </div>
                    )}
                    <input
                      type="text"
                      value={customMapChaptersInput}
                      onChange={(e) => setCustomMapChaptersInput(e.target.value)}
                      placeholder={
                        availableMapChapters.length > 0
                          ? "Or type additional map chapters (comma-separated)"
                          : "Type chapter names for Map questions (e.g., Water Resources, Nationalism in India)"
                      }
                      className="mt-2 w-full rounded-lg border border-amber-200 bg-white px-2.5 py-1.5 text-[11px] font-medium text-slate-800 outline-none focus:border-amber-500"
                    />
                  </div>
                )}

                {accountRole === "teacher" && (
                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-indigo-200/80 bg-indigo-50/60 px-3 py-2 text-[11px]">
                    <label className="flex cursor-pointer items-center gap-2 font-bold text-indigo-950">
                      <input
                        type="checkbox"
                        checked={applyTestBranding}
                        onChange={(e) => setApplyTestBranding(e.target.checked)}
                        className="h-3.5 w-3.5 accent-indigo-600"
                      />
                      <span>
                        Connect Institute Test Series Branding
                        {savedBranding.enabled
                          ? ` (${savedBranding.institute_name || "Custom"} · ${
                              savedBranding.include_logo && savedBranding.logo_data_url
                                ? "Logo + Header"
                                : "Text Header"
                            })`
                          : " (Configure name/logo)"}
                      </span>
                    </label>
                    <Link
                      href="/branding"
                      className="font-extrabold text-indigo-700 hover:underline"
                    >
                      Edit Logo / Branding →
                    </Link>
                  </div>
                )}
              </div>
            )}

            {/* Active Sources Readiness Strip */}
            {hasSources && (
              <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-emerald-200/80 bg-emerald-50/60 px-3 py-1.5 text-[10px] font-bold text-emerald-900">
                <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
                <span>Ready:</span>
                {hasPdfs && (
                  <span className="rounded-full bg-white px-2 py-0.5 text-emerald-800 shadow-xs">
                    {ingestResult?.pdf_count} PDF{(ingestResult?.pdf_count ?? 0) > 1 ? "s" : ""}
                  </span>
                )}
                {hasSyllabus && (
                  <span className="rounded-full bg-white px-2 py-0.5 text-sky-800 shadow-xs">
                    Syllabus
                  </span>
                )}
                {extractedQuestions.length > 0 ? (
                  <span className="rounded-full bg-white px-2 py-0.5 text-violet-800 shadow-xs">
                    {extractedQuestions.length} PYQs Parsed
                  </span>
                ) : hasPyqSource ? (
                  <span className="rounded-full bg-white px-2 py-0.5 text-amber-800 shadow-xs">
                    PYQ Reference
                  </span>
                ) : null}
                {(ingestResult?.diagrams?.length ?? 0) + extraDiagrams.length > 0 && (
                  <span className="rounded-full bg-white px-2 py-0.5 text-indigo-800 shadow-xs">
                    {(ingestResult?.diagrams?.length ?? 0) + extraDiagrams.length} Diagrams
                  </span>
                )}
              </div>
            )}

            {/* Primary CTA Button */}
            <button
              type="button"
              disabled={!hasSources || generating}
              onClick={() => void runGeneration()}
              className={`flex w-full items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-extrabold text-white shadow-sm transition ${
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
        </div>

        {/* Right Live Preview Pane */}
        <div className="xl:col-span-5">
          <div className="flex h-full min-h-[460px] flex-col rounded-2xl border border-white/95 bg-white/92 p-3.5 shadow-xs backdrop-blur-md">
            <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2">
              <div className="flex items-center gap-2 text-xs font-extrabold text-slate-900">
                <Eye className="h-4 w-4 text-violet-600" />
                <span>Live Preview</span>
                {activeDoc && (activeDoc.doc_type === "school_notes" || activeDoc.doc_type === "college_notes") && (
                  <div className="inline-flex rounded-lg bg-slate-100 p-0.5 text-[10px] font-bold">
                    <button
                      type="button"
                      onClick={() => setOutputView("notes")}
                      className={`rounded-md px-2 py-0.5 transition ${
                        outputView === "notes" ? "bg-white text-violet-700 shadow-xs" : "text-slate-600"
                      }`}
                    >
                      Notes
                    </button>
                    <button
                      type="button"
                      onClick={() => setOutputView("ppt")}
                      className={`rounded-md px-2 py-0.5 transition ${
                        outputView === "ppt" ? "bg-white text-indigo-700 shadow-xs" : "text-slate-600"
                      }`}
                    >
                      PPT Slides
                    </button>
                  </div>
                )}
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

            {generating ? (
              <div className="flex flex-1 flex-col justify-between space-y-4 rounded-2xl border border-violet-100 bg-gradient-to-br from-violet-50/70 via-white to-sky-50/70 p-4">
                <div className="space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-violet-100 px-3 py-1 text-[11px] font-extrabold text-violet-800">
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      Generating with AI
                    </span>
                    <span className="rounded-full bg-white px-2.5 py-0.5 font-mono text-[11px] font-bold text-slate-600 shadow-xs">
                      {elapsedSec}s elapsed
                    </span>
                  </div>
                  <p className="text-xs font-bold text-slate-800">
                    {loadingStage || "Building exam-ready study material..."}
                  </p>
                  <div className="space-y-1.5 pt-1 text-[11px] font-semibold">
                    {[
                      "1. Shared Study Library Cache Check",
                      "2. Syllabus & PYQ Question Alignment",
                      "3. Verified Formulas, Proofs & Dry-Run Code",
                      "4. Interactive Plots & Print PDF / PPTX Export",
                    ].map((stepLabel, sIdx) => {
                      const activeStep =
                        loadingStage.toLowerCase().includes("render") || loadingStage.toLowerCase().includes("diagram")
                          ? 3
                          : loadingStage.toLowerCase().includes("generating")
                            ? 2
                            : loadingStage.toLowerCase().includes("found")
                              ? 3
                              : 1;
                      const done = sIdx < activeStep;
                      const curr = sIdx === activeStep;
                      return (
                        <div
                          key={stepLabel}
                          className={`flex items-center gap-2 rounded-lg px-2.5 py-1.5 ${
                            curr
                              ? "border border-violet-200 bg-white text-violet-900 shadow-xs"
                              : done
                                ? "bg-emerald-50/80 text-emerald-800"
                                : "text-slate-400"
                          }`}
                        >
                          {done ? (
                            <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
                          ) : curr ? (
                            <Loader2 className="h-3.5 w-3.5 shrink-0 animate-spin text-violet-600" />
                          ) : (
                            <span className="h-2 w-2 shrink-0 rounded-full bg-slate-300" />
                          )}
                          <span>{stepLabel}</span>
                        </div>
                      );
                    })}
                  </div>
                </div>
                <div className="space-y-2 animate-pulse pt-2">
                  <div className="h-3 w-3/4 rounded-full bg-violet-100" />
                  <div className="h-16 w-full rounded-xl bg-slate-100" />
                  <div className="h-12 w-5/6 rounded-xl bg-sky-100/70" />
                </div>
              </div>
            ) : previewBody ? (
              <div className="flex-1 overflow-y-auto pr-1">{previewBody}</div>
            ) : lastCheatSheet ? (
              <div className="space-y-2 rounded-2xl border border-pink-200 bg-pink-50/55 p-3 text-xs">
                <div className="font-extrabold text-pink-900">{lastCheatSheet.title}</div>
                <p className="text-[11px] text-pink-800">
                  Last generated Cheat Sheet preview ready. Generate again to refresh exports.
                </p>
              </div>
            ) : (
              <div className="flex flex-1 flex-col items-center justify-center px-2 py-3 text-center">
                {/* Animated Study Buddy Character & Floating Glowing Showcase */}
                <div className="relative mb-3 flex h-48 w-full max-w-[270px] items-center justify-center rounded-2xl bg-gradient-to-br from-[#F3EFFF] via-[#EDF4FF] to-[#FCEEFF] p-3">
                  <span className="animate-sparkle-twinkle absolute top-3 left-4 text-violet-500">✦</span>
                  <span
                    className="animate-sparkle-twinkle absolute bottom-4 right-4 text-sky-500"
                    style={{ animationDelay: "1.1s" }}
                  >
                    ✦
                  </span>
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src="/topio-study-buddy.png"
                    alt="Topio study companion character"
                    className="animate-float-slow h-40 w-auto object-contain drop-shadow-md"
                  />
                </div>

                <h2 className="text-sm font-extrabold text-slate-900 sm:text-base">
                  Your AI study studio is ready!
                </h2>
                <p className="mt-1 max-w-xs text-[11px] text-slate-500">
                  Select your source, pick Notes, PPT, Cheat Sheet, or Question Paper, and click{" "}
                  <strong>Generate Content</strong>.
                </p>

                {/* 4 Compact Feature Pills */}
                <div className="mt-4 grid w-full grid-cols-2 gap-1.5 sm:grid-cols-4">
                  <div className="rounded-xl border border-slate-100 bg-slate-50/90 px-2 py-2 text-center">
                    <Zap className="mx-auto mb-0.5 h-3.5 w-3.5 text-amber-500" />
                    <div className="text-[10px] font-bold text-slate-700">Super Fast</div>
                  </div>
                  <div className="rounded-xl border border-slate-100 bg-slate-50/90 px-2 py-2 text-center">
                    <ShieldCheck className="mx-auto mb-0.5 h-3.5 w-3.5 text-emerald-500" />
                    <div className="text-[10px] font-bold text-slate-700">Accurate</div>
                  </div>
                  <div className="rounded-xl border border-slate-100 bg-slate-50/90 px-2 py-2 text-center">
                    <FileCheck2 className="mx-auto mb-0.5 h-3.5 w-3.5 text-sky-500" />
                    <div className="text-[10px] font-bold text-slate-700">Exam-Focused</div>
                  </div>
                  <div className="rounded-xl border border-slate-100 bg-slate-50/90 px-2 py-2 text-center">
                    <Heart className="mx-auto mb-0.5 h-3.5 w-3.5 text-rose-500" />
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

"use client";

import {
  BookOpen,
  Check,
  ClipboardList,
  FileText,
  Image as ImageIcon,
  Loader2,
  UploadCloud,
  X,
} from "lucide-react";
import { useEffect, useRef, useState, type DragEvent } from "react";

import {
  CollegeSyllabusSelector,
  type CollegeSelectionMeta,
} from "@/components/workspace/CollegeSyllabusSelector";
import { XeroxSplitComparison } from "@/components/workspace/XeroxSplitComparison";
import { useWorkspace } from "@/components/workspace/WorkspaceProvider";
import {
  extractPyqFiles,
  extractSyllabusFiles,
  getNcertCatalog,
  ingestNcertChapters,
  ingestPdfs,
  prepareNcertChapters,
  xeroxQuestionPaper,
  type ExtractedQuestionItem,
  type IngestResponse,
  type NcertBookInfo,
  type NcertClassCatalog,
  type XeroxPdfResponse,
} from "@/lib/api-client";
import type { DiagramAsset } from "@/lib/schemas";

interface MultiPdfDropzoneProps {
  classLevel: number;
  setClassLevel: (c: number) => void;
  subject: string;
  setSubject: (s: string) => void;
  ingestResult: IngestResponse | null;
  onIngestComplete: (res: IngestResponse | null) => void;
  syllabusTitle: string;
  setSyllabusTitle: (title: string) => void;
  syllabusText: string;
  setSyllabusText: (text: string) => void;
  pyqText?: string;
  setPyqText?: (text: string) => void;
  pyqHashes?: string[];
  setPyqHashes?: (hashes: string[]) => void;
  xeroxResult?: XeroxPdfResponse | null;
  setXeroxResult?: (xr: XeroxPdfResponse | null) => void;
  extractedQuestions?: ExtractedQuestionItem[];
  setExtractedQuestions?: (qs: ExtractedQuestionItem[]) => void;
  setExtraDiagrams?: (diags: DiagramAsset[]) => void;
  onCollegeMetaChange?: (meta: CollegeSelectionMeta) => void;
}

export function MultiPdfDropzone({
  classLevel,
  setClassLevel,
  subject,
  setSubject,
  ingestResult,
  onIngestComplete,
  syllabusTitle,
  setSyllabusTitle,
  syllabusText,
  setSyllabusText,
  pyqText = "",
  setPyqText,
  pyqHashes = [],
  setPyqHashes,
  xeroxResult = null,
  setXeroxResult,
  extractedQuestions = [],
  setExtractedQuestions,
  setExtraDiagrams,
  onCollegeMetaChange,
}: MultiPdfDropzoneProps) {
  const { mode, studioTrack, searchQuery } = useWorkspace();
  const canUseNcert = mode === "school_cbse" && studioTrack !== "college_student";
  const showPyqOption = mode === "college_ug";
  const [autoXeroxUpload, setAutoXeroxUpload] = useState<boolean>(false);

  const inputRef = useRef<HTMLInputElement | null>(null);
  const syllabusInputRef = useRef<HTMLInputElement | null>(null);
  const pyqInputRef = useRef<HTMLInputElement | null>(null);
  const [sourceTab, setSourceTab] = useState<"ncert" | "pdf" | "syllabus">(
    canUseNcert ? "ncert" : "pdf",
  );
  const [dragging, setDragging] = useState(false);
  const [syllabusDragging, setSyllabusDragging] = useState(false);
  const [pyqDragging, setPyqDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [extractingSyllabus, setExtractingSyllabus] = useState(false);
  const [extractingPyq, setExtractingPyq] = useState(false);
  const [syllabusFiles, setSyllabusFiles] = useState<string[]>([]);
  const [pyqFiles, setPyqFiles] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);

  // NCERT state
  const [catalogByClass, setCatalogByClass] = useState<Record<number, NcertClassCatalog>>({});
  const [catalogLoading, setCatalogLoading] = useState(false);
  const [selectedBookCode, setSelectedBookCode] = useState<string>("");
  const [selectedChapters, setSelectedChapters] = useState<number[]>([]);
  const [fetchingNcert, setFetchingNcert] = useState(false);
  const [fetchingStage, setFetchingStage] = useState<string>("");

  const hasPdfs = Boolean(ingestResult && ingestResult.documents.length > 0);
  const hasSyllabus = syllabusText.trim().length >= 10;

  // Keep active source tab valid when switching between School/Teacher and College
  useEffect(() => {
    if (!canUseNcert && sourceTab === "ncert") {
      setSourceTab("pdf");
    }
  }, [canUseNcert, sourceTab]);

  // Prefetch the full Classes 6-12 NCERT catalog once so class & subject switching is instant
  useEffect(() => {
    if (!canUseNcert) return;
    if (catalogByClass[classLevel]) return;
    let active = true;
    setCatalogLoading(true);
    void getNcertCatalog(undefined, { onStatus: (msg) => setFetchingStage(msg) })
      .then((res) => {
        if (!active) return;
        const nextMap: Record<number, NcertClassCatalog> = {};
        for (const entry of res.classes) {
          nextMap[entry.class_level] = entry;
        }
        setCatalogByClass((prev) => ({ ...prev, ...nextMap }));
      })
      .catch((err) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Could not load NCERT books.");
      })
      .finally(() => {
        if (active) setCatalogLoading(false);
      });
    return () => {
      active = false;
    };
  }, [canUseNcert, classLevel, catalogByClass]);

  const activeClassCatalog = catalogByClass[classLevel];
  const availableSubjects = activeClassCatalog?.subjects ?? [];
  const normSubj = subject.trim().toLowerCase();
  const matchedSubjectObj =
    availableSubjects.find((s) => s.subject.toLowerCase() === normSubj) ??
    (/^(geo|geography|history|political|civics|economics|sst|social)/.test(normSubj)
      ? availableSubjects.find((s) => s.subject.toLowerCase().includes("social"))
      : /^(physics|chem|chemistry|bio|biology)/.test(normSubj)
        ? availableSubjects.find((s) => s.subject.toLowerCase() === "science")
        : undefined) ??
    availableSubjects[0];
  const availableBooks: NcertBookInfo[] = matchedSubjectObj?.books ?? [];
  const activeBook: NcertBookInfo | undefined =
    availableBooks.find((b) => b.book_code === selectedBookCode) ?? availableBooks[0];

  // Auto-select the matching Geography / History textbook within Social Science (Classes 6-10)
  // without overwriting the user's chosen Subject label ("Geography" / "History" / "Physics").
  useEffect(() => {
    if (availableBooks.length === 0) return;
    if (normSubj.includes("geo")) {
      const geoBook = availableBooks.find((b) =>
        /contemporary india|resources and development|our environment|the earth/i.test(b.book_title),
      );
      if (geoBook && geoBook.book_code !== selectedBookCode) {
        setSelectedBookCode(geoBook.book_code);
        setSelectedChapters([]);
        return;
      }
    } else if (normSubj.includes("history")) {
      const histBook = availableBooks.find((b) =>
        /contemporary world|our pasts|themes/i.test(b.book_title),
      );
      if (histBook && histBook.book_code !== selectedBookCode) {
        setSelectedBookCode(histBook.book_code);
        setSelectedChapters([]);
        return;
      }
    }
    if (!availableBooks.some((b) => b.book_code === selectedBookCode)) {
      setSelectedBookCode(availableBooks[0].book_code);
      setSelectedChapters([]);
    }
  }, [availableBooks, selectedBookCode, normSubj]);

  function handleSelectBook(code: string) {
    setSelectedBookCode(code);
    setSelectedChapters([]);
  }

  function toggleChapter(chNum: number) {
    setSelectedChapters((prev) =>
      prev.includes(chNum) ? prev.filter((n) => n !== chNum) : [...prev, chNum].sort((a, b) => a - b),
    );
  }

  async function handleLoadNcertChapters() {
    if (!activeBook || selectedChapters.length === 0) return;
    setError(null);
    setFetchingNcert(true);
    const resolvedSubject = matchedSubjectObj?.subject || subject;
    try {
      // Pre-download each chapter individually into Render disk cache before extraction/cropping
      // so huge illustrated chapters (e.g. 16 MB Social Science) never combine download + parse into a single timeout.
      if (selectedChapters.length >= 1) {
        const batchSize = 1;
        for (let i = 0; i < selectedChapters.length; i += batchSize) {
          const chunk = selectedChapters.slice(i, i + batchSize);
          const doneCount = Math.min(i + chunk.length, selectedChapters.length);
          setFetchingStage(`Downloading chapters (${doneCount}/${selectedChapters.length})...`);
          try {
            await prepareNcertChapters(
              {
                class_level: classLevel,
                subject: resolvedSubject,
                book_code: activeBook.book_code,
                chapter_numbers: chunk,
              },
              { onStatus: (msg) => setFetchingStage(msg) },
            );
          } catch (prepErr) {
            // If an un-updated backend returns 404 for /prepare, fall straight through to /ingest
            const msg = prepErr instanceof Error ? prepErr.message : "";
            if (msg.includes("Not Found") || msg.includes("404")) break;
            throw prepErr;
          }
        }
      }

      setFetchingStage("Processing text & cropping diagrams...");
      const res = await ingestNcertChapters(
        {
          class_level: classLevel,
          subject: resolvedSubject,
          book_code: activeBook.book_code,
          chapter_numbers: selectedChapters,
        },
        { onStatus: (msg) => setFetchingStage(msg) },
      );
      onIngestComplete(res);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to fetch official NCERT chapter PDFs.",
      );
    } finally {
      setFetchingNcert(false);
      setFetchingStage("");
    }
  }

  async function handleFiles(fileList: FileList | null) {
    if (!fileList || fileList.length === 0) return;
    const readable = filterReadableFiles(fileList);
    const pdfs = readable.filter(
      (f) => f.type === "application/pdf" || f.name.toLowerCase().endsWith(".pdf"),
    );
    const images = readable.filter((f) => !pdfs.includes(f));

    if (pdfs.length === 0 && !(autoXeroxUpload && images.length > 0)) {
      setError(
        autoXeroxUpload
          ? "Please select valid Question Paper PDF or photo (PNG/JPG/WEBP) files."
          : "Please select valid PDF files.",
      );
      return;
    }

    setError(null);
    setUploading(true);
    setFetchingStage(
      autoXeroxUpload
        ? "Xeroxing scan, removing shadows & parsing Q1–Qn..."
        : "Extracting text & cropping textbook diagrams...",
    );
    try {
      if (pdfs.length > 0) {
        const res = await ingestPdfs(pdfs, {
          questionPaper: autoXeroxUpload,
          onStatus: (msg) => setFetchingStage(msg),
        });
        onIngestComplete(res);
        if (res.xerox) {
          setXeroxResult?.(res.xerox);
        }
        if (res.extracted_questions && res.extracted_questions.length > 0) {
          setExtractedQuestions?.(res.extracted_questions);
        }
      } else if (autoXeroxUpload && images.length > 0) {
        const xr = await xeroxQuestionPaper(images[0], {
          parseQuestions: true,
          onStatus: (msg) => setFetchingStage(msg),
        });
        setXeroxResult?.(xr);
        setExtractedQuestions?.(xr.extracted_questions ?? []);
        if (xr.diagrams?.length) {
          setExtraDiagrams?.(xr.diagrams);
        }
        if (xr.combined_text_for_prompt) {
          setPyqText?.(xr.combined_text_for_prompt);
          if (xr.source_hash) {
            setPyqHashes?.(Array.from(new Set([...pyqHashes, xr.source_hash])));
          }
          if (!syllabusText.trim()) {
            setSyllabusText(xr.combined_text_for_prompt);
          }
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to process PDFs.");
    } finally {
      setUploading(false);
      setFetchingStage("");
    }
  }

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragging(false);
    void handleFiles(e.dataTransfer.files);
  }

  function filterReadableFiles(fileList: FileList | null): File[] {
    if (!fileList || fileList.length === 0) return [];
    return Array.from(fileList).filter((f) => {
      const lower = f.name.toLowerCase();
      return (
        f.type.startsWith("image/") ||
        f.type === "application/pdf" ||
        lower.endsWith(".png") ||
        lower.endsWith(".jpg") ||
        lower.endsWith(".jpeg") ||
        lower.endsWith(".webp") ||
        lower.endsWith(".pdf")
      );
    });
  }

  function sanitizeExtractedTitle(raw: string | undefined | null): string | null {
    const clean = (raw ?? "").trim();
    if (!clean) return null;
    const letters = (clean.match(/[A-Za-z0-9]/g) ?? []).length;
    const denseLen = Math.max(1, clean.replace(/\s+/g, "").length);
    return letters >= 3 && letters / denseLen >= 0.55 ? clean : null;
  }

  async function handleSyllabusFiles(fileList: FileList | null) {
    if (!fileList || fileList.length === 0) return;
    const valid = filterReadableFiles(fileList);
    if (valid.length === 0) {
      setError("Please upload valid PNG, JPG, WEBP syllabus photos or PDF files.");
      return;
    }

    setError(null);
    setExtractingSyllabus(true);
    setFetchingStage("Reading syllabus from uploaded photo / PDF...");
    try {
      const res = await extractSyllabusFiles(valid, {
        onStatus: (msg) => setFetchingStage(msg),
      });
      const safeTitle = sanitizeExtractedTitle(res.extracted_title);
      if (!syllabusTitle.trim() && safeTitle) {
        setSyllabusTitle(safeTitle);
      }
      setSyllabusText(
        syllabusText.trim()
          ? `${syllabusText.trim()}\n\n${res.extracted_text}`
          : res.extracted_text,
      );
      setSyllabusFiles((prev) => Array.from(new Set([...prev, ...res.source_filenames])));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to extract syllabus photo/PDF.");
    } finally {
      setExtractingSyllabus(false);
      setFetchingStage("");
    }
  }

  function handleSyllabusDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setSyllabusDragging(false);
    void handleSyllabusFiles(e.dataTransfer.files);
  }

  async function handlePyqFiles(fileList: FileList | null) {
    if (!fileList || fileList.length === 0) return;
    const valid = filterReadableFiles(fileList);
    if (valid.length === 0) {
      setError("Please upload valid question paper PDFs (or scanned PNG/JPG pages).");
      return;
    }
    if (pyqFiles.length + valid.length > 3) {
      setError(
        "Maximum 3 question paper files allowed (up to 16 pages total). Click Clear to replace existing PYQs.",
      );
      return;
    }

    setError(null);
    setExtractingPyq(true);
    setFetchingStage("Analyzing uploaded question paper...");
    try {
      const res = await extractPyqFiles(valid, {
        onStatus: (msg) => setFetchingStage(msg),
      });
      const nextText = pyqText.trim()
        ? `${pyqText.trim()}\n\n${res.extracted_text}`
        : res.extracted_text;
      setPyqText?.(nextText);
      const nextHashes = Array.from(new Set([...pyqHashes, ...(res.source_hashes ?? [])]));
      setPyqHashes?.(nextHashes);
      setPyqFiles((prev) => Array.from(new Set([...prev, ...res.source_filenames])));
      if (res.xerox) {
        setXeroxResult?.(res.xerox);
      }
      if (res.extracted_questions && res.extracted_questions.length > 0) {
        const mergedQs = [...extractedQuestions];
        const seen = new Set(
          mergedQs.map((q) => `${q.question_number}:${q.question_text.slice(0, 60)}`),
        );
        for (const q of res.extracted_questions) {
          const key = `${q.question_number}:${q.question_text.slice(0, 60)}`;
          if (!seen.has(key)) {
            seen.add(key);
            mergedQs.push(q);
          }
        }
        setExtractedQuestions?.(mergedQs);
      }
      if (res.diagrams && res.diagrams.length > 0) {
        setExtraDiagrams?.(res.diagrams);
      }
      const safePyqTitle = sanitizeExtractedTitle(res.extracted_title);
      if (safePyqTitle && !syllabusTitle.trim()) {
        setSyllabusTitle(safePyqTitle);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to extract question paper PDF.");
    } finally {
      setExtractingPyq(false);
      setFetchingStage("");
    }
  }

  function handlePyqDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setPyqDragging(false);
    void handlePyqFiles(e.dataTransfer.files);
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-xs font-extrabold text-slate-900">
          <UploadCloud className="h-4 w-4 text-violet-600" />
          <span>Select Your Source</span>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {ingestResult && (
            <span className="inline-flex items-center gap-1 rounded-full bg-sky-100 px-2.5 py-0.5 text-[10px] font-bold text-sky-800">
              <ImageIcon className="h-3 w-3" />
              {ingestResult.documents.length} PDF · {ingestResult.diagrams.length} Diagrams
            </span>
          )}
          {hasSyllabus && (
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-0.5 text-[10px] font-bold text-emerald-800">
              <Check className="h-3 w-3" />
              {hasPdfs ? "Syllabus + PDF Combined" : "Syllabus Ready"}
            </span>
          )}
        </div>
      </div>

      {/* Bento Source Tiles matching Topio Studio */}
      {mode === "college_ug" && onCollegeMetaChange && (
        <CollegeSyllabusSelector
          setSubject={setSubject}
          setSyllabusTitle={setSyllabusTitle}
          setSyllabusText={setSyllabusText}
          onMetaChange={onCollegeMetaChange}
        />
      )}

      <div className={`grid gap-2 ${canUseNcert ? "grid-cols-1 sm:grid-cols-3" : "grid-cols-1 sm:grid-cols-2"}`}>
        {canUseNcert && (
          <button
            type="button"
            onClick={() => setSourceTab("ncert")}
            className={`group flex flex-col items-center justify-center rounded-xl border p-2 text-center transition ${
              sourceTab === "ncert"
                ? "border-violet-500 bg-violet-50/75 ring-2 ring-violet-200/80 shadow-xs"
                : "border-slate-200/90 bg-white hover:border-violet-300 hover:bg-violet-50/35"
            }`}
          >
            <span
              className={`mb-1 flex h-7 w-7 items-center justify-center rounded-lg transition ${
                sourceTab === "ncert"
                  ? "bg-gradient-to-br from-violet-600 to-pink-500 text-white"
                  : "bg-violet-100 text-violet-700"
              }`}
            >
              <BookOpen className="h-3.5 w-3.5" />
            </span>
            <span className="text-[11px] font-extrabold text-slate-900">NCERT Textbook</span>
            <span className="text-[10px] font-medium text-slate-500">Classes 6–12</span>
          </button>
        )}

        <button
          type="button"
          onClick={() => setSourceTab("pdf")}
          className={`group relative flex flex-col items-center justify-center rounded-xl border p-2 text-center transition ${
            sourceTab === "pdf"
              ? "border-violet-500 bg-violet-50/75 ring-2 ring-violet-200/80 shadow-xs"
              : "border-slate-200/90 bg-white hover:border-violet-300 hover:bg-violet-50/35"
          }`}
        >
          {hasPdfs && (
            <span className="absolute top-1.5 right-1.5 h-2 w-2 rounded-full bg-emerald-500" />
          )}
          <span
            className={`mb-1 flex h-7 w-7 items-center justify-center rounded-lg transition ${
              sourceTab === "pdf"
                ? "bg-gradient-to-br from-violet-600 to-sky-500 text-white"
                : "bg-sky-100 text-sky-700"
            }`}
          >
            <UploadCloud className="h-3.5 w-3.5" />
          </span>
          <span className="text-[11px] font-extrabold text-slate-900">Upload PDFs</span>
          <span className="text-[10px] font-medium text-slate-500">Up to 10 files</span>
        </button>

        <button
          type="button"
          onClick={() => setSourceTab("syllabus")}
          className={`group relative flex flex-col items-center justify-center rounded-xl border p-2 text-center transition ${
            sourceTab === "syllabus"
              ? "border-sky-500 bg-sky-50/75 ring-2 ring-sky-200/80 shadow-xs"
              : "border-slate-200/90 bg-white hover:border-sky-300 hover:bg-sky-50/35"
          }`}
        >
          {hasSyllabus && (
            <span className="absolute top-1.5 right-1.5 h-2 w-2 rounded-full bg-emerald-500" />
          )}
          <span
            className={`mb-1 flex h-7 w-7 items-center justify-center rounded-lg transition ${
              sourceTab === "syllabus"
                ? "bg-gradient-to-br from-sky-600 to-indigo-500 text-white"
                : "bg-indigo-100 text-indigo-700"
            }`}
          >
            <ClipboardList className="h-3.5 w-3.5" />
          </span>
          <span className="text-[11px] font-extrabold text-slate-900">Upload / Paste Syllabus</span>
          <span className="text-[10px] font-medium text-slate-500">Pic, PDF or Text</span>
        </button>
      </div>

      {sourceTab === "ncert" && canUseNcert ? (
        <div className="space-y-2 rounded-xl border border-slate-200/80 bg-slate-50/55 p-2.5">
          {/* Class Selector */}
          <div>
            <label className="mb-1 block text-[11px] font-bold text-slate-700">
              Select NCERT Class
            </label>
            <div className="grid grid-cols-7 gap-1">
              {[6, 7, 8, 9, 10, 11, 12].map((cls) => (
                <button
                  key={cls}
                  type="button"
                  onClick={() => {
                    setClassLevel(cls);
                    setSelectedChapters([]);
                  }}
                  className={`rounded-lg py-1 text-xs font-bold transition ${
                    classLevel === cls
                      ? "bg-violet-600 text-white shadow-xs"
                      : "bg-white/85 text-slate-700 hover:bg-violet-50"
                  }`}
                >
                  {cls}
                </button>
              ))}
            </div>
          </div>

          {catalogLoading && !activeClassCatalog ? (
            <div className="flex items-center gap-2 rounded-xl bg-white/75 p-3 text-xs font-semibold text-violet-700">
              <Loader2 className="h-4 w-4 animate-spin" />
              Loading Class {classLevel} NCERT subjects...
            </div>
          ) : (
            <>
              {/* Subject Dropdown */}
              <div>
                <label className="mb-1 block text-[11px] font-bold text-slate-700">
                  Subject (Class {classLevel})
                </label>
                <select
                  value={matchedSubjectObj?.subject || ""}
                  onChange={(e) => {
                    setSubject(e.target.value);
                    setSelectedChapters([]);
                  }}
                  className="w-full rounded-xl border border-slate-200 bg-white/95 px-2.5 py-1.5 text-xs font-semibold text-slate-900 outline-none focus:border-violet-400 focus:ring-2 focus:ring-violet-100"
                >
                  {availableSubjects.map((s) => (
                    <option key={s.subject} value={s.subject}>
                      {s.subject}
                    </option>
                  ))}
                </select>
              </div>

              {/* Textbook Picker (only shown when >1 book exists for Subject) */}
              {availableBooks.length > 1 && (
                <div>
                  <label className="mb-1 block text-[11px] font-bold text-slate-700">
                    NCERT Textbook
                  </label>
                  <select
                    value={activeBook?.book_code || ""}
                    onChange={(e) => handleSelectBook(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-white/95 px-2.5 py-1.5 text-xs font-semibold text-slate-900 outline-none focus:border-violet-400 focus:ring-2 focus:ring-violet-100"
                  >
                    {availableBooks.map((b) => (
                      <option key={b.book_code} value={b.book_code}>
                        {b.book_title}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              {/* Multi-Chapter Checkboxes */}
              {activeBook && (
                <div>
                  <div className="mb-1.5 flex items-center justify-between text-[11px]">
                    <span className="font-bold text-slate-700">
                      Chapters ({selectedChapters.length} selected)
                    </span>
                    <div className="flex items-center gap-2 font-semibold">
                      <button
                        type="button"
                        onClick={() =>
                          setSelectedChapters(
                            activeBook.chapters.slice(0, 10).map((c) => c.number),
                          )
                        }
                        className="text-violet-700 hover:underline"
                      >
                        Select All
                      </button>
                      {selectedChapters.length > 0 && (
                        <button
                          type="button"
                          onClick={() => setSelectedChapters([])}
                          className="text-slate-500 hover:text-rose-600"
                        >
                          Clear
                        </button>
                      )}
                    </div>
                  </div>

                  <div className="max-h-32 space-y-1 overflow-y-auto rounded-xl border border-slate-200/80 bg-white p-1.5">
                    {activeBook.chapters
                      .filter((ch) => {
                        const q = searchQuery.trim().toLowerCase();
                        if (!q) return true;
                        return (
                          ch.title.toLowerCase().includes(q) ||
                          `ch ${ch.number}`.includes(q) ||
                          String(ch.number) === q
                        );
                      })
                      .map((ch) => {
                      const checked = selectedChapters.includes(ch.number);
                      return (
                        <button
                          key={ch.number}
                          type="button"
                          onClick={() => toggleChapter(ch.number)}
                          className={`flex w-full items-start gap-2 rounded-lg px-2 py-1.5 text-left text-[11px] transition ${
                            checked
                              ? "bg-violet-100/90 font-bold text-violet-950"
                              : "font-medium text-slate-700 hover:bg-slate-100/80"
                          }`}
                        >
                          <span
                            className={`mt-0.5 flex h-3.5 w-3.5 shrink-0 items-center justify-center rounded border ${
                              checked
                                ? "border-violet-600 bg-violet-600 text-white"
                                : "border-slate-300 bg-white"
                            }`}
                          >
                            {checked && <Check className="h-2.5 w-2.5 stroke-[3]" />}
                          </span>
                          <span className="leading-snug">
                            Ch {ch.number}: {ch.title}
                          </span>
                        </button>
                      );
                    })}
                  </div>

                  <button
                    type="button"
                    disabled={selectedChapters.length === 0 || fetchingNcert}
                    onClick={() => void handleLoadNcertChapters()}
                    className={`mt-2.5 flex w-full items-center justify-center gap-1.5 rounded-xl py-2 text-xs font-extrabold transition ${
                      selectedChapters.length > 0 && !fetchingNcert
                        ? "bg-gradient-to-r from-violet-600 to-sky-600 text-white shadow-xs hover:brightness-105"
                        : "cursor-not-allowed bg-slate-200 text-slate-500"
                    }`}
                  >
                    {fetchingNcert ? (
                      <>
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        {fetchingStage || "Downloading NCERT Chapter PDFs..."}
                      </>
                    ) : selectedChapters.length > 0 ? (
                      `Load ${selectedChapters.length} NCERT Chapter${selectedChapters.length > 1 ? "s" : ""}`
                    ) : (
                      "Tick 1 or more chapters above"
                    )}
                  </button>
                  <p className="mt-1 text-center text-[10px] text-slate-500">
                    Fetches official chapters straight from NCERT &amp; crops all diagrams
                  </p>
                </div>
              )}
            </>
          )}
        </div>
      ) : sourceTab === "pdf" ? (
        <div className="space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-200/80 bg-emerald-50/55 px-3 py-1.5 text-[11px]">
            <label className="flex cursor-pointer items-center gap-2 font-bold text-emerald-950">
              <input
                type="checkbox"
                checked={autoXeroxUpload}
                onChange={(e) => setAutoXeroxUpload(e.target.checked)}
                className="h-3.5 w-3.5 rounded border-emerald-400 text-emerald-600 focus:ring-emerald-500"
              />
              <span>Upload Question Paper (Auto-Xerox + Parse Q1–Qn)</span>
            </label>
            <span className="rounded-full bg-white px-2 py-0.5 text-[9px] font-extrabold text-emerald-700">
              {autoXeroxUpload ? "Shadow Removal ON" : "Standard PDF"}
            </span>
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
              accept={
                autoXeroxUpload
                  ? "application/pdf,.pdf,image/png,image/jpeg,image/webp,.png,.jpg,.jpeg,.webp"
                  : "application/pdf,.pdf"
              }
              className="hidden"
              onChange={(e) => void handleFiles(e.target.files)}
            />
            {uploading ? (
              <div className="flex flex-col items-center gap-1.5 py-2 text-violet-700">
                <Loader2 className="h-6 w-6 animate-spin" />
                <span className="text-xs font-semibold">
                  {fetchingStage ||
                    (autoXeroxUpload
                      ? "Xeroxing scan, removing shadows & parsing Q1–Qn..."
                      : "Extracting text & cropping textbook diagrams...")}
                </span>
              </div>
            ) : (
              <div className="flex flex-col items-center gap-1 py-1">
                <UploadCloud className="h-6 w-6 text-violet-500" />
                <p className="text-xs font-bold text-slate-800">
                  {autoXeroxUpload
                    ? "Drop photographed Question Paper PDF or camera photo"
                    : "Drop 1 or more textbook / coaching / college PDFs"}
                </p>
                <p className="text-[11px] text-slate-500">
                  {canUseNcert
                    ? "Or use NCERT Books tab if you don't have PDFs downloaded"
                    : "You can also combine a Syllabus photo/PDF alongside your chapter PDFs"}
                </p>
              </div>
            )}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-sky-200/80 bg-sky-50/60 px-3 py-2 text-[11px]">
            <span className="font-semibold text-sky-950">
              {hasSyllabus
                ? "Syllabus attached — will combine with your Chapter PDFs"
                : "Have a Syllabus Pic / PDF too? Attach it with your chapter PDF"}
            </span>
            <button
              type="button"
              onClick={() => setSourceTab("syllabus")}
              className="rounded-lg bg-white px-2.5 py-1 font-bold text-sky-700 shadow-xs transition hover:bg-sky-100"
            >
              {hasSyllabus ? "Edit Syllabus →" : "+ Upload Syllabus Pic / PDF"}
            </button>
          </div>
        </div>
      ) : (
        <div className="space-y-2.5">
          {hasPdfs && (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-emerald-50/75 px-3 py-1.5 text-[11px] font-semibold text-emerald-900">
              <span>
                Combined Mode: {ingestResult?.pdf_count} Chapter PDF(s) already attached alongside this syllabus
              </span>
              <button
                type="button"
                onClick={() => setSourceTab("pdf")}
                className="font-bold text-emerald-700 underline"
              >
                View PDFs
              </button>
            </div>
          )}

          {/* Syllabus Pic / Photo or PDF Uploader */}
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setSyllabusDragging(true);
            }}
            onDragLeave={() => setSyllabusDragging(false)}
            onDrop={handleSyllabusDrop}
            onClick={() => syllabusInputRef.current?.click()}
            className={`cursor-pointer rounded-xl border-2 border-dashed px-3 py-2.5 text-center transition ${
              syllabusDragging
                ? "border-sky-500 bg-sky-50/85"
                : "border-sky-200 bg-sky-50/40 hover:border-sky-400 hover:bg-sky-50/75"
            }`}
          >
            <input
              ref={syllabusInputRef}
              type="file"
              multiple
              accept="image/png,image/jpeg,image/webp,application/pdf,.png,.jpg,.jpeg,.webp,.pdf"
              className="hidden"
              onChange={(e) => void handleSyllabusFiles(e.target.files)}
            />
            {extractingSyllabus ? (
              <div className="flex items-center justify-center gap-2 py-1 text-xs font-semibold text-sky-700">
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>{fetchingStage || "Reading syllabus from uploaded photo / PDF..."}</span>
              </div>
            ) : (
              <div className="flex flex-wrap items-center justify-center gap-2 py-0.5 text-xs">
                <ImageIcon className="h-4 w-4 shrink-0 text-sky-600" />
                <span className="font-bold text-slate-800">
                  Upload Syllabus Pic (PNG/JPG/WEBP) or Syllabus PDF
                </span>
                <span className="text-[11px] font-medium text-slate-500">
                  Auto-reads topics below (combine with Chapter PDFs)
                </span>
              </div>
            )}
          </div>

          {syllabusFiles.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5">
              {syllabusFiles.map((fname) => (
                <span
                  key={fname}
                  className="inline-flex items-center gap-1 rounded-full border border-sky-200 bg-white px-2.5 py-0.5 text-[10px] font-bold text-sky-900"
                >
                  <ImageIcon className="h-3 w-3 text-sky-600" />
                  {fname}
                </span>
              ))}
            </div>
          )}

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
                Syllabus / Topics (Uploaded or Pasted)
              </label>
              {(syllabusText.trim().length > 0 || syllabusFiles.length > 0) && (
                <button
                  type="button"
                  onClick={() => {
                    setSyllabusTitle("");
                    setSyllabusText("");
                    setSyllabusFiles([]);
                  }}
                  className="inline-flex items-center gap-0.5 text-[11px] font-semibold text-slate-500 hover:text-rose-600"
                >
                  <X className="h-3 w-3" /> Clear
                </button>
              )}
            </div>
            <textarea
              rows={5}
              value={syllabusText}
              onChange={(e) => setSyllabusText(e.target.value)}
              placeholder={
                "Upload a syllabus photo/PDF above OR copy & paste your syllabus here...\nExample:\nUnit 1: Process Management, FCFS, SJF, Round Robin Scheduling, Deadlocks.\nUnit 2: Paging, Segmentation, Virtual Memory, Page Replacement."
              }
              className="w-full rounded-xl border border-slate-200 bg-white/90 p-2.5 text-xs leading-relaxed text-slate-900 outline-none focus:border-sky-400 focus:ring-2 focus:ring-sky-100"
            />
            <div className="mt-1 flex items-center justify-between text-[10px] font-medium text-slate-500">
              <span>
                {hasPdfs
                  ? "Combines Syllabus checklist with your uploaded Chapter PDF(s)"
                  : "Generates strictly from these syllabus topics"}
              </span>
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
            <span>{ingestResult.pdf_count} Chapter / PDF(s) Ready</span>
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
                  <p className="truncate font-semibold text-slate-800">{doc.chapter_title}</p>
                  <p className="truncate text-[11px] text-slate-500">{doc.filename}</p>
                </div>
              </div>
              <span className="ml-2 shrink-0 rounded-md bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-600">
                {doc.page_count}p
              </span>
            </div>
          ))}
        </div>
      )}

      {/* Optional Previous-Year Question Paper PDF Uploader (College Mode) */}
      {showPyqOption && setPyqText && (
        <div className="rounded-xl border border-amber-200/90 bg-amber-50/45 p-3">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-1.5 text-xs font-extrabold text-slate-900">
              <ClipboardList className="h-4 w-4 text-amber-600" />
              <span>Previous Year Question Paper PDF</span>
              <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-800">
                Optional · Match Exam Level
              </span>
            </div>
            {(pyqText.trim().length > 0 || pyqFiles.length > 0) && (
              <button
                type="button"
                onClick={() => {
                  setPyqText("");
                  setPyqHashes?.([]);
                  setPyqFiles([]);
                  setExtractedQuestions?.([]);
                  setXeroxResult?.(null);
                }}
                className="inline-flex items-center gap-0.5 text-[11px] font-semibold text-slate-500 hover:text-rose-600"
              >
                <X className="h-3 w-3" /> Clear
              </button>
            )}
          </div>

          <div
            onDragOver={(e) => {
              e.preventDefault();
              setPyqDragging(true);
            }}
            onDragLeave={() => setPyqDragging(false)}
            onDrop={handlePyqDrop}
            onClick={() => pyqInputRef.current?.click()}
            className={`cursor-pointer rounded-xl border-2 border-dashed px-3 py-2 text-center transition ${
              pyqDragging
                ? "border-amber-500 bg-amber-50/90"
                : "border-amber-200 bg-white/75 hover:border-amber-400 hover:bg-amber-50/60"
            }`}
          >
            <input
              ref={pyqInputRef}
              type="file"
              multiple
              accept="application/pdf,.pdf,image/png,image/jpeg,image/webp,.png,.jpg,.jpeg,.webp"
              className="hidden"
              onChange={(e) => void handlePyqFiles(e.target.files)}
            />
            {extractingPyq ? (
              <div className="flex items-center justify-center gap-2 py-1 text-xs font-semibold text-amber-800">
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>{fetchingStage || "Analyzing uploaded question paper..."}</span>
              </div>
            ) : (
              <div className="space-y-0.5 py-0.5">
                <p className="text-[11px] font-bold text-slate-800">
                  Drop up to 3 PYQ PDFs (max 16 pages total) — leave blank if you don&apos;t have one
                </p>
                <p className="text-[10px] text-slate-500">
                  Calibrates notes, derivations, code &amp; question papers to your exam&apos;s exact difficulty
                </p>
              </div>
            )}
          </div>

          {(pyqFiles.length > 0 || pyqText.trim().length > 0) && (
            <div className="mt-2 flex flex-wrap items-center gap-1.5">
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-0.5 text-[10px] font-bold text-emerald-800">
                <Check className="h-3 w-3" />
                PYQ Calibration Active
              </span>
              {pyqFiles.map((fname) => (
                <span
                  key={fname}
                  className="inline-flex items-center gap-1 rounded-full border border-amber-200 bg-white px-2.5 py-0.5 text-[10px] font-bold text-amber-900"
                >
                  <FileText className="h-3 w-3 text-amber-600" />
                  {fname}
                </span>
              ))}
            </div>
          )}
        </div>
      )}

      {xeroxResult && (
        <XeroxSplitComparison xerox={xeroxResult} questions={extractedQuestions} />
      )}
    </div>
  );
}

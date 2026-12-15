import type {
  BrandingConfig,
  CbseQuestionPaperDocument,
  DiagramAsset,
  GenerationMode,
  OutputKind,
  OutputLanguage,
  TopioRenderPayload,
} from "@/lib/schemas";
import { createClient } from "@/lib/supabase/client";

export const PRODUCTION_BACKEND_URL = "https://topio.onrender.com";

function isNonLocalEnvironment(): boolean {
  if (typeof window !== "undefined") {
    return !/^(localhost|127\.0\.0\.1)$/i.test(window.location.hostname);
  }
  return process.env.NODE_ENV === "production";
}

function isLocalhostUrl(url: string): boolean {
  try {
    const parsed = new URL(url);
    return /^(localhost|127\.0\.0\.1)$/i.test(parsed.hostname);
  } catch {
    return false;
  }
}

export function sanitizeApiBaseUrl(raw?: string): string {
  const nonLocal = isNonLocalEnvironment();
  const fallback = nonLocal ? PRODUCTION_BACKEND_URL : "http://localhost:8000";
  const cleaned = (raw || "")
    .split(/NEXT_PUBLIC_[A-Z0-9_]+=/)[0]
    .trim()
    .replace(/\/+$/, "");
  if (!cleaned) return fallback;
  try {
    const parsed = new URL(cleaned);
    if (parsed.protocol === "http:" || parsed.protocol === "https:") {
      if (nonLocal && isLocalhostUrl(parsed.href)) {
        return PRODUCTION_BACKEND_URL;
      }
      return `${parsed.origin}${parsed.pathname}`.replace(/\/+$/, "");
    }
  } catch {
    // Fall back safely on malformed URL
  }
  return fallback;
}

export function getApiBaseUrl(): string {
  return sanitizeApiBaseUrl(
    process.env.NEXT_PUBLIC_API_URL || process.env.NEXT_PUBLIC_API_BASE_URL,
  );
}

export const API_BASE_URL = getApiBaseUrl();

const RETRYABLE_HTTP_STATUSES = new Set([502, 503, 504]);
let _warmPromise: Promise<boolean> | null = null;
let _lastWarmAt = 0;

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export async function warmUpBackend(force = false): Promise<boolean> {
  const now = Date.now();
  if (!force && _warmPromise && now - _lastWarmAt < 45_000) {
    return _warmPromise;
  }
  const startedAt = now;
  _lastWarmAt = startedAt;
  _warmPromise = (async () => {
    const base = getApiBaseUrl();
    for (let attempt = 0; attempt < 4; attempt += 1) {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 15_000);
      try {
        const res = await fetch(`${base}/health`, {
          method: "GET",
          cache: "no-store",
          signal: controller.signal,
        });
        clearTimeout(timer);
        if (res.ok) return true;
      } catch {
        clearTimeout(timer);
      }
      if (attempt < 3) {
        await sleep(2000 * (attempt + 1));
      }
    }
    if (_lastWarmAt === startedAt) {
      _warmPromise = null;
      _lastWarmAt = 0;
    }
    return false;
  })();
  return _warmPromise;
}

interface FetchRetryOptions {
  maxAttempts?: number;
  timeoutMs?: number;
  onStatus?: (message: string) => void;
}

function cleanDisplayErrorMessage(raw: unknown, fallback: string): string {
  if (!raw) return fallback;
  if (typeof raw === "object") {
    const obj = raw as Record<string, unknown>;
    if (obj.detail !== undefined) {
      return cleanDisplayErrorMessage(obj.detail, fallback);
    }
    if (typeof obj.message === "string" && obj.message.trim()) {
      return obj.message.trim();
    }
    return fallback;
  }
  const text = String(raw).trim();
  if (!text) return fallback;
  // Unwrap accidental stringified Python dict `{'message': '...', ...}` if ever received
  const dictMsgMatch = text.match(/['"]message['"]\s*:\s*['"]([^'"]+)['"]/);
  if (text.startsWith("{") && dictMsgMatch?.[1]) {
    return dictMsgMatch[1].trim();
  }
  if (text.includes("errors.pydantic.dev") || text.includes("validation_errors")) {
    return fallback;
  }
  return text;
}

async function fetchWithRetry(
  path: string,
  init: RequestInit = {},
  options: FetchRetryOptions = {},
): Promise<Response> {
  const maxAttempts = options.maxAttempts ?? 4;
  const timeoutMs = options.timeoutMs ?? 65_000;
  const base = getApiBaseUrl();
  const targetUrl = path.startsWith("http") ? path : `${base}${path.startsWith("/") ? "" : "/"}${path}`;

  let lastError: unknown = null;
  for (let attempt = 0; attempt < maxAttempts; attempt += 1) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      const res = await fetch(targetUrl, {
        ...init,
        signal: controller.signal,
      });
      clearTimeout(timer);

      if (!RETRYABLE_HTTP_STATUSES.has(res.status) || attempt === maxAttempts - 1) {
        return res;
      }
      options.onStatus?.("Waking cloud server... Please wait a few seconds...");
    } catch (err) {
      clearTimeout(timer);
      lastError = err;
      const isAbort = err instanceof Error && err.name === "AbortError";
      if (isAbort || attempt === maxAttempts - 1) {
        break;
      }
      options.onStatus?.(
        attempt === 0
          ? "Waking cloud server... Waiting for backend..."
          : "Still connecting to cloud server... Almost ready...",
      );
      // Probe /health until the container finishes cold-start or deploy restart
      const woke = await warmUpBackend(true);
      if (woke) {
        options.onStatus?.("Cloud server ready — retrying request...");
        continue;
      }
    }
    const backoffMs = Math.min(7000, 1600 * Math.pow(2, attempt));
    await sleep(backoffMs);
  }

  const rawMsg = lastError instanceof Error ? lastError.message : "";
  if (rawMsg.toLowerCase().includes("abort")) {
    throw new Error(
      "The file took longer than expected to analyze. Keep question paper bundles within 16 pages total across up to 3 PDFs and retry — processed files are cached.",
    );
  }
  throw new Error(
    "Could not reach the Topio cloud server (it may still be waking up). Please wait a few seconds and retry.",
  );
}

export interface ExtractedPdfSummary {
  pdf_index: number;
  filename: string;
  sha256_hash: string;
  chapter_title: string;
  page_count: number;
  full_text: string;
}

export interface ExtractedQuestionItem {
  question_number: string;
  unit: string;
  marks: number;
  question_text: string;
  topic_tag: string;
  has_diagram: boolean;
  diagram_caption: string;
  page_number: number;
  diagram_id?: string | null;
}

export interface XeroxPagePreview {
  page_number: number;
  before_url: string;
  after_url: string;
}

export interface XeroxPdfResponse {
  xerox_id: string;
  filename: string;
  page_count: number;
  raw_size_kb: number;
  xerox_size_kb: number;
  compression_saved_pct: number;
  needs_xerox: boolean;
  detection_reason: string;
  xerox_pdf_url: string;
  before_preview_url: string;
  after_preview_url: string;
  page_previews: XeroxPagePreview[];
  extracted_questions: ExtractedQuestionItem[];
  diagrams: DiagramAsset[];
  available_pdf_diagrams: { id: string; description: string }[];
  combined_text_for_prompt: string;
  source_hash: string;
}

export interface CollegeUnitInfo {
  unit_code: string;
  unit_title: string;
  topics: string;
}

export interface CollegeSubjectInfo {
  subject_code: string;
  subject_name: string;
  units: CollegeUnitInfo[];
}

export interface CollegeSemesterInfo {
  semester: number;
  subjects: CollegeSubjectInfo[];
}

export interface CollegeBranchInfo {
  branch_code: string;
  branch_name: string;
  semesters: CollegeSemesterInfo[];
}

export interface CollegeUniversityInfo {
  university_code: string;
  university_name: string;
  city: string;
  branches: CollegeBranchInfo[];
}

export interface CollegeCatalogResponse {
  universities: CollegeUniversityInfo[];
}

export interface PublicLibraryItem {
  id: string;
  output_kind: string;
  class_level: number | null;
  subject: string;
  chapter_names: string[];
  difficulty: string;
  language: string;
  source_label: string;
  created_at: string;
}

export interface IngestResponse {
  combined_hash: string;
  pdf_count: number;
  documents: ExtractedPdfSummary[];
  diagrams: DiagramAsset[];
  available_pdf_diagrams: { id: string; description: string }[];
  combined_text_for_prompt: string;
  xerox?: XeroxPdfResponse | null;
  extracted_questions?: ExtractedQuestionItem[];
}

export interface SyllabusExtractResponse {
  extracted_title: string;
  extracted_text: string;
  source_filenames: string[];
  source_hashes?: string[];
  xerox?: XeroxPdfResponse | null;
  extracted_questions?: ExtractedQuestionItem[];
  diagrams?: DiagramAsset[];
  available_pdf_diagrams?: { id: string; description: string }[];
}

export interface NcertChapterInfo {
  number: number;
  title: string;
}

export interface NcertBookInfo {
  book_code: string;
  book_title: string;
  chapter_count: number;
  chapters: NcertChapterInfo[];
}

export interface NcertSubjectInfo {
  subject: string;
  books: NcertBookInfo[];
}

export interface NcertClassCatalog {
  class_level: number;
  subjects: NcertSubjectInfo[];
}

export interface NcertCatalogResponse {
  classes: NcertClassCatalog[];
}

export interface NcertIngestRequest {
  class_level: number;
  subject: string;
  book_code: string;
  chapter_numbers: number[];
}

export interface GenerateRequestPayload {
  mode: GenerationMode;
  class_level: number | null;
  subject: string;
  language: OutputLanguage;
  output_kind: OutputKind;
  blueprint_id?: string | null;
  total_marks?: number;
  difficulty?: "Easy" | "Medium" | "Board-Level";
  input_pdf_hashes: string[];
  chapters: { name: string; content: string }[];
  combined_text?: string | null;
  reference_paper_text?: string | null;
  reference_paper_hashes?: string[];
  map_chapters?: string[];
  ingestion_diagrams?: DiagramAsset[];
  extracted_questions?: ExtractedQuestionItem[];
  university?: string | null;
  branch?: string | null;
  semester?: string | null;
  unit_code?: string | null;
  branding?: BrandingConfig;
}

export interface ExportUrls {
  pdf_url: string | null;
  pptx_url: string | null;
  png_url: string | null;
}

export interface GenerateResponse {
  request_hash: string;
  job_id: string | null;
  cache_hit: boolean;
  quota_remaining: number | null;
  daily_limit: number | null;
  exports: ExportUrls;
  payload: TopioRenderPayload;
}

export interface QuotaResponse {
  user_id: string;
  tier: string;
  daily_limit: number;
  used: number;
  remaining: number;
  allow_institute_branding: boolean;
  is_dev_bypass: boolean;
  backend_online?: boolean;
}

export interface HistoryItem {
  id: string;
  created_at: string;
  title: string;
  subject: string;
  mode: GenerationMode;
  output_kind: OutputKind;
  language: OutputLanguage;
  cache_hit: boolean;
  job_id: string | null;
  exports: ExportUrls;
}

export class QuotaExceededError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "QuotaExceededError";
  }
}

export const TOPIO_TOKEN_STORAGE_KEY = "topio_auth_token_v1";

export function getStoredAuthToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(TOPIO_TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function setStoredAuthToken(token: string): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(TOPIO_TOKEN_STORAGE_KEY, token);
  } catch {
    // ignore storage errors
  }
}

export function clearStoredAuthToken(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(TOPIO_TOKEN_STORAGE_KEY);
  } catch {
    // ignore storage errors
  }
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
  user_id: string;
  email: string;
  full_name: string;
  role: "student" | "teacher";
}

export async function authSignUp(payload: {
  email: string;
  password: string;
  full_name: string;
  role: "student" | "teacher";
}): Promise<AuthTokenResponse> {
  const res = await fetchWithRetry("/v1/auth/signup", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }, { maxAttempts: 3, timeoutMs: 30_000 });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(typeof err.detail === "string" ? err.detail : "Failed to create account.");
  }
  return res.json();
}

export async function authLogin(payload: {
  email: string;
  password: string;
}): Promise<AuthTokenResponse> {
  const res = await fetchWithRetry("/v1/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }, { maxAttempts: 3, timeoutMs: 30_000 });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(typeof err.detail === "string" ? err.detail : "Invalid email or password.");
  }
  return res.json();
}

export async function authGoogle(payload: {
  id_token: string;
  role: "student" | "teacher";
}): Promise<AuthTokenResponse> {
  const res = await fetchWithRetry("/v1/auth/google", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }, { maxAttempts: 3, timeoutMs: 30_000 });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(typeof err.detail === "string" ? err.detail : "Google sign-in failed.");
  }
  return res.json();
}

async function getAuthHeaders(): Promise<Record<string, string>> {
  try {
    const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
    const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
    if (url && key) {
      const supabase = createClient();
      const { data } = await supabase.auth.getSession();
      const token = data.session?.access_token;
      if (token) {
        return { Authorization: `Bearer ${token}` };
      }
    }
    const localToken = getStoredAuthToken();
    return localToken ? { Authorization: `Bearer ${localToken}` } : {};
  } catch {
    return {};
  }
}

export async function ingestPdfs(
  files: File[],
  options?: { onStatus?: (msg: string) => void; questionPaper?: boolean },
): Promise<IngestResponse> {
  const form = new FormData();
  for (const file of files) {
    form.append("files", file);
  }
  const authHeaders = await getAuthHeaders();
  const qp = options?.questionPaper ? "?question_paper=true" : "";
  const res = await fetchWithRetry(`/v1/pdfs/ingest${qp}`, {
    method: "POST",
    headers: authHeaders,
    body: form,
  }, { maxAttempts: 3, timeoutMs: 65_000, onStatus: options?.onStatus });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(cleanDisplayErrorMessage(err, "Failed to ingest PDF files."));
  }
  return res.json();
}

export async function xeroxQuestionPaper(
  file: File,
  options?: { parseQuestions?: boolean; onStatus?: (msg: string) => void },
): Promise<XeroxPdfResponse> {
  const form = new FormData();
  form.append("file", file);
  const authHeaders = await getAuthHeaders();
  const pq = options?.parseQuestions === false ? "false" : "true";
  const res = await fetchWithRetry(`/v1/pdfs/xerox?parse_questions=${pq}`, {
    method: "POST",
    headers: authHeaders,
    body: form,
  }, { maxAttempts: 3, timeoutMs: 65_000, onStatus: options?.onStatus });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(cleanDisplayErrorMessage(err, "Failed to Xerox-enhance uploaded question paper."));
  }
  return res.json();
}

export async function getCollegeCatalog(
  filters?: { university?: string; branch?: string; semester?: number },
): Promise<CollegeCatalogResponse> {
  const params = new URLSearchParams();
  if (filters?.university) params.set("university", filters.university);
  if (filters?.branch) params.set("branch", filters.branch);
  if (filters?.semester) params.set("semester", String(filters.semester));
  const qs = params.toString() ? `?${params.toString()}` : "";
  const res = await fetchWithRetry(`/v1/college/catalog${qs}`, {}, { maxAttempts: 3, timeoutMs: 30_000 });
  if (!res.ok) {
    throw new Error("Failed to load Delhi University & B.Tech syllabus catalog.");
  }
  return res.json();
}

export async function getPublicLibrary(
  filters?: { q?: string; outputKind?: string },
): Promise<{ items: PublicLibraryItem[]; total: number }> {
  const params = new URLSearchParams();
  if (filters?.q) params.set("q", filters.q);
  if (filters?.outputKind) params.set("output_kind", filters.outputKind);
  const qs = params.toString() ? `?${params.toString()}` : "";
  const res = await fetchWithRetry(`/v1/library/public${qs}`, {}, { maxAttempts: 3, timeoutMs: 25_000 });
  if (!res.ok) {
    return { items: [], total: 0 };
  }
  return res.json();
}

async function uploadExtractBundle(
  endpoint: "/v1/pdfs/syllabus-extract" | "/v1/pdfs/pyq-extract",
  files: File[],
  fallbackError: string,
  options?: { onStatus?: (msg: string) => void; timeoutMs?: number },
): Promise<SyllabusExtractResponse> {
  const form = new FormData();
  for (const file of files) {
    form.append("files", file);
  }
  const authHeaders = await getAuthHeaders();
  const res = await fetchWithRetry(endpoint, {
    method: "POST",
    headers: authHeaders,
    body: form,
  }, { maxAttempts: 3, timeoutMs: options?.timeoutMs ?? 95_000, onStatus: options?.onStatus });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(cleanDisplayErrorMessage(err, fallbackError));
  }
  return res.json();
}

export async function extractSyllabusFiles(
  files: File[],
  options?: { onStatus?: (msg: string) => void },
): Promise<SyllabusExtractResponse> {
  return uploadExtractBundle(
    "/v1/pdfs/syllabus-extract",
    files,
    "Failed to read syllabus image or PDF.",
    options,
  );
}

export async function extractPyqFiles(
  files: File[],
  options?: { onStatus?: (msg: string) => void },
): Promise<SyllabusExtractResponse> {
  if (files.length <= 1) {
    return uploadExtractBundle(
      "/v1/pdfs/pyq-extract",
      files,
      "Failed to extract text from question paper PDF.",
      { ...options, timeoutMs: 110_000 },
    );
  }

  // Process multi-PDF PYQ uploads one file at a time to avoid single-request timeouts across 12-16 pages
  const combinedTexts: string[] = [];
  const allFilenames: string[] = [];
  const allHashes: string[] = [];
  const allQuestions: ExtractedQuestionItem[] = [];
  const allDiagrams: DiagramAsset[] = [];
  const allPromptDiagrams: { id: string; description: string }[] = [];
  let firstTitle = "";
  let latestXerox: XeroxPdfResponse | null = null;
  let totalPages = 0;

  for (let i = 0; i < files.length; i += 1) {
    const file = files[i];
    options?.onStatus?.(`Analyzing question paper ${i + 1} of ${files.length} (${file.name})...`);
    const single = await uploadExtractBundle(
      "/v1/pdfs/pyq-extract",
      [file],
      `Failed to extract text from ${file.name}.`,
      { timeoutMs: 110_000 },
    );
    totalPages += single.xerox?.page_count ?? 0;
    if (totalPages > 16) {
      throw new Error(
        `Uploaded question papers total ${totalPages} pages. Please keep the bundle within 16 pages total across up to 3 PYQ PDFs.`,
      );
    }
    if (!firstTitle && single.extracted_title) {
      firstTitle = single.extracted_title;
    }
    if (single.extracted_text) {
      combinedTexts.push(single.extracted_text);
    }
    allFilenames.push(...(single.source_filenames ?? []));
    allHashes.push(...(single.source_hashes ?? []));
    if (single.extracted_questions?.length) {
      allQuestions.push(...single.extracted_questions);
    }
    if (single.diagrams?.length) {
      allDiagrams.push(...single.diagrams);
    }
    if (single.available_pdf_diagrams?.length) {
      allPromptDiagrams.push(...single.available_pdf_diagrams);
    }
    if (single.xerox) {
      latestXerox = single.xerox;
    }
  }

  return {
    extracted_title: firstTitle,
    extracted_text: combinedTexts.join("\n\n"),
    source_filenames: Array.from(new Set(allFilenames)),
    source_hashes: Array.from(new Set(allHashes)),
    xerox: latestXerox,
    extracted_questions: allQuestions,
    diagrams: allDiagrams,
    available_pdf_diagrams: allPromptDiagrams,
  };
}

export async function getNcertCatalog(
  classLevel?: number,
  options?: { onStatus?: (msg: string) => void },
): Promise<NcertCatalogResponse> {
  const qs = classLevel ? `?class_level=${classLevel}` : "";
  const res = await fetchWithRetry(`/v1/pdfs/ncert/catalog${qs}`, {}, {
    maxAttempts: 4,
    timeoutMs: 35_000,
    onStatus: options?.onStatus,
  });
  if (!res.ok) {
    throw new Error("Failed to load NCERT book catalog.");
  }
  return res.json();
}

export async function prepareNcertChapters(
  req: NcertIngestRequest,
  options?: { onStatus?: (msg: string) => void },
): Promise<{ ready_chapters: number[] }> {
  const authHeaders = await getAuthHeaders();
  const res = await fetchWithRetry("/v1/pdfs/ncert/prepare", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders,
    },
    body: JSON.stringify(req),
  }, { maxAttempts: 3, timeoutMs: 85_000, onStatus: options?.onStatus });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Failed to pre-download NCERT chapters.");
  }
  return res.json();
}

export async function ingestNcertChapters(
  req: NcertIngestRequest,
  options?: { onStatus?: (msg: string) => void },
): Promise<IngestResponse> {
  const authHeaders = await getAuthHeaders();
  const res = await fetchWithRetry("/v1/pdfs/ncert/ingest", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders,
    },
    body: JSON.stringify(req),
  }, { maxAttempts: 3, timeoutMs: 95_000, onStatus: options?.onStatus });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Failed to download selected NCERT chapters.");
  }
  return res.json();
}

export interface GenerateJobStartResponse {
  job_id: string;
  status: "queued" | "running" | "completed" | "failed";
  stage: string;
}

export interface GenerateJobStatusResponse {
  job_id: string;
  status: "queued" | "running" | "completed" | "failed";
  stage: string;
  result?: GenerateResponse | null;
  error?: string | null;
  error_code?: number | null;
}

export async function generateOutput(req: GenerateRequestPayload): Promise<GenerateResponse> {
  const authHeaders = await getAuthHeaders();
  const res = await fetchWithRetry("/v1/generate", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders,
    },
    body: JSON.stringify(req),
  }, { maxAttempts: 2, timeoutMs: 120_000 });
  if (res.status === 429) {
    const err = await res.json().catch(() => ({}));
    throw new QuotaExceededError(
      err.detail ||
        "Daily generation limit (3/day) reached. Upgrade to Topio Institute Pro for high-volume usage.",
    );
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    const message =
      typeof err.detail === "string"
        ? err.detail
        : err.detail?.message || "Generation failed. Please try again.";
    throw new Error(message);
  }
  return res.json();
}

export async function generateOutputWithPolling(
  req: GenerateRequestPayload,
  options?: { onStage?: (stage: string) => void },
): Promise<GenerateResponse> {
  const authHeaders = await getAuthHeaders();
  options?.onStage?.("Waking cloud server & checking shared study library...");

  const startRes = await fetchWithRetry("/v1/generate/start", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders,
    },
    body: JSON.stringify(req),
  }, {
    maxAttempts: 4,
    timeoutMs: 30_000,
    onStatus: (msg) => options?.onStage?.(msg),
  });

  if (startRes.status === 404) {
    options?.onStage?.("Generating exam-ready content with AI...");
    return generateOutput(req);
  }

  if (startRes.status === 429) {
    const err = await startRes.json().catch(() => ({}));
    throw new QuotaExceededError(
      err.detail ||
        "Daily generation limit (3/day) reached. Upgrade to Topio Institute Pro for high-volume usage.",
    );
  }

  if (!startRes.ok) {
    const err = await startRes.json().catch(() => ({ detail: startRes.statusText }));
    const message =
      typeof err.detail === "string"
        ? err.detail
        : err.detail?.message || "Could not start generation. Please try again.";
    throw new Error(message);
  }

  const startData = (await startRes.json()) as GenerateJobStartResponse;
  options?.onStage?.(startData.stage || "Generating study material...");

  const maxPollMs = 240_000;
  const startedAt = Date.now();
  while (Date.now() - startedAt < maxPollMs) {
    await sleep(2000);
    const statusRes = await fetchWithRetry(`/v1/generate/status/${encodeURIComponent(startData.job_id)}`, {
      method: "GET",
      headers: authHeaders,
      cache: "no-store",
    }, {
      maxAttempts: 4,
      timeoutMs: 20_000,
      onStatus: (msg) => options?.onStage?.(msg),
    });

    if (statusRes.status === 404) {
      throw new Error("Server restarted while generating. Please click Generate again.");
    }
    if (!statusRes.ok) {
      const err = await statusRes.json().catch(() => ({ detail: statusRes.statusText }));
      throw new Error(typeof err.detail === "string" ? err.detail : "Error checking generation progress.");
    }

    const statusData = (await statusRes.json()) as GenerateJobStatusResponse;
    if (statusData.stage) {
      options?.onStage?.(statusData.stage);
    }
    if (statusData.status === "completed" && statusData.result) {
      return statusData.result;
    }
    if (statusData.status === "failed") {
      const errMsg = cleanDisplayErrorMessage(
        statusData.error,
        "AI generation hit a temporary formatting snag. Please click Generate again.",
      );
      if (statusData.error_code === 429 && errMsg.toLowerCase().includes("daily generation limit")) {
        throw new QuotaExceededError(errMsg);
      }
      throw new Error(errMsg);
    }
  }

  throw new Error("Generation took longer than expected. Please retry.");
}

export async function getBlueprints(classLevel?: number, subject?: string) {
  const params = new URLSearchParams();
  if (classLevel) params.set("class_level", String(classLevel));
  if (subject) params.set("subject", subject);
  const qs = params.toString() ? `?${params.toString()}` : "";
  const res = await fetchWithRetry(`/v1/cbse/blueprints${qs}`, {}, { maxAttempts: 3, timeoutMs: 25_000 });
  if (!res.ok) {
    throw new Error("Failed to load CBSE blueprints.");
  }
  return res.json();
}

export interface DoubtChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface DoubtChatResponse {
  reply_markdown: string;
  model_used: string;
}

export async function askDoubtChat(payload: {
  messages: DoubtChatMessage[];
  language: OutputLanguage;
  subject?: string;
  mode?: GenerationMode;
  study_context?: string;
  image_data_url?: string;
}): Promise<DoubtChatResponse> {
  const authHeaders = await getAuthHeaders();
  const res = await fetchWithRetry("/v1/chat/ask", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders,
    },
    body: JSON.stringify(payload),
  }, { maxAttempts: 3, timeoutMs: 45_000 });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(typeof err.detail === "string" ? err.detail : "Could not get AI Tutor reply.");
  }
  return res.json();
}

export async function getQuota(): Promise<QuotaResponse> {
  try {
    const authHeaders = await getAuthHeaders();
    if (!authHeaders.Authorization) {
      return {
        user_id: "guest",
        tier: "free",
        daily_limit: 3,
        used: 0,
        remaining: 3,
        allow_institute_branding: false,
        is_dev_bypass: false,
        backend_online: true,
      };
    }
    const res = await fetchWithRetry("/v1/me/quota", {
      headers: authHeaders,
    }, { maxAttempts: 3, timeoutMs: 25_000 });
    if (!res.ok) {
      return {
        user_id: "local",
        tier: "free",
        daily_limit: 3,
        used: 0,
        remaining: 3,
        allow_institute_branding: false,
        is_dev_bypass: false,
        backend_online: res.status === 401,
      };
    }
    const data = (await res.json()) as QuotaResponse;
    return { ...data, backend_online: true };
  } catch {
    return {
      user_id: "local",
      tier: "free",
      daily_limit: 3,
      used: 0,
      remaining: 3,
      allow_institute_branding: false,
      is_dev_bypass: false,
      backend_online: false,
    };
  }
}

export function resolveExportUrl(pathOrUrl: string | null | undefined): string | null {
  if (!pathOrUrl) return null;
  if (pathOrUrl.startsWith("http://") || pathOrUrl.startsWith("https://")) {
    return pathOrUrl;
  }
  return `${getApiBaseUrl()}${pathOrUrl.startsWith("/") ? "" : "/"}${pathOrUrl}`;
}

export function resolveDiagramImageUrl(
  diagramId: string,
  combinedHash?: string | null,
  requestHash?: string | null,
): string {
  const params = new URLSearchParams();
  if (combinedHash) params.set("combined_hash", combinedHash);
  if (requestHash) params.set("request_hash", requestHash);
  const qs = params.toString() ? `?${params.toString()}` : "";
  return `${getApiBaseUrl()}/v1/exports/diagram/${encodeURIComponent(diagramId)}${qs}`;
}

const BRANDING_STORAGE_KEY = "topio_institute_branding_v1";
const HISTORY_STORAGE_KEY = "topio_generation_history_v1";
const ACTIVE_TEST_SERIES_KEY = "topio_active_test_series_v1";

export interface ActiveTestSeriesRecord {
  saved_at: string;
  request_payload: Omit<GenerateRequestPayload, "branding">;
  paper: CbseQuestionPaperDocument;
  exports: ExportUrls;
}

export function saveActiveTestSeries(record: ActiveTestSeriesRecord): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(ACTIVE_TEST_SERIES_KEY, JSON.stringify(record));
  } catch {
    // Fallback if combined_text exceeds localStorage quota: cache-hit re-stamp uses input_pdf_hashes
    try {
      const compact: ActiveTestSeriesRecord = {
        ...record,
        request_payload: {
          ...record.request_payload,
          combined_text: undefined,
          chapters: record.request_payload.chapters.map((c) => ({ name: c.name, content: "" })),
        },
      };
      window.localStorage.setItem(ACTIVE_TEST_SERIES_KEY, JSON.stringify(compact));
    } catch {
      // ignore storage quota overflow
    }
  }
}

export function loadActiveTestSeries(): ActiveTestSeriesRecord | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(ACTIVE_TEST_SERIES_KEY);
    return raw ? (JSON.parse(raw) as ActiveTestSeriesRecord) : null;
  } catch {
    return null;
  }
}

export const DEFAULT_BRANDING: BrandingConfig = {
  enabled: false,
  institute_name: "",
  header_text: "",
  watermark_text: "",
  include_logo: false,
  logo_storage_path: null,
  logo_data_url: null,
};

export function loadBrandingConfig(): BrandingConfig {
  if (typeof window === "undefined") return DEFAULT_BRANDING;
  try {
    const raw = window.localStorage.getItem(BRANDING_STORAGE_KEY);
    if (!raw) return DEFAULT_BRANDING;
    return { ...DEFAULT_BRANDING, ...JSON.parse(raw) };
  } catch {
    return DEFAULT_BRANDING;
  }
}

export function saveBrandingConfig(config: BrandingConfig): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(BRANDING_STORAGE_KEY, JSON.stringify(config));
}

export function loadHistoryItems(): HistoryItem[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(HISTORY_STORAGE_KEY);
    return raw ? (JSON.parse(raw) as HistoryItem[]) : [];
  } catch {
    return [];
  }
}

export function appendHistoryItem(item: HistoryItem): void {
  if (typeof window === "undefined") return;
  const existing = loadHistoryItems().filter((x) => x.id !== item.id);
  const updated = [item, ...existing].slice(0, 30);
  window.localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(updated));
}

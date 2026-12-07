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

export function sanitizeApiBaseUrl(raw?: string): string {
  const cleaned = (raw || "")
    .split(/NEXT_PUBLIC_[A-Z0-9_]+=/)[0]
    .trim()
    .replace(/\/+$/, "");
  if (!cleaned) return "http://localhost:8000";
  try {
    const parsed = new URL(cleaned);
    if (parsed.protocol === "http:" || parsed.protocol === "https:") {
      return `${parsed.origin}${parsed.pathname}`.replace(/\/+$/, "");
    }
  } catch {
    // Fall back safely on malformed URL
  }
  return "http://localhost:8000";
}

export const API_BASE_URL = sanitizeApiBaseUrl(
  process.env.NEXT_PUBLIC_API_URL || process.env.NEXT_PUBLIC_API_BASE_URL,
);

export interface ExtractedPdfSummary {
  pdf_index: number;
  filename: string;
  sha256_hash: string;
  chapter_title: string;
  page_count: number;
  full_text: string;
}

export interface IngestResponse {
  combined_hash: string;
  pdf_count: number;
  documents: ExtractedPdfSummary[];
  diagrams: DiagramAsset[];
  available_pdf_diagrams: { id: string; description: string }[];
  combined_text_for_prompt: string;
}

export interface SyllabusExtractResponse {
  extracted_title: string;
  extracted_text: string;
  source_filenames: string[];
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
  ingestion_diagrams?: DiagramAsset[];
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

async function getAuthHeaders(): Promise<Record<string, string>> {
  try {
    if (!process.env.NEXT_PUBLIC_SUPABASE_URL || !process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY) {
      return {};
    }
    const supabase = createClient();
    const { data } = await supabase.auth.getSession();
    const token = data.session?.access_token;
    return token ? { Authorization: `Bearer ${token}` } : {};
  } catch {
    return {};
  }
}

export async function ingestPdfs(files: File[]): Promise<IngestResponse> {
  const form = new FormData();
  for (const file of files) {
    form.append("files", file);
  }
  const authHeaders = await getAuthHeaders();
  const res = await fetch(`${API_BASE_URL}/v1/pdfs/ingest`, {
    method: "POST",
    headers: authHeaders,
    body: form,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Failed to ingest PDF files.");
  }
  return res.json();
}

export async function extractSyllabusFiles(files: File[]): Promise<SyllabusExtractResponse> {
  const form = new FormData();
  for (const file of files) {
    form.append("files", file);
  }
  const authHeaders = await getAuthHeaders();
  const res = await fetch(`${API_BASE_URL}/v1/pdfs/syllabus-extract`, {
    method: "POST",
    headers: authHeaders,
    body: form,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Failed to read syllabus image or PDF.");
  }
  return res.json();
}

export async function getNcertCatalog(classLevel?: number): Promise<NcertCatalogResponse> {
  const qs = classLevel ? `?class_level=${classLevel}` : "";
  const res = await fetch(`${API_BASE_URL}/v1/pdfs/ncert/catalog${qs}`);
  if (!res.ok) {
    throw new Error("Failed to load NCERT book catalog.");
  }
  return res.json();
}

export async function prepareNcertChapters(req: NcertIngestRequest): Promise<{ ready_chapters: number[] }> {
  const authHeaders = await getAuthHeaders();
  const res = await fetch(`${API_BASE_URL}/v1/pdfs/ncert/prepare`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders,
    },
    body: JSON.stringify(req),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Failed to pre-download NCERT chapters.");
  }
  return res.json();
}

export async function ingestNcertChapters(req: NcertIngestRequest): Promise<IngestResponse> {
  const authHeaders = await getAuthHeaders();
  const res = await fetch(`${API_BASE_URL}/v1/pdfs/ncert/ingest`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders,
    },
    body: JSON.stringify(req),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Failed to download selected NCERT chapters.");
  }
  return res.json();
}

export async function generateOutput(req: GenerateRequestPayload): Promise<GenerateResponse> {
  const authHeaders = await getAuthHeaders();
  const res = await fetch(`${API_BASE_URL}/v1/generate`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders,
    },
    body: JSON.stringify(req),
  });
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

export async function getBlueprints(classLevel?: number, subject?: string) {
  const params = new URLSearchParams();
  if (classLevel) params.set("class_level", String(classLevel));
  if (subject) params.set("subject", subject);
  const qs = params.toString() ? `?${params.toString()}` : "";
  const res = await fetch(`${API_BASE_URL}/v1/cbse/blueprints${qs}`);
  if (!res.ok) {
    throw new Error("Failed to load CBSE blueprints.");
  }
  return res.json();
}

export async function getQuota(): Promise<QuotaResponse> {
  try {
    const authHeaders = await getAuthHeaders();
    const res = await fetch(`${API_BASE_URL}/v1/me/quota`, {
      headers: authHeaders,
    });
    if (!res.ok) {
      return {
        user_id: "local",
        tier: "free",
        daily_limit: 3,
        used: 0,
        remaining: 3,
        allow_institute_branding: true,
        is_dev_bypass: true,
        backend_online: false,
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
      allow_institute_branding: true,
      is_dev_bypass: true,
      backend_online: false,
    };
  }
}

export function resolveExportUrl(pathOrUrl: string | null | undefined): string | null {
  if (!pathOrUrl) return null;
  if (pathOrUrl.startsWith("http://") || pathOrUrl.startsWith("https://")) {
    return pathOrUrl;
  }
  return `${API_BASE_URL}${pathOrUrl.startsWith("/") ? "" : "/"}${pathOrUrl}`;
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
  return `${API_BASE_URL}/v1/exports/diagram/${encodeURIComponent(diagramId)}${qs}`;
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

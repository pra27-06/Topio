"use client";

import {
  ArrowLeft,
  Building2,
  Check,
  Crown,
  Download,
  FileCheck2,
  ImagePlus,
  Loader2,
  Save,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import Link from "next/link";
import { useEffect, useState, type ChangeEvent } from "react";

import { PaperReader } from "@/components/workspace/PaperReader";
import { useWorkspace } from "@/components/workspace/WorkspaceProvider";
import {
  DEFAULT_BRANDING,
  generateOutput,
  loadActiveTestSeries,
  loadBrandingConfig,
  resolveExportUrl,
  saveActiveTestSeries,
  saveBrandingConfig,
  type ActiveTestSeriesRecord,
} from "@/lib/api-client";
import type { BrandingConfig } from "@/lib/schemas";
import { createClient } from "@/lib/supabase/client";

function resizeLogoToDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error("Could not read logo file."));
    reader.onload = () => {
      const rawUrl = typeof reader.result === "string" ? reader.result : "";
      if (!rawUrl) {
        reject(new Error("Invalid image data."));
        return;
      }
      const img = new Image();
      img.onerror = () => resolve(rawUrl);
      img.onload = () => {
        const maxW = 320;
        const maxH = 140;
        const scale = Math.min(1, maxW / img.width, maxH / img.height);
        const w = Math.max(1, Math.round(img.width * scale));
        const h = Math.max(1, Math.round(img.height * scale));
        const canvas = document.createElement("canvas");
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext("2d");
        if (!ctx) {
          resolve(rawUrl);
          return;
        }
        ctx.drawImage(img, 0, 0, w, h);
        resolve(canvas.toDataURL("image/png"));
      };
      img.src = rawUrl;
    };
    reader.readAsDataURL(file);
  });
}

export default function BrandingStudioPage() {
  const { accountRole } = useWorkspace();
  const [config, setConfig] = useState<BrandingConfig>(DEFAULT_BRANDING);
  const [logoPreview, setLogoPreview] = useState<string | null>(null);
  const [includeLogo, setIncludeLogo] = useState(false);
  const [watermarkOn, setWatermarkOn] = useState(true);
  const [watermarkCustomized, setWatermarkCustomized] = useState(false);
  const [previewMarks, setPreviewMarks] = useState<40 | 80>(40);
  const [previewTab, setPreviewTab] = useState<"paper" | "answer_key">("paper");
  const [savedBanner, setSavedBanner] = useState(false);
  const [activeTest, setActiveTest] = useState<ActiveTestSeriesRecord | null>(null);
  const [stampingPdf, setStampingPdf] = useState(false);
  const [stampedPdfUrl, setStampedPdfUrl] = useState<string | null>(null);
  const [stampError, setStampError] = useState<string | null>(null);

  useEffect(() => {
    const loaded = loadBrandingConfig();
    setConfig(loaded);
    setWatermarkOn(Boolean(loaded.watermark_text) || !loaded.institute_name);
    if (
      loaded.watermark_text &&
      loaded.institute_name &&
      loaded.watermark_text.trim().toUpperCase() !== loaded.institute_name.trim().toUpperCase()
    ) {
      setWatermarkCustomized(true);
    }
    const savedLogo =
      loaded.logo_data_url ||
      (typeof window !== "undefined" ? window.localStorage.getItem("topio_logo_preview_dataurl") : null);
    if (savedLogo) {
      setLogoPreview(savedLogo);
      setIncludeLogo(loaded.include_logo !== false);
    } else {
      setIncludeLogo(Boolean(loaded.include_logo));
    }
    const recentTest = loadActiveTestSeries();
    if (recentTest) {
      setActiveTest(recentTest);
      setStampedPdfUrl(resolveExportUrl(recentTest.exports.pdf_url));
    }
  }, []);

  async function handleLogoUpload(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const compactDataUrl = await resizeLogoToDataUrl(file);
      setLogoPreview(compactDataUrl);
      setIncludeLogo(true);
      setConfig((prev) => ({ ...prev, include_logo: true, logo_data_url: compactDataUrl }));
      if (typeof window !== "undefined") {
        window.localStorage.setItem("topio_logo_preview_dataurl", compactDataUrl);
      }
    } catch {
      // ignore invalid file
    }
  }

  function handleRemoveLogo() {
    setLogoPreview(null);
    setIncludeLogo(false);
    setConfig((prev) => ({ ...prev, include_logo: false, logo_data_url: null }));
    if (typeof window !== "undefined") {
      window.localStorage.removeItem("topio_logo_preview_dataurl");
    }
  }

  function handleInstituteNameChange(nextName: string) {
    setConfig((prev) => ({
      ...prev,
      institute_name: nextName,
      watermark_text: watermarkCustomized
        ? prev.watermark_text
        : nextName.trim().toUpperCase(),
    }));
  }

  function buildBrandingObject(): BrandingConfig {
    const activeLogo = includeLogo && logoPreview ? logoPreview : null;
    const rawWm =
      watermarkOn && (config.watermark_text || config.institute_name)
        ? (config.watermark_text || config.institute_name || "").trim()
        : null;
    return {
      ...config,
      enabled: Boolean(
        config.institute_name || config.header_text || rawWm || activeLogo,
      ),
      include_logo: Boolean(activeLogo),
      logo_data_url: activeLogo,
      watermark_text: rawWm,
    };
  }

  async function handleSave() {
    const toSave = buildBrandingObject();
    saveBrandingConfig(toSave);
    setStampError(null);

    // Best-effort sync to Supabase `users` table when signed in
    try {
      if (process.env.NEXT_PUBLIC_SUPABASE_URL && process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY) {
        const sb = createClient();
        const { data } = await sb.auth.getUser();
        if (data.user) {
          await sb
            .from("users")
            .update({
              institute_name: toSave.institute_name,
              institute_header_text: toSave.header_text,
              institute_watermark_text: toSave.watermark_text,
            })
            .eq("id", data.user.id);
        }
      }
    } catch {
      // Dev bypass mode uses localStorage seamlessly
    }

    // Re-stamp connected Test Series PDF immediately at Rs. 0 LLM cost!
    if (activeTest) {
      setStampingPdf(true);
      try {
        const res = await generateOutput({
          ...activeTest.request_payload,
          branding: toSave,
        });
        const nextUrl = resolveExportUrl(res.exports.pdf_url);
        setStampedPdfUrl(nextUrl);
        const updatedRecord: ActiveTestSeriesRecord = {
          ...activeTest,
          paper:
            res.payload.document.doc_type === "cbse_paper"
              ? res.payload.document
              : activeTest.paper,
          exports: res.exports,
        };
        setActiveTest(updatedRecord);
        saveActiveTestSeries(updatedRecord);
      } catch (err) {
        setStampError(
          err instanceof Error ? err.message : "Could not stamp active test paper PDF.",
        );
      } finally {
        setStampingPdf(false);
      }
    }

    setSavedBanner(true);
    window.setTimeout(() => setSavedBanner(false), 2500);
  }

  if (accountRole === "student") {
    return (
      <div className="mx-auto max-w-xl py-8">
        <div className="glass-card space-y-4 p-6 text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-amber-100 text-amber-700">
            <Crown className="h-6 w-6" />
          </div>
          <h1 className="text-lg font-extrabold text-slate-900">
            Student Accounts Use Upgradation Only
          </h1>
          <p className="text-xs leading-relaxed text-slate-600">
            Institute branding is exclusively for Teacher &amp; Coaching accounts. As a Student, you can manage plans in Upgradation or head straight to Generate Studio.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-3 pt-1">
            <Link
              href="/upgrade"
              className="inline-flex items-center gap-1.5 rounded-xl bg-amber-500 px-4 py-2 text-xs font-bold text-white transition hover:bg-amber-600"
            >
              <Crown className="h-3.5 w-3.5" />
              Open Upgradation
            </Link>
            <Link
              href="/studio"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-bold text-slate-700 transition hover:bg-slate-50"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Studio
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
      {/* Left Configuration Card */}
      <div className="glass-card space-y-4 p-5 lg:col-span-5">
        <div className="flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-violet-100 text-violet-700">
            <Building2 className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-base font-extrabold text-slate-900">
              Test Series &amp; Paper Branding Studio
            </h1>
            <p className="text-xs text-slate-500">
              Applied strictly to Question Papers &amp; Test Series (never attached to uploaded Notes)
            </p>
          </div>
        </div>

        <div className="space-y-3 text-xs">
          <div>
            <label className="mb-1 block font-bold text-slate-700">
              Institute / School / Coaching Name
            </label>
            <input
              type="text"
              value={config.institute_name || ""}
              onChange={(e) => handleInstituteNameChange(e.target.value)}
              placeholder="Enter institute name — auto-fills watermark too"
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 font-medium outline-none focus:border-violet-400"
            />
          </div>

          <div>
            <label className="mb-1 block font-bold text-slate-700">Header Banner Text</label>
            <input
              type="text"
              value={config.header_text || ""}
              onChange={(e) => setConfig({ ...config, header_text: e.target.value })}
              placeholder="e.g., Kota Test Series · Class 10 Board Batch"
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 font-medium outline-none focus:border-violet-400"
            />
          </div>

          {/* Optional Institute Logo Card */}
          <div className="rounded-xl border border-slate-200 bg-white/85 p-3">
            <div className="mb-1.5 flex items-center justify-between gap-2">
              <div>
                <span className="font-bold text-slate-800">Institute Logo (Optional)</span>
                <p className="text-[10px] font-medium text-slate-500">
                  No logo? Turn off for a clean text-only coaching header.
                </p>
              </div>
              <input
                type="checkbox"
                checked={includeLogo}
                onChange={(e) => setIncludeLogo(e.target.checked)}
                className="h-4 w-4 accent-violet-600"
                title="Include Institute Logo on Test Series"
              />
            </div>

            {includeLogo && (
              <div className="mt-2 flex items-center gap-2">
                <label className="flex flex-1 cursor-pointer items-center justify-center gap-2 rounded-xl border border-dashed border-violet-300 bg-violet-50/50 px-3 py-2 font-semibold text-violet-800 hover:bg-violet-50">
                  <ImagePlus className="h-4 w-4" />
                  <span>{logoPreview ? "Change Logo PNG/JPG" : "Upload Logo PNG/JPG"}</span>
                  <input
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    className="hidden"
                    onChange={(e) => void handleLogoUpload(e)}
                  />
                </label>
                {logoPreview && (
                  <button
                    type="button"
                    onClick={handleRemoveLogo}
                    title="Remove logo"
                    className="inline-flex items-center gap-1 rounded-xl border border-slate-200 bg-white px-2.5 py-2 font-bold text-slate-600 hover:border-rose-200 hover:text-rose-600"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white/80 p-3">
            <div className="mb-2 flex items-center justify-between">
              <span className="font-bold text-slate-800">Diagonal Watermark</span>
              <input
                type="checkbox"
                checked={watermarkOn}
                onChange={(e) => setWatermarkOn(e.target.checked)}
                className="h-4 w-4 accent-violet-600"
              />
            </div>
            <input
              type="text"
              disabled={!watermarkOn}
              value={config.watermark_text || ""}
              onChange={(e) => {
                setWatermarkCustomized(true);
                setConfig({ ...config, watermark_text: e.target.value });
              }}
              placeholder="Auto-fills from Institute Name (editable)"
              className="w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 font-medium outline-none disabled:bg-slate-100"
            />
          </div>

          <div>
            <label className="mb-1 block font-bold text-slate-700">Preview Paper Blueprint</label>
            <div className="grid grid-cols-2 gap-2">
              {([40, 80] as const).map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setPreviewMarks(m)}
                  className={`rounded-xl py-1.5 font-bold transition ${
                    previewMarks === m
                      ? "bg-violet-600 text-white"
                      : "bg-white text-slate-700 hover:bg-violet-50"
                  }`}
                >
                  {m} Marks CBSE
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="space-y-2">
          <button
            type="button"
            disabled={stampingPdf}
            onClick={() => void handleSave()}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-violet-600 px-4 py-2.5 text-sm font-bold text-white shadow-xs transition hover:bg-violet-700 disabled:opacity-60"
          >
            {stampingPdf ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : savedBanner ? (
              <Check className="h-4 w-4" />
            ) : (
              <Save className="h-4 w-4" />
            )}
            <span>
              {stampingPdf
                ? "Stamping Test Paper PDF..."
                : activeTest
                  ? savedBanner
                    ? "Test Paper Stamped!"
                    : "Apply Branding & Stamp Test Paper PDF"
                  : savedBanner
                    ? "Branding Saved!"
                    : "Save Institute Branding"}
            </span>
          </button>

          {activeTest && stampedPdfUrl && (
            <a
              href={stampedPdfUrl}
              target="_blank"
              rel="noreferrer"
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-extrabold text-white shadow-xs transition hover:bg-emerald-700"
            >
              <Download className="h-3.5 w-3.5" />
              <span>Download Branded Test Paper PDF</span>
            </a>
          )}

          {stampError && (
            <p className="rounded-xl bg-rose-50 px-3 py-2 text-[11px] font-semibold text-rose-700">
              {stampError}
            </p>
          )}

          <Link
            href="/studio?format=question_paper"
            onClick={() => {
              saveBrandingConfig(buildBrandingObject());
            }}
            className="flex w-full items-center justify-center gap-2 rounded-xl border border-indigo-200 bg-indigo-50 px-4 py-2 text-xs font-extrabold text-indigo-800 transition hover:bg-indigo-100"
          >
            <FileCheck2 className="h-3.5 w-3.5" />
            <span>
              {activeTest ? "Create Another Test Paper →" : "Make Test Series / Question Paper →"}
            </span>
          </Link>
        </div>

        <div className="flex items-center gap-2 rounded-xl bg-sky-50/80 px-3 py-2 text-[11px] text-sky-900">
          <ShieldCheck className="h-4 w-4 shrink-0 text-sky-600" />
          <span>
            Stamps only onto generated <strong>Question Papers / Test Series</strong> — never external PDFs. Cache hits re-stamp at <strong>₹0 LLM cost</strong>!
          </span>
        </div>
      </div>

      {/* Right Live A4 Preview Card */}
      <div className="glass-card space-y-3 p-5 lg:col-span-7">
        {activeTest ? (
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-indigo-200 bg-indigo-50/75 px-3.5 py-2 text-xs">
              <div>
                <span className="font-extrabold text-indigo-950">
                  Connected Test Series: {activeTest.paper.paper_metadata.title}
                </span>
                <p className="text-[11px] text-indigo-700">
                  Showing your generated paper live — enter your Institute Name on the left to stamp header &amp; watermark.
                </p>
              </div>
              <span className="rounded-full bg-white px-2.5 py-0.5 text-[10px] font-bold text-indigo-800">
                {activeTest.paper.paper_metadata.total_marks}M · ₹0 Re-stamp
              </span>
            </div>
            <PaperReader doc={activeTest.paper} branding={buildBrandingObject()} />
          </div>
        ) : (
        <>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-extrabold uppercase tracking-wide text-slate-600">
            Live Print-Ready A4 Sample Preview
          </span>
          <div className="inline-flex rounded-xl bg-slate-100 p-1">
            <button
              type="button"
              onClick={() => setPreviewTab("paper")}
              className={`rounded-lg px-3 py-1 text-xs font-bold ${
                previewTab === "paper" ? "bg-white text-violet-700 shadow-xs" : "text-slate-600"
              }`}
            >
              Question Paper
            </button>
            <button
              type="button"
              onClick={() => setPreviewTab("answer_key")}
              className={`rounded-lg px-3 py-1 text-xs font-bold ${
                previewTab === "answer_key"
                  ? "bg-white text-emerald-700 shadow-xs"
                  : "text-slate-600"
              }`}
            >
              Answer Key
            </button>
          </div>
        </div>

        <div className="relative min-h-[480px] overflow-hidden rounded-2xl border border-slate-200 bg-white p-6 text-slate-900 shadow-sm">
          {watermarkOn && config.watermark_text && (
            <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
              <span className="-rotate-30 select-none text-4xl font-extrabold tracking-widest text-slate-900/[0.06]">
                {config.watermark_text}
              </span>
            </div>
          )}

          <div className="relative z-10 space-y-4">
            <div className="flex items-center justify-between rounded-xl border border-violet-200 border-l-4 border-l-violet-700 px-4 py-2.5">
              <div className="flex items-center gap-3">
                {includeLogo && logoPreview && (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={logoPreview}
                    alt="Institute Logo"
                    className="h-10 w-auto max-w-[90px] object-contain"
                  />
                )}
                <div>
                  <div className="text-sm font-extrabold text-violet-900">
                    {config.institute_name || "Your Coaching Institute Name"}
                  </div>
                  <div className="text-[11px] text-slate-500">
                    {config.header_text || "Custom Test Series Header Banner"}
                  </div>
                </div>
              </div>
              <span className="text-xs font-bold text-slate-600">{previewMarks} Marks</span>
            </div>

            {previewTab === "paper" ? (
              <div className="space-y-3 text-xs">
                <div className="border-b border-slate-900 pb-2 text-center font-extrabold">
                  CBSE CLASS 10 SCIENCE PRACTICE PAPER ({previewMarks} MARKS)
                </div>
                <div className="bg-slate-100 px-2.5 py-1 font-bold">
                  SECTION A — Multiple Choice Questions (1 Mark Each)
                </div>
                <div>
                  <strong>Q1.</strong> The focal length of a concave mirror is 15 cm. Its radius of
                  curvature is:
                  <div className="ml-4 mt-1 grid grid-cols-2 gap-1 text-slate-700">
                    <span>(A) 7.5 cm</span>
                    <span>(B) 15 cm</span>
                    <span>(C) 30 cm</span>
                    <span>(D) 45 cm</span>
                  </div>
                </div>
                <div>
                  <strong>Q2.</strong> Which mirror always forms a diminished, virtual, and erect
                  image?
                  <div className="ml-4 mt-1 grid grid-cols-2 gap-1 text-slate-700">
                    <span>(A) Concave mirror</span>
                    <span>(B) Convex mirror</span>
                    <span>(C) Plane mirror</span>
                    <span>(D) Parabolic mirror</span>
                  </div>
                </div>
              </div>
            ) : (
              <div className="space-y-2.5 text-xs">
                <div className="border-b border-emerald-700 pb-2 text-center font-extrabold text-emerald-900">
                  TEACHER ANSWER KEY &amp; MARKING SCHEME (SEPARATE PAGE)
                </div>
                <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-3">
                  <strong>Q1:</strong> (C) 30 cm — <em>R = 2f = 2 × 15 = 30 cm</em>{" "}
                  <strong>[1.0M]</strong>
                </div>
                <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-3">
                  <strong>Q2:</strong> (B) Convex mirror — <em>Diverging spherical mirror</em>{" "}
                  <strong>[1.0M]</strong>
                </div>
              </div>
            )}
          </div>
        </div>
        </>
        )}
      </div>
    </div>
  );
}

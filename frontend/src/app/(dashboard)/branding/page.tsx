"use client";

import { ArrowLeft, Building2, Check, Crown, ImagePlus, Save, ShieldCheck } from "lucide-react";
import Link from "next/link";
import { useEffect, useState, type ChangeEvent } from "react";

import { useWorkspace } from "@/components/workspace/WorkspaceProvider";
import {
  DEFAULT_BRANDING,
  loadBrandingConfig,
  saveBrandingConfig,
} from "@/lib/api-client";
import type { BrandingConfig } from "@/lib/schemas";
import { createClient } from "@/lib/supabase/client";

export default function BrandingStudioPage() {
  const { accountRole } = useWorkspace();
  const [config, setConfig] = useState<BrandingConfig>(DEFAULT_BRANDING);
  const [logoPreview, setLogoPreview] = useState<string | null>(null);
  const [watermarkOn, setWatermarkOn] = useState(true);
  const [previewMarks, setPreviewMarks] = useState<40 | 80>(40);
  const [previewTab, setPreviewTab] = useState<"paper" | "answer_key">("paper");
  const [savedBanner, setSavedBanner] = useState(false);

  useEffect(() => {
    const loaded = loadBrandingConfig();
    setConfig(loaded);
    setWatermarkOn(Boolean(loaded.watermark_text));
    if (typeof window !== "undefined") {
      const savedLogo = window.localStorage.getItem("topio_logo_preview_dataurl");
      if (savedLogo) setLogoPreview(savedLogo);
    }
  }, []);

  function handleLogoUpload(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const dataUrl = typeof reader.result === "string" ? reader.result : null;
      if (dataUrl) {
        setLogoPreview(dataUrl);
        window.localStorage.setItem("topio_logo_preview_dataurl", dataUrl);
      }
    };
    reader.readAsDataURL(file);
  }

  async function handleSave() {
    const toSave: BrandingConfig = {
      ...config,
      enabled: Boolean(
        config.institute_name || config.header_text || (watermarkOn && config.watermark_text),
      ),
      watermark_text: watermarkOn ? config.watermark_text : null,
    };
    saveBrandingConfig(toSave);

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
              Coaching Institute Branding Studio
            </h1>
            <p className="text-xs text-slate-500">
              Custom logo, header &amp; watermark applied to every PDF &amp; CBSE Paper
            </p>
          </div>
        </div>

        <div className="space-y-3 text-xs">
          <div>
            <label className="mb-1 block font-bold text-slate-700">Institute Name</label>
            <input
              type="text"
              value={config.institute_name || ""}
              onChange={(e) => setConfig({ ...config, institute_name: e.target.value })}
              placeholder="e.g., Apex Science Academy"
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

          <div>
            <label className="mb-1 block font-bold text-slate-700">
              Institute Logo (PNG / JPG)
            </label>
            <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-dashed border-violet-300 bg-violet-50/50 px-3 py-2.5 font-semibold text-violet-800 hover:bg-violet-50">
              <ImagePlus className="h-4 w-4" />
              <span>{logoPreview ? "Change Logo Image" : "Upload Logo PNG/JPG"}</span>
              <input
                type="file"
                accept="image/png,image/jpeg"
                className="hidden"
                onChange={handleLogoUpload}
              />
            </label>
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
              onChange={(e) => setConfig({ ...config, watermark_text: e.target.value })}
              placeholder="e.g., APEX ACADEMY"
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

        <button
          type="button"
          onClick={() => void handleSave()}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-violet-600 px-4 py-2.5 text-sm font-bold text-white shadow-xs transition hover:bg-violet-700"
        >
          {savedBanner ? <Check className="h-4 w-4" /> : <Save className="h-4 w-4" />}
          <span>{savedBanner ? "Branding Saved!" : "Save Institute Branding"}</span>
        </button>

        <div className="flex items-center gap-2 rounded-xl bg-sky-50/80 px-3 py-2 text-[11px] text-sky-900">
          <ShieldCheck className="h-4 w-4 shrink-0 text-sky-600" />
          <span>
            Cache hits re-stamp your branding at <strong>₹0 LLM cost</strong>!
          </span>
        </div>
      </div>

      {/* Right Live A4 Preview Card */}
      <div className="glass-card space-y-3 p-5 lg:col-span-7">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-extrabold uppercase tracking-wide text-slate-600">
            Live Print-Ready A4 Preview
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
                {logoPreview && (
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
      </div>
    </div>
  );
}

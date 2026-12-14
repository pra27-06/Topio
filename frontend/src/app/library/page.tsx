"use client";

import { ArrowRight, BookOpen, GraduationCap, Search, Sparkles } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { getPublicLibrary, type PublicLibraryItem } from "@/lib/api-client";

export default function PublicLibraryPage() {
  const [items, setItems] = useState<PublicLibraryItem[]>([]);
  const [query, setQuery] = useState("");
  const [kindFilter, setKindFilter] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    void getPublicLibrary({ q: query || undefined, outputKind: kindFilter || undefined })
      .then((res) => {
        if (!active) return;
        setItems(res.items ?? []);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [query, kindFilter]);

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#F4F3FF] via-[#F9FAFF] to-[#EEF4FF] text-slate-900">
      <header className="border-b border-slate-200/80 bg-white/90 px-4 py-3 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3">
          <Link href="/" className="flex items-center gap-2">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/topio-logo.png" alt="Topio" className="h-9 w-auto object-contain" />
          </Link>
          <div className="flex items-center gap-3 text-xs font-bold">
            <Link href="/studio" className="rounded-xl bg-slate-900 px-3.5 py-2 text-white hover:bg-slate-800">
              Open Studio →
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-4 py-8">
        <div className="space-y-2">
          <div className="inline-flex items-center gap-1.5 rounded-full border border-violet-200 bg-white px-3 py-1 text-[11px] font-extrabold text-violet-800">
            <Sparkles className="h-3.5 w-3.5" />
            <span>Free ₹0 Community Vault · NCERT 6–12 &amp; Delhi B.Tech Notes</span>
          </div>
          <h1 className="text-3xl font-extrabold tracking-tight text-slate-950">
            Topio Public Notes &amp; Exam Vault
          </h1>
          <p className="max-w-2xl text-sm text-slate-600">
            Browse verified notes, A4 revision posters, and solved question papers already cached by students
            across CBSE, GGSIPU, DTU, NSUT, IGDTUW, IIITD, NIT Delhi, and IIT Delhi — open any pack for ₹0!
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search subject, university (GGSIPU, DTU, Class 10 Science) or unit..."
              className="w-full rounded-xl border border-slate-200 bg-white py-2 pr-3 pl-9 text-xs font-medium text-slate-900 outline-none focus:border-violet-400"
            />
          </div>
          <select
            value={kindFilter}
            onChange={(e) => setKindFilter(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-700 outline-none"
          >
            <option value="">All Formats</option>
            <option value="college_notes">College Notes</option>
            <option value="school_notes">School NCERT Notes</option>
            <option value="cheat_sheet">A4 Cheat Sheets</option>
            <option value="cbse_paper">Question Papers</option>
          </select>
        </div>

        {loading ? (
          <div className="rounded-2xl border border-slate-200 bg-white/80 p-8 text-center text-xs font-bold text-slate-500">
            Loading Topio Public Notes Vault...
          </div>
        ) : items.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-white/85 p-8 text-center">
            <BookOpen className="mx-auto h-8 w-8 text-violet-500" />
            <h2 className="mt-2 text-base font-extrabold text-slate-900">
              Generate &amp; Index Your First Pack
            </h2>
            <p className="mx-auto mt-1 max-w-md text-xs text-slate-600">
              Whenever any student generates NCERT or B.Tech notes inside Topio Studio, they automatically join
              this ₹0 shared vault for your entire batch.
            </p>
            <Link
              href="/studio"
              className="mt-4 inline-flex items-center gap-1.5 rounded-xl bg-violet-600 px-4 py-2 text-xs font-bold text-white hover:bg-violet-700"
            >
              Generate in Studio <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {items.map((item) => (
              <div
                key={item.id}
                className="flex flex-col justify-between rounded-2xl border border-slate-200/90 bg-white p-4 shadow-xs transition hover:border-violet-300"
              >
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-1">
                    <span className="inline-flex items-center gap-1 rounded-full bg-violet-100 px-2 py-0.5 text-[10px] font-extrabold text-violet-800 uppercase">
                      <GraduationCap className="h-3 w-3" />
                      {item.output_kind.replace("_", " ")}
                    </span>
                    <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800">
                      ₹0 Cached
                    </span>
                  </div>
                  <h2 className="mt-2 text-sm font-extrabold text-slate-900">{item.subject}</h2>
                  <p className="mt-0.5 text-[11px] font-semibold text-sky-700">
                    {item.source_label || (item.class_level ? `Class ${item.class_level}` : "B.Tech Study Pack")} ·{" "}
                    {item.language}
                  </p>
                  {item.chapter_names?.length > 0 && (
                    <p className="mt-1.5 line-clamp-2 text-[11px] text-slate-600">
                      {item.chapter_names.join(" · ")}
                    </p>
                  )}
                </div>

                <Link
                  href="/studio"
                  className="mt-4 inline-flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-[11px] font-bold text-slate-800 hover:bg-violet-50 hover:text-violet-800"
                >
                  <span>Open / Regenerate at ₹0</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}

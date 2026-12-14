import Link from "next/link";

export default function PrivacyPolicyPage() {
  return (
    <div className="min-h-screen bg-slate-50 px-4 py-10 text-slate-800">
      <div className="mx-auto max-w-3xl space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-10">
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <h1 className="text-2xl font-extrabold text-slate-950">Privacy Policy</h1>
          <Link href="/" className="text-xs font-bold text-violet-700 hover:underline">
            ← Back to Topio
          </Link>
        </div>

        <p className="text-xs text-slate-500">Effective Date: December 2026 · Topio EdTech SaaS</p>

        <section className="space-y-2 text-sm leading-relaxed">
          <h2 className="text-base font-bold text-slate-900">1. Information We Collect</h2>
          <p>
            When you create a Topio Student or Teacher account via email or Google Sign-In, we store only your
            name, email address, account role, and generated study output references inside Supabase so your Study
            History and daily credit balance work across devices.
          </p>
        </section>

        <section className="space-y-2 text-sm leading-relaxed">
          <h2 className="text-base font-bold text-slate-900">2. Uploaded PDFs &amp; Question Papers</h2>
          <p>
            Uploaded textbook chapters, syllabus photos, and exam question papers are processed strictly to
            generate your requested notes, Xeroxed PDFs, presentations, cheat sheets, or question papers.
            Generated outputs keyed by SHA-256 content hashes may be cached to provide instant ₹0 access to
            classmates requesting the exact same public syllabus unit or NCERT chapter.
          </p>
        </section>

        <section className="space-y-2 text-sm leading-relaxed">
          <h2 className="text-base font-bold text-slate-900">3. Cookies &amp; Google AdSense</h2>
          <p>
            Free-tier public pages and optional rewarded study views may use essential session storage plus
            third-party advertising cookies (including Google AdSense) to serve relevant educational ads and
            measure performance. You can manage cookie preferences directly in your browser settings.
          </p>
        </section>

        <section className="space-y-2 text-sm leading-relaxed">
          <h2 className="text-base font-bold text-slate-900">4. Data Deletion &amp; Contact</h2>
          <p>
            To request account or upload deletion, reach out via our{" "}
            <Link href="/contact" className="font-semibold text-violet-700 underline">
              Contact page
            </Link>
            .
          </p>
        </section>
      </div>
    </div>
  );
}

import Link from "next/link";

export default function TermsPage() {
  return (
    <div className="min-h-screen bg-slate-50 px-4 py-10 text-slate-800">
      <div className="mx-auto max-w-3xl space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-10">
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <h1 className="text-2xl font-extrabold text-slate-950">Terms of Service</h1>
          <Link href="/" className="text-xs font-bold text-violet-700 hover:underline">
            ← Back to Topio
          </Link>
        </div>

        <p className="text-xs text-slate-500">Effective Date: December 2026 · Topio EdTech SaaS</p>

        <section className="space-y-2 text-sm leading-relaxed">
          <h2 className="text-base font-bold text-slate-900">1. Educational Use</h2>
          <p>
            Topio helps CBSE Classes 6–12 students, B.Tech engineering students, and coaching educators convert
            syllabi, NCERT textbooks, and previous-year question papers into structured revision notes, PDFs,
            A4 cheat sheets, and practice tests.
          </p>
        </section>

        <section className="space-y-2 text-sm leading-relaxed">
          <h2 className="text-base font-bold text-slate-900">2. Content &amp; Fair Usage</h2>
          <p>
            Free-tier exports include a subtle attribution footer and daily generation credit caps. Users may only
            upload documents they have legal permission to study or teach from. Automated scraping or bulk
            reselling of API responses without an Institute Pro license is prohibited.
          </p>
        </section>

        <section className="space-y-2 text-sm leading-relaxed">
          <h2 className="text-base font-bold text-slate-900">3. Accuracy Verification</h2>
          <p>
            While Topio compiles C++ code snippets and verifies arithmetic deterministically, students should
            always review official university syllabi and instructor marking schemes alongside generated guides.
          </p>
        </section>
      </div>
    </div>
  );
}

import Link from "next/link";

export default function AboutPage() {
  return (
    <div className="min-h-screen bg-slate-50 px-4 py-10 text-slate-800">
      <div className="mx-auto max-w-3xl space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-10">
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <h1 className="text-2xl font-extrabold text-slate-950">About Topio</h1>
          <Link href="/" className="text-xs font-bold text-violet-700 hover:underline">
            ← Back to Topio
          </Link>
        </div>

        <p className="text-sm leading-relaxed">
          <strong>Topio</strong> is an AI-powered exam preparation and teaching studio built for Indian school
          students (CBSE Classes 6–12 NCERT), B.Tech engineering students across Delhi colleges (GGSIPU, DTU,
          NSUT, IGDTUW, IIIT-Delhi, NIT Delhi, and IIT Delhi), and coaching educators.
        </p>

        <ul className="list-disc space-y-2 pl-5 text-sm leading-relaxed">
          <li>
            <strong>Xerox PDF Cleanup &amp; Q1–Qn Vision Parsing:</strong> Removes phone shadows and page tilt
            from photographed question papers, isolates clean printed diagrams, and solves every sub-question.
          </li>
          <li>
            <strong>Compiler-Verified Engineering Notes:</strong> Compiles and runs C++ code examples with real
            `g++` execution and verifies step-by-step numerical arithmetic.
          </li>
          <li>
            <strong>Educator Studio &amp; Custom Branding:</strong> Generates 5–100M CBSE-pattern question papers
            with fair partial-credit marking schemes and institute watermarking.
          </li>
        </ul>

        <div className="flex flex-wrap gap-3 pt-2">
          <Link
            href="/studio"
            className="rounded-xl bg-slate-900 px-4 py-2 text-xs font-bold text-white hover:bg-slate-800"
          >
            Launch Studio
          </Link>
          <Link
            href="/library"
            className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-bold text-slate-700 hover:bg-slate-100"
          >
            Browse Public Vault
          </Link>
        </div>
      </div>
    </div>
  );
}

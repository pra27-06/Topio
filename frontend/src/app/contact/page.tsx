import Link from "next/link";

export default function ContactPage() {
  return (
    <div className="min-h-screen bg-slate-50 px-4 py-10 text-slate-800">
      <div className="mx-auto max-w-3xl space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-10">
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <h1 className="text-2xl font-extrabold text-slate-950">Contact Topio Support</h1>
          <Link href="/" className="text-xs font-bold text-violet-700 hover:underline">
            ← Back to Topio
          </Link>
        </div>

        <p className="text-sm leading-relaxed">
          Questions about campus partnerships, ₹49 Exam Crunch Passes, ₹1,499 Institute Pro white-label
          branding, or adding your university syllabus catalog? Reach our team anytime:
        </p>

        <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50 p-5 text-sm">
          <div>
            <strong>Support &amp; Student Helpdesk:</strong>{" "}
            <a href="mailto:support@topio.in" className="font-semibold text-violet-700 underline">
              support@topio.in
            </a>
          </div>
          <div>
            <strong>Institute &amp; Coaching Onboarding:</strong>{" "}
            <a href="mailto:institutes@topio.in" className="font-semibold text-violet-700 underline">
              institutes@topio.in
            </a>
          </div>
          <div>
            <strong>GitHub Repository:</strong>{" "}
            <a
              href="https://github.com/pra27-06/Topio"
              target="_blank"
              rel="noreferrer"
              className="font-semibold text-violet-700 underline"
            >
              github.com/pra27-06/Topio
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}

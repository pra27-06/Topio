"use client";

import {
  ArrowLeft,
  Building2,
  CheckCircle2,
  Copy,
  Crown,
  Gift,
  Sparkles,
  Tv,
  Zap,
} from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { useWorkspace } from "@/components/workspace/WorkspaceProvider";

export default function UpgradePage() {
  const { accountRole, quota, userEmail } = useWorkspace();
  const isTeacher = accountRole === "teacher";
  const [copiedRef, setCopiedRef] = useState(false);
  const [statusNotice, setStatusNotice] = useState<string | null>(null);

  const referralCode = (userEmail || "topio-student")
    .split("@")[0]
    .replace(/[^a-zA-Z0-9]/g, "")
    .slice(0, 12) || "topio2026";
  const referralUrl = `https://topio.vercel.app/?ref=${referralCode}`;

  async function handleCopyReferral() {
    try {
      await navigator.clipboard.writeText(referralUrl);
      setCopiedRef(true);
      setTimeout(() => setCopiedRef(false), 2500);
    } catch {
      setStatusNotice(`Share your invite link: ${referralUrl}`);
    }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-5 py-4">
      <div className="glass-card relative overflow-hidden p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-extrabold text-amber-800">
              <Crown className="h-3.5 w-3.5 text-amber-600" />
              <span>{isTeacher ? "Institute & Educator Plans" : "Student Exam Plans"}</span>
            </div>
            <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">
              Topio Plans &amp; Credits
            </h1>
            <p className="mt-1 max-w-2xl text-xs leading-relaxed text-slate-600 sm:text-sm">
              Zero-cost access to NCERT &amp; Delhi University shared cache hits (`₹0`), flexible 7-day
              Exam Crunch Passes, and full White-Label Institute Branding for coaching centers.
            </p>
          </div>

          <div className="rounded-2xl border border-violet-200 bg-violet-50/75 px-4 py-3 text-right">
            <div className="text-[10px] font-extrabold tracking-wider text-violet-700 uppercase">
              Active Tier · {quota.tier || "free"}
            </div>
            <div className="mt-0.5 text-lg font-extrabold text-slate-900">
              {quota.remaining} / {quota.daily_limit} Credits Left Today
            </div>
          </div>
        </div>

        {/* Free Growth Hooks: Rewarded Ad + Campus Referral Loop */}
        <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div className="flex flex-col justify-between rounded-2xl border border-emerald-200 bg-emerald-50/60 p-4">
            <div>
              <div className="flex items-center gap-2 text-xs font-extrabold text-emerald-900">
                <Gift className="h-4 w-4 text-emerald-600" />
                <span>Campus Referral Loop (+5 Exam Credits)</span>
              </div>
              <p className="mt-1 text-[11px] leading-relaxed text-emerald-800">
                Invite 2 classmates from IPU / DTU / NSUT / IGDTUW / IIITD to unlock +5 fresh
                AI generations right before mid-sems &amp; end-sems.
              </p>
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <code className="flex-1 truncate rounded-lg border border-emerald-200 bg-white px-2.5 py-1 text-[11px] text-slate-700">
                {referralUrl}
              </code>
              <button
                type="button"
                onClick={() => void handleCopyReferral()}
                className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-[11px] font-bold text-white transition hover:bg-emerald-700"
              >
                <Copy className="h-3 w-3" />
                {copiedRef ? "Copied!" : "Copy Invite"}
              </button>
            </div>
          </div>

          <div className="flex flex-col justify-between rounded-2xl border border-sky-200 bg-sky-50/60 p-4">
            <div>
              <div className="flex items-center gap-2 text-xs font-extrabold text-sky-900">
                <Tv className="h-4 w-4 text-sky-600" />
                <span>Rewarded Ad Unlock (+1 Credit · Max 2/Day)</span>
              </div>
              <p className="mt-1 text-[11px] leading-relaxed text-sky-800">
                Out of daily credits during late-night revision? Watch a short sponsored partner
                card to unlock +1 extra generation or browse the free Notes Vault anytime.
              </p>
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() =>
                  setStatusNotice(
                    "Rewarded sponsor slots activate as Google AdSense goes live — meanwhile browse 100% free cached notes in Library Vault!",
                  )
                }
                className="inline-flex items-center gap-1.5 rounded-lg bg-sky-600 px-3 py-1.5 text-[11px] font-bold text-white transition hover:bg-sky-700"
              >
                <Zap className="h-3 w-3" />
                Earn +1 Free Credit
              </button>
              <Link
                href="/library"
                className="rounded-lg border border-sky-300 bg-white px-3 py-1.5 text-[11px] font-bold text-sky-800 hover:bg-sky-50"
              >
                Browse ₹0 Vault →
              </Link>
            </div>
          </div>
        </div>

        {statusNotice && (
          <p className="mt-3 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-900">
            {statusNotice}
          </p>
        )}

        {/* 4-Column Pricing Matrix */}
        <div className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
          {/* Free Tier */}
          <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
            <div>
              <div className="text-[10px] font-extrabold tracking-wider text-slate-500 uppercase">
                Free Forever
              </div>
              <div className="mt-1 flex items-baseline gap-1">
                <span className="text-3xl font-extrabold text-slate-900">₹0</span>
                <span className="text-xs font-medium text-slate-500">/ forever</span>
              </div>
              <ul className="mt-4 space-y-2 text-xs text-slate-700">
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" />
                  3 fresh AI generations every day
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" />
                  Unlimited ₹0 same-college &amp; NCERT cache hits
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" />
                  Xerox PDF shadow removal &amp; public Vault
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" />
                  Includes &ldquo;Made with Topio&rdquo; footer
                </li>
              </ul>
            </div>
            <Link
              href="/studio"
              className="mt-5 block rounded-xl border border-slate-200 bg-slate-50 py-2 text-center text-xs font-bold text-slate-800 hover:bg-slate-100"
            >
              Current Default Plan
            </Link>
          </div>

          {/* ₹49 Exam Crunch Pass */}
          <div className="relative flex flex-col justify-between rounded-2xl border-2 border-violet-500 bg-gradient-to-b from-violet-50/70 to-white p-5 shadow-sm">
            <span className="absolute -top-2.5 right-4 rounded-full bg-violet-600 px-2.5 py-0.5 text-[10px] font-extrabold text-white">
              MOST POPULAR EXAM PASS
            </span>
            <div>
              <div className="text-[10px] font-extrabold tracking-wider text-violet-700 uppercase">
                Exam Crunch Pass
              </div>
              <div className="mt-1 flex items-baseline gap-1">
                <span className="text-3xl font-extrabold text-slate-900">₹49</span>
                <span className="text-xs font-medium text-slate-500">/ 7 days</span>
              </div>
              <ul className="mt-4 space-y-2 text-xs text-slate-700">
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-violet-600" />
                  High-cap exam-week generations (all subjects)
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-violet-600" />
                  Full Q1–Qn PYQ-calibrated solutions
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-violet-600" />
                  g++ verified C++/Python code &amp; dry-runs
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-violet-600" />
                  Unwatermarked PDF + A4 Cheat Sheets (Ad-free)
                </li>
              </ul>
            </div>
            <button
              type="button"
              onClick={() =>
                setStatusNotice(
                  "UPI / Razorpay checkout for the ₹49 7-Day Exam Crunch Pass is launching shortly — email support@topio.in for instant manual activation!",
                )
              }
              className="mt-5 inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-violet-600 py-2 text-xs font-extrabold text-white shadow-xs hover:bg-violet-700"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Get 7-Day Pass
            </button>
          </div>

          {/* ₹149/mo Student Pro */}
          <div className="flex flex-col justify-between rounded-2xl border border-sky-200 bg-white p-5 shadow-xs">
            <div>
              <div className="text-[10px] font-extrabold tracking-wider text-sky-700 uppercase">
                Student Pro
              </div>
              <div className="mt-1 flex items-baseline gap-1">
                <span className="text-3xl font-extrabold text-slate-900">₹149</span>
                <span className="text-xs font-medium text-slate-500">/ month</span>
              </div>
              <ul className="mt-4 space-y-2 text-xs text-slate-700">
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-sky-600" />
                  Unlimited monthly notes, PPTX &amp; A4 sheets
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-sky-600" />
                  Assignment &amp; Tutorial Solver + Doubt AI
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-sky-600" />
                  Priority fast queue during end-sem weeks
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-sky-600" />
                  Ad-free Workspace + Unwatermarked downloads
                </li>
              </ul>
            </div>
            <button
              type="button"
              onClick={() =>
                setStatusNotice(
                  "Student Pro (₹149/mo) UPI checkout is rolling out — contact support@topio.in for semester early-bird access!",
                )
              }
              className="mt-5 w-full rounded-xl bg-sky-600 py-2 text-xs font-extrabold text-white hover:bg-sky-700"
            >
              Choose Student Pro
            </button>
          </div>

          {/* ₹1,499/mo Institute Pro */}
          <div className="flex flex-col justify-between rounded-2xl border-2 border-amber-300 bg-gradient-to-b from-amber-50/50 to-white p-5 shadow-xs">
            <div>
              <div className="text-[10px] font-extrabold tracking-wider text-amber-800 uppercase">
                Institute Pro · B2B
              </div>
              <div className="mt-1 flex items-baseline gap-1">
                <span className="text-3xl font-extrabold text-slate-900">₹1,499</span>
                <span className="text-xs font-medium text-slate-500">/ month</span>
              </div>
              <ul className="mt-4 space-y-2 text-xs text-slate-700">
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
                  Custom Institute Logo + Header + Watermark
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
                  Unlimited ₹0 SHA-256 test re-branding
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
                  5–100M papers + Set A / Set B anti-cheat shuffle
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
                  Editable 16:9 PPTX decks + batch links
                </li>
              </ul>
            </div>
            <Link
              href="/branding"
              className="mt-5 inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-slate-900 py-2 text-xs font-extrabold text-white hover:bg-slate-800"
            >
              <Building2 className="h-3.5 w-3.5 text-amber-300" />
              Configure Branding
            </Link>
          </div>
        </div>

        <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-slate-200/70 pt-4">
          <Link
            href="/studio"
            className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2 text-xs font-bold text-white transition hover:bg-slate-800"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Generate Studio
          </Link>
          <div className="flex items-center gap-4 text-[11px] font-semibold text-slate-500">
            <Link href="/privacy" className="hover:text-slate-900">
              Privacy Policy
            </Link>
            <Link href="/terms" className="hover:text-slate-900">
              Terms
            </Link>
            <Link href="/contact" className="hover:text-slate-900">
              Contact
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}

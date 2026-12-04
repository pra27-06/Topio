"use client";

import { ArrowLeft, Crown, Sparkles } from "lucide-react";
import Link from "next/link";

import { useWorkspace } from "@/components/workspace/WorkspaceProvider";

export default function UpgradePage() {
  const { accountRole, quota } = useWorkspace();
  const isTeacher = accountRole === "teacher";

  return (
    <div className="mx-auto max-w-3xl space-y-5 py-4">
      <div className="glass-card relative overflow-hidden p-6 sm:p-8">
        <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-extrabold text-amber-800">
          <Crown className="h-3.5 w-3.5 text-amber-600" />
          <span>{isTeacher ? "Teacher Upgradation" : "Student Upgradation"} · Coming Soon</span>
        </div>

        <h1 className="text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">
          Topio Upgradation Center
        </h1>
        <p className="mt-2 max-w-xl text-sm leading-relaxed text-slate-600">
          {isTeacher
            ? "Upgradation tiers and higher batch limits for school and coaching educators are being configured here."
            : "Upgradation options for students — higher daily generation limits and extra revision perks — will appear here soon."}
        </p>

        <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div className="rounded-2xl border border-slate-200/80 bg-white/80 p-4">
            <div className="text-[11px] font-extrabold tracking-wide text-slate-400 uppercase">
              Current Plan
            </div>
            <div className="mt-1 flex items-center gap-2 text-base font-extrabold text-slate-900">
              <Sparkles className="h-4 w-4 text-violet-600" />
              <span className="capitalize">{quota.tier || "Free"} Access</span>
            </div>
            <p className="mt-1 text-xs text-slate-500">
              {quota.remaining}/{quota.daily_limit} daily credits remaining today
            </p>
          </div>

          <div className="rounded-2xl border border-dashed border-amber-300 bg-amber-50/50 p-4">
            <div className="text-[11px] font-extrabold tracking-wide text-amber-700 uppercase">
              Upgraded Tier
            </div>
            <div className="mt-1 text-base font-extrabold text-slate-900">
              Plans Updating Soon
            </div>
            <p className="mt-1 text-xs text-slate-600">
              Custom upgradation benefits and layouts are reserved for upcoming updates.
            </p>
          </div>
        </div>

        <div className="mt-6 flex flex-wrap items-center gap-3">
          <Link
            href="/studio"
            className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2 text-xs font-bold text-white transition hover:bg-slate-800"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Generate Studio
          </Link>
        </div>
      </div>
    </div>
  );
}

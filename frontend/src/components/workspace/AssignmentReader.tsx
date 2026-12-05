"use client";

import { CheckCircle2, ClipboardCheck, FunctionSquare } from "lucide-react";

import { MathText } from "@/components/workspace/MathText";
import type { AssignmentSolutionDocument } from "@/lib/schemas";

interface AssignmentReaderProps {
  doc: AssignmentSolutionDocument;
}

export function AssignmentReader({ doc }: AssignmentReaderProps) {
  return (
    <div className="space-y-4">
      <div className="rounded-2xl border border-indigo-200 bg-gradient-to-r from-indigo-50/90 via-violet-50/70 to-sky-50/80 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-indigo-700">
              College Assignment Solutions · {doc.subject} · {doc.language}
            </span>
            <h3 className="mt-0.5 text-base font-extrabold text-slate-900">
              {doc.assignment_title}
            </h3>
          </div>
          <span className="rounded-full bg-white px-2.5 py-1 text-[11px] font-extrabold text-indigo-800 shadow-xs">
            {doc.questions.length} Solved {doc.questions.length === 1 ? "Question" : "Questions"}
          </span>
        </div>

        {doc.criteria_summary && doc.criteria_summary.length > 0 && (
          <div className="mt-3 rounded-xl border border-indigo-100 bg-white/85 p-3">
            <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-extrabold text-indigo-900">
              <ClipboardCheck className="h-3.5 w-3.5 text-indigo-600" />
              All Criteria Covered
            </div>
            <ul className="space-y-1 text-xs font-medium text-slate-700">
              {doc.criteria_summary.map((item, idx) => (
                <li key={idx} className="flex items-start gap-1.5">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      <div className="space-y-3">
        {doc.questions.map((q, idx) => (
          <div
            key={`${q.question_number}_${idx}`}
            className="rounded-2xl border border-slate-200/90 bg-white/95 p-4 shadow-xs"
          >
            <div className="flex flex-wrap items-baseline gap-2">
              <span className="rounded-lg bg-indigo-600 px-2 py-0.5 text-[11px] font-extrabold text-white">
                {q.question_number}
              </span>
              <h4 className="text-sm font-extrabold text-slate-900">
                <MathText text={q.question_text} />
              </h4>
            </div>

            {q.criteria_covered && q.criteria_covered.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1">
                {q.criteria_covered.map((c, ci) => (
                  <span
                    key={ci}
                    className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-600"
                  >
                    {c}
                  </span>
                ))}
              </div>
            )}

            <ul className="mt-3 list-disc space-y-1.5 pl-5 text-xs leading-relaxed text-slate-800">
              {q.answer_points.map((pt, pi) => (
                <li key={pi}>
                  <MathText text={pt} />
                </li>
              ))}
            </ul>

            {q.derivation_steps && q.derivation_steps.length > 0 && (
              <div className="mt-3 rounded-xl border border-violet-200 bg-violet-50/55 p-3">
                <div className="mb-2 flex items-center gap-1.5 text-[11px] font-extrabold text-violet-900">
                  <FunctionSquare className="h-3.5 w-3.5 text-violet-600" />
                  Step-by-Step Derivation
                </div>
                <div className="space-y-2 text-xs text-slate-800">
                  {q.derivation_steps.map((st) => (
                    <div key={st.step_number} className="rounded-lg bg-white/90 px-2.5 py-2">
                      <div className="font-bold text-slate-900">
                        Step {st.step_number}: {st.step_heading}
                      </div>
                      <p className="mt-0.5 text-[11px] text-slate-600">
                        <MathText text={st.explanation} />
                      </p>
                      <div className="mt-1 text-indigo-950">
                        <MathText text={`$$${st.equation_latex.replace(/^\$\$|\$\$$/g, "")}$$`} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="mt-3 rounded-xl border border-emerald-200 bg-emerald-50/90 px-3 py-2 text-xs text-emerald-950">
              <span className="font-extrabold text-emerald-800">Verified Answer: </span>
              <MathText text={q.final_answer} />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

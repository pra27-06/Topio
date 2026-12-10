"use client";

import { useState } from "react";

import { InteractiveMapStudio } from "@/components/workspace/InteractiveMapStudio";
import { MathText } from "@/components/workspace/MathText";
import type { BrandingConfig, CbseQuestionPaperDocument } from "@/lib/schemas";

export function PaperReader({
  doc,
  branding,
}: {
  doc: CbseQuestionPaperDocument;
  branding: BrandingConfig;
}) {
  const [view, setView] = useState<"paper" | "answer_key">("paper");

  return (
    <div className="space-y-4">
      {/* Top Segmented Toggle */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="inline-flex rounded-xl bg-slate-100 p-1">
          <button
            type="button"
            onClick={() => setView("paper")}
            className={`rounded-lg px-3.5 py-1.5 text-xs font-bold transition ${
              view === "paper"
                ? "bg-violet-600 text-white shadow-xs"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Question Paper
          </button>
          <button
            type="button"
            onClick={() => setView("answer_key")}
            className={`rounded-lg px-3.5 py-1.5 text-xs font-bold transition ${
              view === "answer_key"
                ? "bg-emerald-600 text-white shadow-xs"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Answer Key &amp; Marking Scheme
          </button>
        </div>

        <span className="rounded-full bg-slate-100 px-3 py-1 text-[11px] font-bold text-slate-700">
          {doc.blueprint_verification.total_questions_count} Questions ·{" "}
          {doc.paper_metadata.total_marks} Marks
        </span>
      </div>

      {/* Print-Style A4 Sheet */}
      <div className="relative overflow-hidden rounded-2xl border border-slate-200 bg-white p-6 text-slate-900 shadow-sm">
        {branding.enabled && branding.watermark_text && (
          <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
            <span className="-rotate-30 select-none text-4xl font-extrabold tracking-widest text-slate-900/[0.05]">
              {branding.watermark_text}
            </span>
          </div>
        )}

        <div className="relative z-10">
          {branding.enabled &&
            (branding.institute_name ||
              branding.header_text ||
              (branding.include_logo && branding.logo_data_url)) && (
            <div className="mb-4 flex items-center justify-between rounded-xl border border-violet-200 border-l-4 border-l-violet-700 bg-white px-4 py-2.5">
              <div className="flex items-center gap-3">
                {branding.include_logo && branding.logo_data_url && (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={branding.logo_data_url}
                    alt="Institute Logo"
                    className="h-10 w-auto max-w-[90px] object-contain"
                  />
                )}
                <div>
                  {branding.institute_name && (
                    <div className="text-sm font-extrabold text-violet-900">
                      {branding.institute_name}
                    </div>
                  )}
                  {branding.header_text && (
                    <div className="text-[11px] text-slate-500">{branding.header_text}</div>
                  )}
                </div>
              </div>
              <span className="text-[11px] font-bold text-slate-500">
                {doc.paper_metadata.difficulty}
              </span>
            </div>
          )}

          {view === "paper" ? (
            <div className="space-y-4">
              <div className="border-b-2 border-slate-900 pb-3 text-center">
                <h1 className="text-lg font-extrabold">{doc.paper_metadata.title}</h1>
                <div className="text-xs font-semibold text-slate-600">
                  {doc.paper_metadata.class_level} · {doc.paper_metadata.subject}
                </div>
                <div className="mt-2 flex justify-between text-xs font-bold">
                  <span>Time Allowed: {doc.paper_metadata.duration_minutes} Mins</span>
                  <span>Maximum Marks: {doc.paper_metadata.total_marks}</span>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                <div className="mb-1 font-bold">General Instructions:</div>
                <ol className="list-decimal space-y-0.5 pl-4 text-slate-700">
                  {doc.paper_metadata.general_instructions.map((ins, i) => (
                    <li key={i}>{ins}</li>
                  ))}
                </ol>
              </div>

              {doc.sections.map((sec) => (
                <div key={sec.section_id} className="space-y-3">
                  <div className="border-y border-slate-300 bg-slate-100/80 px-3 py-1.5">
                    <div className="text-xs font-extrabold">
                      SECTION {sec.section_id} — {sec.section_title} ({sec.section_total_marks}{" "}
                      Marks)
                    </div>
                    <div className="text-[11px] text-slate-600">{sec.section_instructions}</div>
                  </div>

                  {sec.questions.map((q) => (
                    <div key={q.question_number} className="space-y-1.5 text-xs">
                      <div className="flex justify-between gap-4">
                        <div>
                          <strong>Q{q.question_number}.</strong>{" "}
                          {q.question_type === "ASSERTION_REASON" ? (
                            <div className="ml-4 mt-1 space-y-0.5">
                              <div>
                                <strong>Assertion (A):</strong>{" "}
                                <MathText text={q.assertion_text_latex || ""} />
                              </div>
                              <div>
                                <strong>Reason (R):</strong>{" "}
                                <MathText text={q.reason_text_latex || ""} />
                              </div>
                            </div>
                          ) : (
                            <MathText text={q.question_text_latex} />
                          )}
                        </div>
                        <span className="shrink-0 font-bold">[{q.marks}]</span>
                      </div>

                      {q.options && (
                        <div className="ml-5 grid grid-cols-1 gap-1 sm:grid-cols-2">
                          {q.options.map((opt) => (
                            <div key={opt.label}>
                              <strong>{opt.label}</strong> <MathText text={opt.text_latex} />
                            </div>
                          ))}
                        </div>
                      )}

                      {q.case_study_sub_questions && (
                        <div className="ml-5 space-y-1.5">
                          {q.case_study_sub_questions.map((sq) => (
                            <div key={sq.sub_label}>
                              <div className="flex justify-between gap-2">
                                <div>
                                  <strong>{sq.sub_label}</strong>{" "}
                                  <MathText text={sq.question_text_latex} />
                                </div>
                                <span className="font-bold">[{sq.marks}]</span>
                              </div>
                              {sq.has_internal_choice && sq.or_alternative && (
                                <div className="mt-1">
                                  <div className="text-center text-[10px] font-bold">OR</div>
                                  <div>
                                    <strong>{sq.sub_label}</strong>{" "}
                                    <MathText text={sq.or_alternative.question_text_latex} />
                                  </div>
                                </div>
                              )}
                            </div>
                          ))}
                        </div>
                      )}

                      {q.has_internal_choice && q.or_alternative && (
                        <div className="ml-4">
                          <div className="my-1 text-center text-[10px] font-bold">OR</div>
                          <MathText text={q.or_alternative.question_text_latex} />
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              ))}
            </div>
          ) : (
            <div className="space-y-3">
              <div className="border-b-2 border-emerald-700 pb-2 text-center">
                <h2 className="text-base font-extrabold text-emerald-900">
                  TEACHER ANSWER KEY &amp; STEP-BY-STEP MARKING SCHEME
                </h2>
              </div>
              {doc.sections.map((sec) => (
                <div key={sec.section_id} className="space-y-2">
                  <div className="text-xs font-extrabold text-slate-800">
                    Section {sec.section_id}
                  </div>
                  {sec.questions.map((q) => (
                    <div
                      key={q.question_number}
                      className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-3 text-xs"
                    >
                      <div className="font-bold text-slate-900">
                        Q{q.question_number} ({q.marks}M · {q.source_chapter})
                      </div>
                      {q.question_type === "CASE_STUDY" && q.case_study_sub_questions ? (
                        <div className="mt-1 space-y-1">
                          {q.case_study_sub_questions.map((sq) => (
                            <div key={sq.sub_label}>
                              <strong>{sq.sub_label}</strong>{" "}
                              <MathText text={sq.marking_scheme.final_answer_latex} />
                              <ul className="list-disc pl-4 text-[11px] text-slate-700">
                                {sq.marking_scheme.steps.map((st) => (
                                  <li key={st.step_number}>
                                    <MathText text={st.value_point_latex} />{" "}
                                    <strong>[{st.marks_awarded}M]</strong>
                                  </li>
                                ))}
                              </ul>
                            </div>
                          ))}
                        </div>
                      ) : q.marking_scheme ? (
                        <div className="mt-1">
                          <div>
                            <strong>Answer:</strong>{" "}
                            {q.marking_scheme.correct_option
                              ? `${q.marking_scheme.correct_option} — `
                              : ""}
                            <MathText text={q.marking_scheme.final_answer_latex} />
                          </div>
                          <ul className="mt-1 list-disc pl-4 text-[11px] text-slate-700">
                            {q.marking_scheme.steps.map((st) => (
                              <li key={st.step_number}>
                                <MathText text={st.value_point_latex} />{" "}
                                <strong>[{st.marks_awarded}M]</strong>
                              </li>
                            ))}
                          </ul>
                        </div>
                      ) : null}
                    </div>
                  ))}
                </div>
              ))}
              {doc.interactive_map && (
                <div className="pt-2">
                  <InteractiveMapStudio spec={doc.interactive_map} />
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

"use client";

import {
  BookOpen,
  Check,
  CheckSquare,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  Copy,
  FileCheck2,
  Lightbulb,
  Square,
} from "lucide-react";
import { useState } from "react";

import { InteractiveMapStudio } from "@/components/workspace/InteractiveMapStudio";
import { MathText } from "@/components/workspace/MathText";
import { VisualGraphCanvas } from "@/components/workspace/VisualGraphCanvas";
import { resolveDiagramImageUrl } from "@/lib/api-client";
import type {
  CollegeDerivation,
  CollegeNotesDocument,
  DiagramAsset,
  DiagramReference,
  SchoolNotesDocument,
  TopicQuickRecall,
} from "@/lib/schemas";

function resolveDiagramUrl(
  ref: DiagramReference | null | undefined,
  diagrams: DiagramAsset[],
  combinedHash?: string | null,
  requestHash?: string | null,
): string | null {
  if (!ref) return null;
  const match = diagrams.find(
    (d) =>
      (ref.pdf_diagram_id && d.diagram_id === ref.pdf_diagram_id) ||
      (ref.web_search_query &&
        d.search_query &&
        d.search_query.trim().toLowerCase() === ref.web_search_query.trim().toLowerCase()),
  );
  if (!match) return null;
  return resolveDiagramImageUrl(match.diagram_id, combinedHash, requestHash);
}

function CopyCodeButton({ code }: { code: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      type="button"
      onClick={() => {
        if (typeof navigator !== "undefined" && navigator.clipboard) {
          void navigator.clipboard.writeText(code).then(() => {
            setCopied(true);
            window.setTimeout(() => setCopied(false), 1800);
          });
        }
      }}
      className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-800 px-2 py-0.5 text-[10px] font-bold text-slate-100 transition hover:bg-slate-700"
    >
      {copied ? <Check className="h-3 w-3 text-emerald-400" /> : <Copy className="h-3 w-3" />}
      {copied ? "Copied" : "Copy"}
    </button>
  );
}

function ToggleAnswer({
  label,
  answer,
  points,
}: {
  label: string;
  answer: string;
  points?: string[];
}) {
  const [open, setOpen] = useState(false);
  return (
    <div className="mt-2">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="inline-flex items-center gap-1 rounded-lg bg-violet-100/80 px-2.5 py-1 text-[11px] font-bold text-violet-800 hover:bg-violet-200/80"
      >
        {open ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        {open ? `Hide ${label}` : `Show ${label}`}
      </button>
      {open && (
        <div className="mt-2 rounded-xl border border-emerald-200 bg-emerald-50/70 p-3 text-xs text-slate-800">
          <MathText text={answer} />
          {points && points.length > 0 && (
            <ul className="mt-1.5 list-disc pl-4 text-[11px] text-emerald-900">
              {points.map((pt, i) => (
                <li key={i}>
                  <MathText text={pt} />
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}

function QuickRecallStrip({ recall }: { recall: TopicQuickRecall }) {
  return (
    <div className="grid gap-2.5 md:grid-cols-3">
      <div className="rounded-xl border border-sky-200 bg-sky-50/75 p-3 text-xs">
        <div className="mb-1 text-[10px] font-extrabold uppercase tracking-wider text-sky-900">
          Visual Mental Picture
        </div>
        <p className="leading-relaxed text-slate-800">
          <MathText text={recall.visual_mental_picture} />
        </p>
      </div>
      <div className="rounded-xl border border-emerald-200 bg-emerald-50/75 p-3 text-xs">
        <div className="mb-1 text-[10px] font-extrabold uppercase tracking-wider text-emerald-900">
          When to Use in Exam
        </div>
        <p className="leading-relaxed text-slate-800">
          <MathText text={recall.when_to_use} />
        </p>
      </div>
      <div className="rounded-xl border border-rose-200 bg-rose-50/75 p-3 text-xs">
        <div className="mb-1 text-[10px] font-extrabold uppercase tracking-wider text-rose-900">
          #1 Mistake to Avoid
        </div>
        <p className="leading-relaxed text-slate-800">
          <MathText text={recall.mistake_to_avoid} />
        </p>
      </div>
    </div>
  );
}

function CollapsibleDerivationCard({ der }: { der: CollegeDerivation }) {
  const [open, setOpen] = useState(true);
  return (
    <div className="space-y-2 rounded-xl border border-amber-200 bg-[#FEF3C7]/55 p-3.5 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="font-bold text-amber-950">
          Exam Theory Proof · {der.derivation_id}: {der.title}
        </div>
        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          className="inline-flex items-center gap-1 rounded-lg border border-amber-300 bg-white/90 px-2.5 py-1 text-[11px] font-bold text-amber-950 hover:bg-white"
        >
          {open ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
          {open ? "Hide Proof" : `Expand Proof (${der.steps.length} Steps)`}
        </button>
      </div>
      <p className="text-slate-700">
        <strong>Goal:</strong> <MathText text={der.goal_statement} />
      </p>
      {open && (
        <>
          <div className="rounded-lg bg-white/85 px-3 py-1.5">
            <MathText text={der.starting_equation_latex} display />
          </div>
          {der.steps.map((st) => (
            <div
              key={st.step_number}
              className="rounded-r-lg border-l-2 border-amber-500 bg-white/65 py-1.5 pl-3 pr-2 text-slate-800"
            >
              <div className="font-semibold">
                <span className="mr-1.5 rounded bg-amber-100 px-1.5 py-0.5 font-mono text-[10px] text-amber-900">
                  {String(st.step_number).padStart(2, "0")}
                </span>
                {st.step_heading} ({st.operation_applied})
              </div>
              <p className="mt-0.5 text-slate-600">
                <MathText text={st.explanation} />
              </p>
              <MathText text={st.equation_latex} display />
            </div>
          ))}
          <div className="rounded-lg border border-emerald-200 bg-white px-3 py-1.5 font-bold">
            Final Result: <MathText text={der.final_result_latex} display />
          </div>
        </>
      )}
    </div>
  );
}

export function NotesReader({
  doc,
  diagrams,
  combinedHash,
  requestHash,
  onGenerateTestPaper,
}: {
  doc: SchoolNotesDocument | CollegeNotesDocument;
  diagrams: DiagramAsset[];
  combinedHash?: string | null;
  requestHash?: string | null;
  onGenerateTestPaper?: () => void;
}) {
  const [checkedItems, setCheckedItems] = useState<Record<string, boolean>>({});
  const [collegeTab, setCollegeTab] = useState<"notes" | "questions">("notes");
  const [focusTopicIdx, setFocusTopicIdx] = useState<number | null>(null);
  const [revealedHints, setRevealedHints] = useState<Record<number, boolean>>({});
  const [textScale, setTextScale] = useState<"normal" | "large" | "xlarge">("normal");

  const scaleToolbar = (
    <div className="inline-flex items-center gap-1 rounded-xl border border-slate-200/90 bg-white/90 p-0.5 text-[11px] font-bold">
      <span className="px-1.5 text-[10px] font-bold text-slate-400">Size</span>
      {(
        [
          { key: "normal", label: "A" },
          { key: "large", label: "A+" },
          { key: "xlarge", label: "A++" },
        ] as const
      ).map((item) => (
        <button
          key={item.key}
          type="button"
          onClick={() => setTextScale(item.key)}
          className={`rounded-lg px-2 py-0.5 transition ${
            textScale === item.key
              ? "bg-violet-600 text-white shadow-xs"
              : "text-slate-600 hover:bg-slate-100"
          }`}
        >
          {item.label}
        </button>
      ))}
    </div>
  );

  const scaleClass =
    textScale === "xlarge"
      ? "space-y-5 [&_.text-xs]:text-sm [&_.text-sm]:text-base [&_.text-base]:text-lg"
      : textScale === "large"
        ? "space-y-5 [&_.text-xs]:text-[13px] [&_.text-sm]:text-[15px] [&_.text-base]:text-[17px]"
        : "space-y-5";

  if (doc.doc_type === "school_notes") {
    return (
      <div className={scaleClass}>
        <div className="border-b border-slate-200/80 pb-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="inline-block rounded-full bg-violet-100 px-3 py-0.5 text-[11px] font-bold text-violet-800">
              CBSE Class {doc.class_level} · {doc.subject} · {doc.language}
            </span>
            {scaleToolbar}
          </div>
          <h1 className="mt-2 text-2xl font-extrabold tracking-tight text-slate-900">
            {doc.chapter_title}
          </h1>
          <div className="mt-3 rounded-xl bg-violet-50/70 p-3">
            <div className="mb-1 text-xs font-bold text-violet-900">Learning Objectives</div>
            <ul className="list-disc space-y-1 pl-5 text-xs text-slate-700">
              {doc.learning_objectives.map((obj, idx) => (
                <li key={idx}>
                  <MathText text={obj} />
                </li>
              ))}
            </ul>
          </div>
        </div>

        {doc.topics.map((topic, tIdx) => (
          <section key={tIdx} className="space-y-4">
            <h2 className="text-lg font-extrabold text-violet-900">
              {tIdx + 1}. {topic.topic_title}
            </h2>
            <div className="rounded-xl border border-sky-200 bg-sky-50/75 p-3.5 text-xs text-slate-800">
              <div className="mb-1 flex items-center gap-1.5 font-bold text-sky-900">
                <Lightbulb className="h-4 w-4 text-sky-600" />
                Zero-to-Hero Foundation
              </div>
              <MathText text={topic.zero_to_hero_intro} />
            </div>

            {topic.subtopics.map((sub, sIdx) => (
              <div
                key={sIdx}
                className="space-y-3 rounded-2xl border border-white/90 bg-white/80 p-4 shadow-xs"
              >
                <h3 className="text-base font-bold text-slate-900">
                  {tIdx + 1}.{sIdx + 1} {sub.subtopic_title}
                </h3>
                <p className="text-sm leading-relaxed text-slate-700">
                  <MathText text={sub.beginner_explanation} />
                </p>

                {sub.core_concepts.length > 0 && (
                  <div className="rounded-xl border border-violet-200 bg-violet-50/60 p-3">
                    <div className="mb-1 text-xs font-bold text-violet-900">
                      Exam-Ready Key Points
                    </div>
                    <ul className="list-disc space-y-1 pl-5 text-xs text-slate-800">
                      {sub.core_concepts.map((c, ci) => (
                        <li key={ci}>
                          <MathText text={c} />
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {sub.exam_keywords.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-[11px] font-bold text-slate-500">
                      Must-Write Keywords:
                    </span>
                    {sub.exam_keywords.map((kw, ki) => (
                      <span
                        key={ki}
                        className="rounded-full bg-violet-100 px-2.5 py-0.5 text-[11px] font-bold text-violet-800"
                      >
                        {kw}
                      </span>
                    ))}
                  </div>
                )}

                {sub.formulas.map((f, fi) => (
                  <div
                    key={fi}
                    className="rounded-xl border border-amber-200 bg-[#FEF3C7]/75 p-3"
                  >
                    <div className="text-xs font-bold text-amber-900">{f.label}</div>
                    <div className="my-1 text-slate-900">
                      <MathText text={f.latex} display />
                    </div>
                    {f.variables.length > 0 && (
                      <div className="flex flex-wrap gap-3 text-[11px] text-amber-950">
                        {f.variables.map((v, vi) => (
                          <span key={vi}>
                            <MathText text={v.symbol_latex} />: {v.meaning}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                ))}

                {sub.diagrams.map((dRef, di) => {
                  const src = resolveDiagramUrl(dRef, diagrams, combinedHash, requestHash);
                  if (!src) return null;
                  return (
                    <figure
                      key={di}
                      className="rounded-xl border border-sky-200 bg-white p-3 text-center"
                    >
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img
                        src={src}
                        alt={dRef.caption}
                        className="mx-auto max-h-60 rounded-lg object-contain"
                      />
                      <figcaption className="mt-1.5 text-xs italic text-slate-500">
                        {dRef.caption}
                      </figcaption>
                    </figure>
                  );
                })}

                {(sub.visual_graphs ?? []).map((vg, gi) => (
                  <VisualGraphCanvas key={vg.graph_id || gi} spec={vg} />
                ))}

                {(sub.interactive_maps ?? []).map((im, mi) => (
                  <InteractiveMapStudio key={im.map_id || mi} spec={im} />
                ))}

                {sub.worked_examples.map((ex, ei) => (
                  <div
                    key={ei}
                    className="rounded-xl border border-slate-200 bg-slate-50/90 p-3 text-xs"
                  >
                    <div className="font-bold text-slate-900">
                      Worked Example: <MathText text={ex.problem_statement} />
                    </div>
                    <ol className="mt-1.5 list-decimal space-y-1 pl-5 text-slate-700">
                      {ex.solution_steps.map((st, si) => (
                        <li key={si}>
                          <MathText text={st} />
                        </li>
                      ))}
                    </ol>
                    <div className="mt-1.5 font-bold text-emerald-700">
                      Answer: <MathText text={ex.final_answer} />
                    </div>
                  </div>
                ))}

                {sub.tables.map((tbl, ti) => (
                  <div key={ti} className="overflow-x-auto">
                    <table className="w-full border-collapse text-left text-xs">
                      <thead>
                        <tr className="bg-violet-100/80 text-violet-950">
                          {tbl.headers.map((h, hi) => (
                            <th key={hi} className="border border-slate-200 px-3 py-1.5 font-bold">
                              {h}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {tbl.rows.map((row, ri) => (
                          <tr key={ri} className="bg-white/90">
                            {row.map((cell, ci) => (
                              <td key={ci} className="border border-slate-200 px-3 py-1.5">
                                <MathText text={cell} />
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ))}

                <div className="rounded-xl border border-violet-200 bg-white p-3">
                  <div className="text-xs font-bold text-violet-900">
                    Sub-topic Quick Check
                  </div>
                  {sub.subtopic_questions.map((sq, qi) => (
                    <div key={qi} className="mt-1.5 text-xs text-slate-800">
                      <span className="mr-1.5 rounded bg-violet-100 px-1.5 py-0.5 text-[10px] font-bold text-violet-800">
                        {sq.marks}M
                      </span>
                      <MathText text={sq.question_text} />
                      <ToggleAnswer label="Answer" answer={sq.answer_text} />
                    </div>
                  ))}
                </div>

                {sub.quick_recall && <QuickRecallStrip recall={sub.quick_recall} />}
              </div>
            ))}
          </section>
        ))}

        {/* 2-3 Summary Slides */}
        <section className="space-y-3">
          <h2 className="text-lg font-extrabold text-slate-900">Chapter Summary Recap</h2>
          <div className="grid gap-3 md:grid-cols-2">
            {doc.summary_slides.map((s, idx) => (
              <div
                key={idx}
                className="rounded-xl border border-amber-200 bg-amber-50/70 p-3.5 text-xs"
              >
                <div className="font-bold text-amber-950">{s.slide_title}</div>
                <ul className="mt-1.5 list-disc space-y-1 pl-4 text-slate-800">
                  {s.bullet_points.map((b, bi) => (
                    <li key={bi}>
                      <MathText text={b} />
                    </li>
                  ))}
                </ul>
                {s.must_remember_formula_latex && (
                  <div className="mt-2 rounded-lg bg-white/80 px-2 py-1">
                    <MathText text={s.must_remember_formula_latex} display />
                  </div>
                )}
              </div>
            ))}
          </div>
        </section>

        {/* Mixed Practice Questions (2, 3, 4, 5 Marks) */}
        <section className="space-y-3">
          <h2 className="text-lg font-extrabold text-slate-900">
            Mixed Practice Questions (2, 3, 4 &amp; 5 Marks)
          </h2>
          {doc.mixed_practice_questions.map((pq) => (
            <div
              key={pq.q_no}
              className="rounded-xl border border-slate-200 bg-white/90 p-3.5 text-xs"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="font-semibold text-slate-900">
                  <strong>Q{pq.q_no}.</strong> <MathText text={pq.question_text} />
                </div>
                <span className="shrink-0 rounded-full bg-violet-100 px-2 py-0.5 text-[10px] font-bold text-violet-800">
                  {pq.marks} Marks
                </span>
              </div>
              <ToggleAnswer
                label="Model Answer"
                answer={pq.model_answer}
                points={pq.marking_points}
              />
            </div>
          ))}
        </section>
      </div>
    );
  }

  // --- College Notes Document ---
  const importantQuestionsSection = (
    <section className="space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-extrabold text-slate-900">
          Important University Exam Questions ({doc.possible_university_exam_questions.length})
        </h2>
        {onGenerateTestPaper && (
          <button
            type="button"
            onClick={onGenerateTestPaper}
            className="inline-flex items-center gap-1.5 rounded-xl bg-sky-600 px-3 py-1.5 text-xs font-bold text-white shadow-xs transition hover:bg-sky-700"
          >
            <FileCheck2 className="h-3.5 w-3.5" />
            Generate Test Paper from Syllabus
          </button>
        )}
      </div>
      {doc.possible_university_exam_questions.map((uq) => {
        const showHints = Boolean(revealedHints[uq.question_number]);
        return (
          <div
            key={uq.question_number}
            className="rounded-xl border border-sky-200 bg-white/90 p-3.5 text-xs"
          >
            <div className="flex items-start justify-between gap-2">
              <div className="space-y-1 font-semibold text-slate-900">
                <div>
                  <strong>Q{uq.question_number}.</strong>{" "}
                  <MathText text={uq.question_text_latex} />
                </div>
                <div className="text-[11px] font-medium text-sky-800">
                  Topic: {uq.topic_covered}
                </div>
              </div>
              <span className="shrink-0 rounded-full bg-sky-100 px-2 py-0.5 text-[10px] font-bold text-sky-800">
                {uq.marks}M · {uq.expected_length_pages}
              </span>
            </div>
            <div className="mt-2">
              <button
                type="button"
                onClick={() =>
                  setRevealedHints((prev) => ({
                    ...prev,
                    [uq.question_number]: !prev[uq.question_number],
                  }))
                }
                className="inline-flex items-center gap-1 rounded-lg bg-sky-50 px-2.5 py-1 text-[11px] font-bold text-sky-900 hover:bg-sky-100"
              >
                {showHints ? (
                  <>
                    <ChevronUp className="h-3.5 w-3.5" /> Hide Answer Structure
                  </>
                ) : (
                  <>
                    <ChevronDown className="h-3.5 w-3.5" /> Show Answer Checklist
                  </>
                )}
              </button>
              {showHints && (
                <ul className="mt-2 list-disc space-y-0.5 pl-4 text-[11px] text-slate-700">
                  {uq.answer_structure_hints.map((h, hi) => (
                    <li key={hi}>
                      <MathText text={h} />
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        );
      })}
    </section>
  );

  return (
    <div className={scaleClass}>
      <div className="border-b border-slate-200/80 pb-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="inline-block rounded-full bg-sky-100 px-3 py-0.5 text-[11px] font-bold text-sky-800">
            College / B.Tech · {doc.module_metadata.subject_domain} ·{" "}
            {doc.module_metadata.language_mode}
          </span>
          {scaleToolbar}
        </div>
        <h1 className="mt-2 text-2xl font-extrabold tracking-tight text-slate-900">
          {doc.module_metadata.unit_title}
        </h1>
        <p className="mt-1 text-xs font-medium text-slate-500">
          Estimated revision time: {doc.module_metadata.estimated_study_time_minutes} mins
        </p>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
          <div className="inline-flex rounded-xl bg-slate-100 p-1">
            <button
              type="button"
              onClick={() => setCollegeTab("notes")}
              className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                collegeTab === "notes"
                  ? "bg-sky-600 text-white shadow-xs"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Full Notes &amp; Syllabus
            </button>
            <button
              type="button"
              onClick={() => setCollegeTab("questions")}
              className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                collegeTab === "questions"
                  ? "bg-violet-600 text-white shadow-xs"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Important Questions ({doc.possible_university_exam_questions.length})
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {onGenerateTestPaper && (
              <button
                type="button"
                onClick={onGenerateTestPaper}
                className="inline-flex items-center gap-1.5 rounded-xl border border-sky-200 bg-sky-50 px-3 py-1.5 text-xs font-bold text-sky-900 transition hover:bg-sky-100"
              >
                <FileCheck2 className="h-3.5 w-3.5" />
                Generate Test Paper
              </button>
            )}
            {collegeTab === "notes" && doc.topics.length > 1 && (
              <button
                type="button"
                onClick={() => setFocusTopicIdx((prev) => (prev === null ? 0 : null))}
                className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-bold transition ${
                  focusTopicIdx !== null
                    ? "border-orange-300 bg-orange-50 text-orange-900"
                    : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                <BookOpen className="h-3.5 w-3.5" />
                {focusTopicIdx !== null ? "Show All Topics" : "Topic-by-Topic Studio"}
              </button>
            )}
          </div>
        </div>
      </div>

      {collegeTab === "questions" ? (
        importantQuestionsSection
      ) : (
        <>

      {/* Interactive Syllabus Check-Sheet */}
      <section className="rounded-2xl border border-sky-200 bg-sky-50/75 p-4">
        <h2 className="mb-2 text-sm font-extrabold text-sky-950">
          Syllabus Check-Sheet (Click to Mark Revised)
        </h2>
        <div className="space-y-1.5">
          {doc.syllabus_check_sheet.map((item) => {
            const checked = Boolean(checkedItems[item.item_id]);
            return (
              <button
                key={item.item_id}
                type="button"
                onClick={() =>
                  setCheckedItems((prev) => ({
                    ...prev,
                    [item.item_id]: !prev[item.item_id],
                  }))
                }
                className="flex w-full items-center justify-between rounded-xl border border-white/90 bg-white/85 px-3 py-2 text-left text-xs transition hover:bg-white"
              >
                <div className="flex items-center gap-2.5">
                  {checked ? (
                    <CheckSquare className="h-4 w-4 shrink-0 text-emerald-600" />
                  ) : (
                    <Square className="h-4 w-4 shrink-0 text-slate-400" />
                  )}
                  <span className={checked ? "line-through text-slate-400" : "font-semibold text-slate-800"}>
                    {item.topic_name} — {item.subtopic_name}
                  </span>
                </div>
                <div className="flex shrink-0 items-center gap-1.5">
                  <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-bold text-slate-600">
                    {item.scope_size}
                  </span>
                  <span
                    className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                      item.exam_priority === "High"
                        ? "bg-rose-100 text-rose-800"
                        : "bg-amber-100 text-amber-800"
                    }`}
                  >
                    {item.exam_priority}
                  </span>
                </div>
              </button>
            );
          })}
        </div>
      </section>

      {doc.module_metadata.formula_cheat_sheet.length > 0 && (
        <section className="grid gap-2.5 md:grid-cols-2">
          {doc.module_metadata.formula_cheat_sheet.map((f, fi) => (
            <div
              key={fi}
              className="rounded-xl border border-amber-200 bg-[#FEF3C7]/75 p-3 text-xs"
            >
              <div className="font-bold text-amber-950">{f.formula_name}</div>
              <MathText text={f.formula_latex} display />
              <div className="text-[11px] text-slate-700">
                <MathText text={f.variables_legend} />
              </div>
            </div>
          ))}
        </section>
      )}

      {doc.topics.length > 1 && (
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => setFocusTopicIdx(null)}
            className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
              focusTopicIdx === null
                ? "bg-slate-900 text-white"
                : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
            }`}
          >
            All Topics ({doc.topics.length})
          </button>
          {doc.topics.map((t, idx) => (
            <button
              key={t.topic_id}
              type="button"
              onClick={() => setFocusTopicIdx(idx)}
              className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                focusTopicIdx === idx
                  ? "bg-orange-600 text-white"
                  : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              {t.topic_id}: {t.topic_title.length > 26 ? `${t.topic_title.slice(0, 26)}…` : t.topic_title}
            </button>
          ))}
        </div>
      )}

      {(focusTopicIdx !== null
        ? [doc.topics[Math.min(focusTopicIdx, doc.topics.length - 1)]].filter(Boolean)
        : doc.topics
      ).map((topic) => {
        const diagUrl = resolveDiagramUrl(topic.diagram, diagrams, combinedHash, requestHash);
        return (
          <section
            key={topic.topic_id}
            className="space-y-3.5 rounded-2xl border border-slate-200/80 bg-white/90 p-4 shadow-xs"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="space-y-1">
                <span className="inline-block rounded-md bg-orange-100 px-2 py-0.5 font-mono text-[10px] font-bold text-orange-900">
                  {topic.topic_id} · Scope: {topic.scope_size}
                </span>
                <h2 className="text-lg font-extrabold text-slate-900">
                  {topic.topic_title}
                </h2>
              </div>
              <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[10px] font-bold text-emerald-900">
                5–7 Mark Exam Depth
              </span>
            </div>

            <div className="rounded-xl border border-violet-200 bg-violet-50/75 p-3.5 text-xs text-slate-900">
              <div className="mb-1 text-[10px] font-extrabold uppercase tracking-wider text-violet-900">
                Exact Exam Definition (Write This for Definition Marks)
              </div>
              <MathText text={topic.textbook_definition} />
            </div>

            <div className="rounded-xl border border-sky-200 bg-sky-50/75 p-3 text-xs text-slate-800">
              <div className="mb-1 flex items-center gap-1.5 font-bold text-sky-950">
                <Lightbulb className="h-3.5 w-3.5 text-sky-600" />
                Zero-to-Hero Intuition
              </div>
              <MathText text={topic.zero_to_hero_intuition} />
            </div>

            {topic.key_terms_glossary.length > 0 && (
              <div className="grid gap-2 sm:grid-cols-2">
                {topic.key_terms_glossary.map((g, gi) => (
                  <div
                    key={gi}
                    className="rounded-xl border border-slate-200 bg-slate-50/90 px-3 py-2 text-xs"
                  >
                    <div className="font-bold text-slate-900">{g.term}</div>
                    <div className="mt-0.5 text-[11px] leading-relaxed text-slate-700">
                      <MathText text={g.simple_meaning} />
                    </div>
                  </div>
                ))}
              </div>
            )}

            {topic.detailed_theory_sections.map((sec, si) => (
              <div key={si} className="space-y-1.5 rounded-xl border border-slate-200/80 bg-slate-50/40 p-3">
                <h3 className="text-sm font-extrabold text-slate-900">{sec.heading}</h3>
                <div className="text-xs leading-relaxed text-slate-700">
                  <MathText text={sec.explanation_latex} />
                </div>
                {sec.key_points.length > 0 && (
                  <ul className="list-disc space-y-1 pl-5 text-xs text-slate-800">
                    {sec.key_points.map((kp, ki) => (
                      <li key={ki}>
                        <MathText text={kp} />
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ))}

            {(topic.visual_graphs ?? []).map((vg, gi) => (
              <VisualGraphCanvas key={vg.graph_id || gi} spec={vg} />
            ))}

            {(topic.interactive_maps ?? []).map((im, mi) => (
              <InteractiveMapStudio key={im.map_id || mi} spec={im} />
            ))}

            {diagUrl && topic.diagram && (
              <figure className="rounded-xl border border-sky-200 bg-white p-3 text-center">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={diagUrl}
                  alt={topic.diagram.caption}
                  className="mx-auto max-h-60 rounded-lg object-contain"
                />
                <figcaption className="mt-1.5 text-xs italic text-slate-500">
                  {topic.diagram.caption}
                </figcaption>
              </figure>
            )}

            {topic.derivations.map((der) => (
              <CollapsibleDerivationCard key={der.derivation_id} der={der} />
            ))}

            {topic.solved_numericals.map((num) => (
              <div
                key={num.problem_id}
                className="space-y-2 rounded-xl border border-slate-200 bg-slate-50/90 p-3.5 text-xs"
              >
                <div className="font-bold text-slate-900">
                  {num.problem_id}: <MathText text={num.problem_statement_latex} />
                </div>
                {num.solution_steps.map((st) => (
                  <div key={st.step_number}>
                    <span className="font-semibold">
                      Step {st.step_number} ({st.step_heading}):
                    </span>{" "}
                    <MathText text={st.explanation} />
                    <MathText text={st.calculation_latex} display />
                  </div>
                ))}
                <div className="font-bold text-emerald-700">
                  Final Answer: <MathText text={num.final_answer_latex} />
                </div>
              </div>
            ))}

            {(topic.code_examples ?? []).map((ce) => (
              <div
                key={ce.code_id}
                className="space-y-3 rounded-xl border border-slate-200 bg-slate-50/90 p-3.5 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="font-extrabold text-slate-900">
                    {ce.code_id}: {ce.title}
                  </div>
                  <div className="flex items-center gap-1.5">
                    <CopyCodeButton code={ce.code} />
                    <span className="rounded-md bg-slate-800 px-2 py-0.5 text-[10px] font-bold text-white">
                      {ce.language}
                    </span>
                  </div>
                </div>

                {ce.prerequisite_terms.length > 0 && (
                  <div>
                    <div className="mb-1 text-[11px] font-bold text-violet-900">
                      Before Reading the Code — Terms You Need:
                    </div>
                    <ul className="space-y-1">
                      {ce.prerequisite_terms.map((pt, pti) => (
                        <li key={pti} className="text-slate-700">
                          <span className="font-bold text-slate-900">{pt.term}:</span>{" "}
                          <MathText text={pt.simple_meaning} />
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                <pre className="overflow-x-auto rounded-lg bg-slate-900 p-3 font-mono text-[11px] leading-relaxed text-slate-50">
                  <code>{ce.code}</code>
                </pre>

                {ce.line_by_line_explanation.length > 0 && (
                  <div className="overflow-x-auto">
                    <div className="mb-1 text-[11px] font-bold text-slate-800">
                      Line-by-Line Explanation:
                    </div>
                    <table className="w-full border-collapse text-left text-xs">
                      <thead>
                        <tr className="bg-slate-200/80 text-slate-900">
                          <th className="w-1/3 border border-slate-300 px-2.5 py-1 font-bold">
                            Code Line / Part
                          </th>
                          <th className="border border-slate-300 px-2.5 py-1 font-bold">
                            Easy Meaning
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        {ce.line_by_line_explanation.map((le, lei) => (
                          <tr key={lei} className="bg-white">
                            <td className="border border-slate-200 px-2.5 py-1 font-mono text-[11px] text-slate-900">
                              {le.line_or_part}
                            </td>
                            <td className="border border-slate-200 px-2.5 py-1 text-slate-700">
                              <MathText text={le.simple_explanation} />
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                <div className="space-y-1 text-slate-700">
                  <div>
                    <strong className="text-slate-900">Dry Run Trace:</strong>{" "}
                    <MathText text={ce.dry_run_trace} />
                  </div>
                  <div>
                    <strong className="text-slate-900">Sample Input / Output:</strong>{" "}
                    <code className="rounded bg-white px-1.5 py-0.5 font-mono text-[11px] text-slate-800">
                      {ce.sample_input_output}
                    </code>
                  </div>
                </div>
              </div>
            ))}

            {topic.comparison_tables.map((tbl) => (
              <div key={tbl.table_id} className="overflow-x-auto">
                <div className="mb-1 text-xs font-bold text-slate-800">{tbl.table_title}</div>
                <table className="w-full border-collapse text-left text-xs">
                  <thead>
                    <tr className="bg-sky-100 text-sky-950">
                      {tbl.column_headers.map((h, hi) => (
                        <th key={hi} className="border border-slate-200 px-3 py-1.5 font-bold">
                          {h}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {tbl.rows.map((r, ri) => (
                      <tr key={ri} className="bg-white">
                        <td className="border border-slate-200 px-3 py-1.5 font-semibold">
                          <MathText text={r.parameter} />
                        </td>
                        {r.values.map((v, vi) => (
                          <td key={vi} className="border border-slate-200 px-3 py-1.5">
                            <MathText text={v} />
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ))}

            {(topic.practice_questions ?? []).length > 0 && (
              <div className="space-y-2">
                <div className="text-xs font-extrabold text-slate-800">
                  Topic Practice Questions (Basic → Medium → Hard)
                </div>
                {(topic.practice_questions ?? []).map((pq, pqi) => (
                  <div
                    key={pqi}
                    className="rounded-xl border border-slate-200/80 bg-white/90 p-3 text-xs"
                  >
                    <div className="mb-1 flex items-center gap-2">
                      <span
                        className={`rounded px-2 py-0.5 text-[10px] font-bold ${
                          pq.difficulty === "Basic"
                            ? "bg-emerald-100 text-emerald-800"
                            : pq.difficulty === "Medium"
                              ? "bg-amber-100 text-amber-800"
                              : "bg-rose-100 text-rose-800"
                        }`}
                      >
                        {pq.difficulty}
                      </span>
                      <span className="font-bold text-slate-900">Q{pqi + 1}</span>
                    </div>
                    <div className="text-slate-800">
                      <MathText text={pq.question_text_latex} />
                    </div>
                    <ToggleAnswer
                      label="Solved Answer"
                      answer={pq.model_answer_latex}
                      points={pq.marking_points}
                    />
                  </div>
                ))}
              </div>
            )}

            {topic.quick_recall && <QuickRecallStrip recall={topic.quick_recall} />}

            <div className="rounded-xl bg-emerald-50/80 px-3 py-2 text-xs text-emerald-950">
              <strong>Exam Presentation Tip:</strong> <MathText text={topic.exam_writing_tip} />
            </div>
          </section>
        );
      })}

      {focusTopicIdx !== null && doc.topics.length > 1 && (
        <div className="flex items-center justify-between rounded-2xl border border-slate-200 bg-white/95 px-3 py-2 shadow-xs">
          <button
            type="button"
            disabled={focusTopicIdx <= 0}
            onClick={() => setFocusTopicIdx((i) => Math.max(0, (i ?? 0) - 1))}
            className="inline-flex items-center gap-1 rounded-xl border border-slate-200 px-3 py-1.5 text-xs font-bold text-slate-800 hover:bg-slate-50 disabled:opacity-40"
          >
            <ChevronLeft className="h-3.5 w-3.5" /> Prev Topic
          </button>
          <span className="rounded-full bg-slate-100 px-3 py-1 font-mono text-[11px] font-bold text-slate-700">
            Topic {Math.min(focusTopicIdx, doc.topics.length - 1) + 1} / {doc.topics.length}
          </span>
          <button
            type="button"
            disabled={focusTopicIdx >= doc.topics.length - 1}
            onClick={() => setFocusTopicIdx((i) => Math.min(doc.topics.length - 1, (i ?? 0) + 1))}
            className="inline-flex items-center gap-1 rounded-xl bg-orange-600 px-3 py-1.5 text-xs font-bold text-white hover:bg-orange-700 disabled:opacity-40"
          >
            Next Topic <ChevronRight className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {importantQuestionsSection}
        </>
      )}
    </div>
  );
}

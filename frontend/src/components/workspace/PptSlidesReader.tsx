"use client";

import { ChevronLeft, ChevronRight, Download, Presentation, Sparkles } from "lucide-react";
import { useState } from "react";

import { MathText } from "@/components/workspace/MathText";
import type { CollegeNotesDocument, SchoolNotesDocument } from "@/lib/schemas";

interface ExamSlideItem {
  slideNo: number;
  tag: string;
  title: string;
  bullets: string[];
  equationLatex?: string | null;
  examWriteAnswer: string;
  keywords?: string[];
}

function buildExamSlides(doc: SchoolNotesDocument | CollegeNotesDocument): ExamSlideItem[] {
  const slides: ExamSlideItem[] = [];
  let slideNo = 1;

  if (doc.doc_type === "school_notes") {
    for (const topic of doc.topics) {
      for (const sub of topic.subtopics) {
        const qaBlock = sub.subtopic_questions
          .map((q) => `Q (${q.marks}M): ${q.question_text}\nWrite in Exam: ${q.answer_text}`)
          .join("\n\n");
        slides.push({
          slideNo: slideNo++,
          tag: topic.topic_title,
          title: sub.slide_hint_title || sub.subtopic_title,
          bullets:
            sub.core_concepts.length > 0
              ? sub.core_concepts
              : [sub.beginner_explanation],
          equationLatex: sub.formulas[0]?.latex ?? null,
          keywords: sub.exam_keywords,
          examWriteAnswer:
            qaBlock ||
            `${sub.beginner_explanation}${
              sub.core_concepts.length > 0
                ? `\n\nKey Exam Points:\n• ${sub.core_concepts.join("\n• ")}`
                : ""
            }`,
        });
      }
    }

    for (const summary of doc.summary_slides) {
      slides.push({
        slideNo: slideNo++,
        tag: "Chapter Summary",
        title: summary.slide_title,
        bullets: summary.bullet_points,
        equationLatex: summary.must_remember_formula_latex,
        examWriteAnswer: summary.bullet_points.map((b, i) => `${i + 1}. ${b}`).join("\n"),
      });
    }

    for (const mq of doc.mixed_practice_questions) {
      slides.push({
        slideNo: slideNo++,
        tag: `Direct Exam Answer · ${mq.marks} Marks`,
        title: `Q${mq.q_no}. ${mq.question_text}`,
        bullets: mq.marking_points.length > 0 ? mq.marking_points : [mq.model_answer],
        examWriteAnswer: mq.model_answer,
      });
    }
    return slides;
  }

  // College notes: merge rich ppt_slides + university exam writing answers
  for (const topic of doc.topics) {
    if (topic.ppt_slides.length > 0) {
      for (const ps of topic.ppt_slides) {
        slides.push({
          slideNo: slideNo++,
          tag: `${topic.topic_id} · ${topic.topic_title}`,
          title: ps.slide_title,
          bullets: ps.bullets,
          equationLatex: ps.featured_equation_latex,
          examWriteAnswer: `Definition to write: ${topic.textbook_definition}\n\nExam Presentation Tip: ${topic.exam_writing_tip}`,
        });
      }
    } else {
      slides.push({
        slideNo: slideNo++,
        tag: topic.topic_id,
        title: topic.topic_title,
        bullets: topic.detailed_theory_sections.flatMap((s) => s.key_points).slice(0, 5),
        equationLatex: topic.derivations[0]?.final_result_latex ?? null,
        examWriteAnswer: `${topic.textbook_definition}\n\nExam Writing Tip: ${topic.exam_writing_tip}`,
      });
    }
  }

  for (const uq of doc.possible_university_exam_questions) {
    slides.push({
      slideNo: slideNo++,
      tag: `University Exam Answer · ${uq.marks}M`,
      title: `Q${uq.question_number}. ${uq.question_text_latex}`,
      bullets: uq.answer_structure_hints,
      examWriteAnswer: `Topic: ${uq.topic_covered} (${uq.expected_length_pages})\nWrite step-by-step:\n${uq.answer_structure_hints
        .map((h, i) => `${i + 1}. ${h}`)
        .join("\n")}`,
    });
  }

  return slides;
}

export function PptSlidesReader({
  doc,
  pptxUrl,
}: {
  doc: SchoolNotesDocument | CollegeNotesDocument;
  pptxUrl?: string | null;
}) {
  const slides = buildExamSlides(doc);
  const [activeIndex, setActiveIndex] = useState(0);
  const safeIndex = Math.min(activeIndex, Math.max(slides.length - 1, 0));
  const current = slides[safeIndex];

  if (!current) return null;

  return (
    <div className="space-y-4">
      {/* Header Bar with Slide Count & Direct PPTX Download */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-indigo-200 bg-indigo-50/75 px-4 py-3">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-indigo-600 text-white">
            <Presentation className="h-4 w-4" />
          </div>
          <div>
            <div className="text-xs font-extrabold text-indigo-950">
              Exam-Ready PPT &amp; Direct Exam Answers ({slides.length} Slides)
            </div>
            <div className="text-[11px] font-medium text-indigo-700">
              Concise slide bullets + exact exam-writable answers for every topic
            </div>
          </div>
        </div>
        {pptxUrl && (
          <a
            href={pptxUrl}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3 py-1.5 text-xs font-bold text-white shadow-xs transition hover:bg-indigo-700"
          >
            <Download className="h-3.5 w-3.5" />
            Download .PPTX
          </a>
        )}
      </div>

      {/* Active 16:9 Slide Card */}
      <div className="overflow-hidden rounded-2xl border border-violet-200 bg-gradient-to-br from-white via-violet-50/35 to-sky-50/45 shadow-sm">
        <div className="flex items-center justify-between border-b border-violet-100 bg-white/80 px-4 py-2.5">
          <span className="rounded-full bg-violet-100 px-2.5 py-0.5 text-[10px] font-extrabold text-violet-800">
            Slide {current.slideNo} / {slides.length} · {current.tag}
          </span>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              disabled={safeIndex <= 0}
              onClick={() => setActiveIndex((i) => Math.max(0, i - 1))}
              className="rounded-lg border border-slate-200 bg-white p-1 text-slate-600 transition hover:bg-slate-50 disabled:opacity-40"
              aria-label="Previous slide"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            <button
              type="button"
              disabled={safeIndex >= slides.length - 1}
              onClick={() => setActiveIndex((i) => Math.min(slides.length - 1, i + 1))}
              className="rounded-lg border border-slate-200 bg-white p-1 text-slate-600 transition hover:bg-slate-50 disabled:opacity-40"
              aria-label="Next slide"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>

        <div className="space-y-4 p-5">
          <h3 className="text-lg font-extrabold tracking-tight text-slate-900">
            <MathText text={current.title} />
          </h3>

          {current.bullets.length > 0 && (
            <ul className="space-y-2 rounded-xl border border-slate-200/80 bg-white/90 p-3.5 text-sm text-slate-800">
              {current.bullets.map((bullet, bi) => (
                <li key={bi} className="flex items-start gap-2">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-violet-600" />
                  <span>
                    <MathText text={bullet} />
                  </span>
                </li>
              ))}
            </ul>
          )}

          {current.equationLatex && (
            <div className="rounded-xl border border-amber-200 bg-amber-50/80 px-3.5 py-2 text-slate-900">
              <div className="mb-0.5 text-[10px] font-extrabold tracking-wide text-amber-800 uppercase">
                Formula / Key Flow
              </div>
              <MathText text={current.equationLatex} display />
            </div>
          )}

          {current.keywords && current.keywords.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5">
              {current.keywords.map((kw, ki) => (
                <span
                  key={ki}
                  className="rounded-full bg-indigo-100 px-2.5 py-0.5 text-[11px] font-bold text-indigo-800"
                >
                  {kw}
                </span>
              ))}
            </div>
          )}

          {/* Direct Exam-Writable Answer Section */}
          <div className="rounded-xl border border-emerald-200 bg-emerald-50/80 p-3.5">
            <div className="mb-1 flex items-center gap-1.5 text-xs font-extrabold text-emerald-900">
              <Sparkles className="h-3.5 w-3.5 text-emerald-600" />
              Direct Answer to Write in Exam
            </div>
            <div className="whitespace-pre-line text-xs leading-relaxed text-emerald-950">
              <MathText text={current.examWriteAnswer} />
            </div>
          </div>
        </div>
      </div>

      {/* Compact Slide Strip Navigator */}
      <div className="flex gap-1.5 overflow-x-auto pb-1">
        {slides.map((s, idx) => (
          <button
            key={s.slideNo}
            type="button"
            onClick={() => setActiveIndex(idx)}
            className={`shrink-0 rounded-lg border px-2.5 py-1.5 text-left text-[11px] font-bold transition ${
              idx === safeIndex
                ? "border-violet-500 bg-violet-600 text-white shadow-xs"
                : "border-slate-200 bg-white/85 text-slate-700 hover:bg-violet-50"
            }`}
          >
            #{s.slideNo} {s.title.slice(0, 22)}
            {s.title.length > 22 ? "…" : ""}
          </button>
        ))}
      </div>
    </div>
  );
}

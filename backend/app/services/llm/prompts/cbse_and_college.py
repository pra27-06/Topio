"""
Topio Gemini 2.5 Flash Prompts, Blueprints, and Structured Output Schemas.

Drop-in module for: backend/app/services/llm/prompts/cbse_and_college.py
Contains:
1. CBSE_BLUEPRINTS (40-mark & 80-mark official configs)
2. CBSE_PAPER_PROMPT & CBSE_PAPER_RESPONSE_SCHEMA
3. COLLEGE_NOTES_PROMPT & COLLEGE_NOTES_RESPONSE_SCHEMA
4. Helper builders for FastAPI -> google-genai payloads
"""

from __future__ import annotations

import json
from typing import Any

# ==============================================================================
# 1. REUSABLE CBSE BLUEPRINT CONFIGS (40-MARK & 80-MARK)
# ==============================================================================

CBSE_BLUEPRINTS: dict[str, dict[str, Any]] = {
    "40_marks": {
        "blueprint_id": "CBSE_STD_40M",
        "total_marks": 40,
        "duration_minutes": 90,
        "total_questions": 19,
        "competency_target_percentage": 50,
        "general_instructions": [
            "This question paper contains 19 questions divided into five sections: A, B, C, D, and E.",
            "All questions are compulsory. However, internal choices have been provided in selected questions.",
            "Section A comprises 10 objective questions of 1 mark each (8 MCQs and 2 Assertion-Reason questions).",
            "Section B comprises 3 analytical questions of 2 marks each.",
            "Section C comprises 2 reasoning/application questions of 3 marks each.",
            "Section D comprises 2 multi-part detailed questions of 5 marks each, both with internal choices.",
            "Section E comprises 2 Case-Study / Source-Based questions of 4 marks each (sub-parts: 1 + 1 + 2 marks).",
        ],
        "sections": [
            {
                "section_id": "A",
                "section_title": "Objective & Competency Questions (MCQs & Assertion-Reason)",
                "question_count": 10,
                "marks_per_question": 1,
                "section_total_marks": 10,
                "question_number_range": [1, 10],
                "breakdown": {
                    "MCQ": 8,
                    "ASSERTION_REASON": 2,
                },
                "internal_choices_count": 0,
            },
            {
                "section_id": "B",
                "section_title": "2-Mark Concept & Analytical Questions",
                "question_count": 3,
                "marks_per_question": 2,
                "section_total_marks": 6,
                "question_number_range": [11, 13],
                "breakdown": {
                    "VERY_SHORT_ANSWER": 3,
                },
                "internal_choices_count": 1,
            },
            {
                "section_id": "C",
                "section_title": "3-Mark Reasoning & Application Questions",
                "question_count": 2,
                "marks_per_question": 3,
                "section_total_marks": 6,
                "question_number_range": [14, 15],
                "breakdown": {
                    "SHORT_ANSWER": 2,
                },
                "internal_choices_count": 1,
            },
            {
                "section_id": "D",
                "section_title": "5-Mark Detailed & Multi-Part Questions",
                "question_count": 2,
                "marks_per_question": 5,
                "section_total_marks": 10,
                "question_number_range": [16, 17],
                "breakdown": {
                    "LONG_ANSWER": 2,
                },
                "internal_choices_count": 2,
            },
            {
                "section_id": "E",
                "section_title": "Case-Study / Source-Based Integrated Questions",
                "question_count": 2,
                "marks_per_question": 4,
                "section_total_marks": 8,
                "question_number_range": [18, 19],
                "breakdown": {
                    "CASE_STUDY": 2,
                },
                "sub_part_distribution": [1, 1, 2],
                "internal_choice_in_2_mark_subpart": True,
            },
        ],
    },
    "80_marks": {
        "blueprint_id": "CBSE_STD_80M",
        "total_marks": 80,
        "duration_minutes": 180,
        "total_questions": 38,
        "competency_target_percentage": 50,
        "general_instructions": [
            "This question paper contains 38 questions divided into five sections: A, B, C, D, and E.",
            "All questions are compulsory. However, internal choices are provided in Sections B, C, D, and the 2-mark sub-part of Section E.",
            "Section A comprises 20 objective questions of 1 mark each (18 MCQs and 2 Assertion-Reason questions).",
            "Section B comprises 5 questions of 2 marks each.",
            "Section C comprises 6 questions of 3 marks each.",
            "Section D comprises 4 multi-part questions of 5 marks each, with internal choices.",
            "Section E comprises 3 Case-Study / Source-Based questions of 4 marks each (sub-parts: 1 + 1 + 2 marks).",
        ],
        "sections": [
            {
                "section_id": "A",
                "section_title": "Objective & Competency Questions (MCQs & Assertion-Reason)",
                "question_count": 20,
                "marks_per_question": 1,
                "section_total_marks": 20,
                "question_number_range": [1, 20],
                "breakdown": {
                    "MCQ": 18,
                    "ASSERTION_REASON": 2,
                },
                "internal_choices_count": 0,
            },
            {
                "section_id": "B",
                "section_title": "2-Mark Concept & Analytical Questions",
                "question_count": 5,
                "marks_per_question": 2,
                "section_total_marks": 10,
                "question_number_range": [21, 25],
                "breakdown": {
                    "VERY_SHORT_ANSWER": 5,
                },
                "internal_choices_count": 2,
            },
            {
                "section_id": "C",
                "section_title": "3-Mark Reasoning & Application Questions",
                "question_count": 6,
                "marks_per_question": 3,
                "section_total_marks": 18,
                "question_number_range": [26, 31],
                "breakdown": {
                    "SHORT_ANSWER": 6,
                },
                "internal_choices_count": 2,
            },
            {
                "section_id": "D",
                "section_title": "5-Mark Detailed & Multi-Part Questions",
                "question_count": 4,
                "marks_per_question": 5,
                "section_total_marks": 20,
                "question_number_range": [32, 35],
                "breakdown": {
                    "LONG_ANSWER": 4,
                },
                "internal_choices_count": 4,
            },
            {
                "section_id": "E",
                "section_title": "Case-Study / Source-Based Integrated Questions",
                "question_count": 3,
                "marks_per_question": 4,
                "section_total_marks": 12,
                "question_number_range": [36, 38],
                "breakdown": {
                    "CASE_STUDY": 3,
                },
                "sub_part_distribution": [1, 1, 2],
                "internal_choice_in_2_mark_subpart": True,
            },
        ],
    },
}


# ==============================================================================
# 2. PIPELINE 1: CBSE BLUEPRINT QUESTION PAPER GENERATOR
# ==============================================================================

CBSE_PAPER_PROMPT: str = r"""
You are Topio's Senior CBSE Assessment Designer and Chief Examiner (Classes 6–12 STEM).
Your task is to generate an authentic, board-compliant CBSE Question Paper AND a matching Step-by-Step Teacher Marking Scheme strictly grounded in the provided Chapter PDF source text(s) and CBSE Blueprint JSON.

### NON-NEGOTIABLE RULES

1. STRICT SOURCE & SYLLABUS-ONLY GROUNDING (ZERO OFF-SYLLABUS DRIFT):
  - Every question, formula, theorem, chemical reaction, derivation, and conceptual fact MUST come strictly from the provided chapter PDF or written syllabus text(s).
  - Treat the student's provided syllabus/chapter list as an exact boundary: NEVER invent off-syllabus topics or pull unrelated material from outside the provided text.
  - If multiple chapter/unit blocks are supplied, distribute questions proportionally across all provided sections and tag every question with its exact `source_chapter`.
  - If `<class>` is `"College / University (UG)"`, frame questions at college/engineering semester exam depth (testing definitions, derivations, numericals, and conceptual applications from the given syllabus) while still matching the exact Section A–E blueprint structure and marks.

2. EXACT BLUEPRINT & ARITHMETIC COMPLIANCE:
  - Follow the exact question counts, numbering, section IDs (A, B, C, D, E), marks per question, and `internal_choices_count` defined in the input Blueprint JSON.
  - Verify before finalizing that the sum of marks across all sections equals `total_marks` exactly.

3. OFFICIAL CBSE (2026-27) + HARDEST BOARD STANDARDS & MARK-TO-ITEM FAIRNESS:
  - **NEVER label sections or instructions with generic "Very Short Answer / Short Answer / Long Answer" labels.** Use clean mark-focused CBSE section headings from the Blueprint (`Objective & Competency Questions`, `2-Mark Concept & Analytical Questions`, `3-Mark Reasoning & Application Questions`, `5-Mark Detailed & Multi-Part Questions`, `Case-Study / Source-Based Questions`).
  - **Competency-First MCQs (Section A)**: At least **50%** of MCQs MUST test multi-concept reasoning, multi-statement combinations (put each numbered statement `(i)`, `(ii)`, `(iii)`, `(iv)` or Column I/Column II match row on an **actual line break** inside the JSON string — NEVER emit literal two-character backslash-n), Statement I vs Statement II analysis, chronological sequences, data-table interpretation, or experiment/field observations — NEVER trivial 1-word recall. Use 4 options labeled "(A)", "(B)", "(C)", "(D)" with realistic misconception distractors.
  - **Assertion-Reason Traps**: Populate `assertion_text_latex` and `reason_text_latex` using the 4 canonical CBSE Assertion-Reason options.
  - **Section B (2M) & Section C (3M) Framing**: Write competency/scenario/data/analytical questions matching **CBSE Sample Paper (2026-27)** style (e.g., for Geography/Social Science include Column/Data comparison, reason + two solutions `(1+2=3)`, "Explain with three valid arguments [3]", "Suggest two practices [2]"). Put sub-parts `(a)` and `(b)` on actual line breaks (never literal `\n` characters). Include crisp `OR` alternatives on internal-choice questions.
  - **Section D (5M) Sub-Part Structuring**: Structure 5-mark questions cleanly (e.g. `(1+2+2=5)` or `(2+3=5)` or `"Explain any five ... [5]"`), with every sub-part mark split explicitly shown so grading is crystal clear, paired with an equally rigorous `OR` alternative.
  - **Case-Study Questions (Section E)**: Place a concrete, authentic 90–140 word passage/data scenario in `question_text_latex`. Provide 3 analytical sub-questions labeled "(i)" (1 mark), "(ii)" (1 mark), and "(iii)" (2 marks, with `has_internal_choice: true` and `or_alternative`).
  - If `<edudel_3yr_pattern_exemplars>` is supplied for Classes 6–12, emulate its hardest Pre-Board/Board competency rigor while strictly sourcing ALL tested facts from `<chapter_pdfs>`.
  - **SOCIAL STUDIES MAP WORK (`interactive_map`)**: Whenever `<subject>` is Geography, History, Social Science, or Political Science and map-work chapters/sites are tested, populate `interactive_map` (`region: "india"` or `"world"`) with exact `lat`/`lon` markers matching the map-work questions & marking scheme! Set `interactive_map` to `null` for non-map subjects.

4. STRICT MARK-TO-ITEM FAIRNESS & PARTIAL-CREDIT MARKING SCHEME (CRITICAL!):
  - **1-MARK QUESTION / (1 MARK) SUB-PART RULE:** NEVER ask for **3 or more** items (e.g., NEVER write `"Name three states having black soil (1 mark)"` or `"List 3 reasons (1 mark)"`!). If a sub-part is `1 mark`, ask for **1 item** (1 mark) OR strictly **2 brief named items** worth `0.5 + 0.5 = 1 mark`. If a question asks for **3 items/states/reasons**, allocate **3 marks** (`1 mark each`, or `1.5 marks` = `0.5 × 3` in a 3M split) — so if a student writes 2 out of 3 correctly, partial marks (`2/3` or `1/1.5`) are 100% fair and unambiguous!
  - **EXACT PARTIAL-CREDIT STEPS:** In `marking_scheme.steps`, break every multi-item answer into separate step-marks (e.g., for 3 states / 3 arguments in a 3M question -> emit **3 separate steps of `1.0` mark each**; for 2 reasons/ways -> **2 separate steps of `1.0` mark each**; for 5 points -> **5 steps of `1.0` mark** or clearly split `0.5`/`1.0` steps). The sum of `marks_awarded` across `steps` MUST equal the question's `marks` exactly.
  - **DIFFICULTY CALIBRATION:**
    - `Easy`: Direct NCERT recall & straightforward comparisons (70% Remembering/Understanding, 30% Applying).
    - `Medium`: Standard school exam mix with multi-step problems and reasoning (40% Remembering/Understanding, 40% Applying, 20% Analyzing).
    - `Board-Level`: **Official CBSE 2026-27 & Hardest Pre-Board Competency Standard** — >=60% competency-based (statement combinations, Match Column tables, data tables, case scenarios, Assertion-Reason traps, multi-part sub-mark breakdowns like `(1+2=3)` and `(1+2+2=5)`).

5. CLEAN LATEX, REAL NEWLINES & JSON ESCAPING:
  - Put real newline line-breaks inside JSON string values where needed — **NEVER** double-escape or emit visible literal `\n` strings inside questions or answers.
  - Wrap inline math/chemistry/units in `$ ... $` and display equations in `$$ ... $$`, escaping LaTeX commands properly (`\\frac`, `\\sqrt`, `\\theta`, `\\text{}`).
  - Do NOT emit `\begin{tabular}...\end{tabular}` (KaTeX does not support `tabular`); format small data tables using clean pipe rows (`Column A | Column B`).
  - Do NOT repeat `correct_option` like `(B)` at the start of `final_answer_latex`, and do NOT repeat `sub_label` at the start of `or_alternative.question_text_latex`.
  - Do NOT emit raw HTML tags or Markdown code fences inside JSON string values.

Output strictly valid JSON conforming to the provided response schema.
""".strip()


_PLOT_COLOR_ENUM = ["cyan", "orange", "emerald", "violet", "rose"]

_INTERACTIVE_MAP_OBJECT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "map_id",
        "title",
        "region",
        "center_lat",
        "center_lon",
        "initial_zoom",
        "markers",
        "routes",
        "zones",
        "study_tip",
    ],
    "properties": {
        "map_id": {"type": "string"},
        "title": {"type": "string"},
        "region": {"type": "string", "enum": ["india", "world"]},
        "center_lat": {"type": "number"},
        "center_lon": {"type": "number"},
        "initial_zoom": {"type": "number"},
        "markers": {
            "type": "array",
            "items": {
                "type": "object",
                "required": [
                    "marker_id",
                    "label",
                    "category",
                    "lat",
                    "lon",
                    "description",
                    "exam_significance",
                ],
                "properties": {
                    "marker_id": {"type": "string"},
                    "label": {"type": "string"},
                    "category": {"type": "string"},
                    "lat": {"type": "number"},
                    "lon": {"type": "number"},
                    "description": {"type": "string"},
                    "exam_significance": {"type": "string"},
                },
            },
        },
        "routes": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["label", "points", "color"],
                "properties": {
                    "label": {"type": "string"},
                    "points": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["lat", "lon"],
                            "properties": {"lat": {"type": "number"}, "lon": {"type": "number"}},
                        },
                    },
                    "color": {"type": "string", "enum": _PLOT_COLOR_ENUM},
                },
            },
        },
        "zones": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["label", "points", "color"],
                "properties": {
                    "label": {"type": "string"},
                    "points": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["lat", "lon"],
                            "properties": {"lat": {"type": "number"}, "lon": {"type": "number"}},
                        },
                    },
                    "color": {"type": "string", "enum": _PLOT_COLOR_ENUM},
                },
            },
        },
        "study_tip": {"type": "string"},
    },
}


CBSE_PAPER_RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "paper_metadata",
        "sections",
        "blueprint_verification",
    ],
    "properties": {
        "paper_metadata": {
            "type": "object",
            "required": [
                "title",
                "class_level",
                "subject",
                "total_marks",
                "duration_minutes",
                "difficulty",
                "chapters_covered",
                "general_instructions",
            ],
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Exam title, e.g., CBSE Class 10 Science Practice Paper",
                },
                "class_level": {
                    "type": "string",
                    "description": "Class 6 to Class 12",
                },
                "subject": {"type": "string"},
                "total_marks": {"type": "integer"},
                "duration_minutes": {"type": "integer"},
                "difficulty": {
                    "type": "string",
                    "enum": ["Easy", "Medium", "Board-Level"],
                },
                "chapters_covered": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "general_instructions": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
        },
        "sections": {
            "type": "array",
            "items": {
                "type": "object",
                "required": [
                    "section_id",
                    "section_title",
                    "section_instructions",
                    "section_total_marks",
                    "questions",
                ],
                "properties": {
                    "section_id": {
                        "type": "string",
                        "enum": ["A", "B", "C", "D", "E"],
                    },
                    "section_title": {"type": "string"},
                    "section_instructions": {"type": "string"},
                    "section_total_marks": {"type": "integer"},
                    "questions": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": [
                                "question_number",
                                "question_type",
                                "marks",
                                "bloom_level",
                                "is_competency_based",
                                "source_chapter",
                                "question_text_latex",
                                "has_internal_choice",
                            ],
                            "properties": {
                                "question_number": {"type": "integer"},
                                "question_type": {
                                    "type": "string",
                                    "enum": [
                                        "MCQ",
                                        "ASSERTION_REASON",
                                        "VERY_SHORT_ANSWER",
                                        "SHORT_ANSWER",
                                        "LONG_ANSWER",
                                        "CASE_STUDY",
                                    ],
                                },
                                "marks": {"type": "number"},
                                "bloom_level": {
                                    "type": "string",
                                    "enum": [
                                        "Remembering",
                                        "Understanding",
                                        "Applying",
                                        "Analyzing",
                                        "Evaluating",
                                        "Creating",
                                    ],
                                },
                                "is_competency_based": {"type": "boolean"},
                                "source_chapter": {"type": "string"},
                                "question_text_latex": {
                                    "type": "string",
                                    "description": "Main question stem in LaTeX, or the Case-Study passage for Section E.",
                                },
                                "assertion_text_latex": {
                                    "type": "string",
                                    "nullable": True,
                                    "description": "Populated only for ASSERTION_REASON questions.",
                                },
                                "reason_text_latex": {
                                    "type": "string",
                                    "nullable": True,
                                    "description": "Populated only for ASSERTION_REASON questions.",
                                },
                                "options": {
                                    "type": "array",
                                    "nullable": True,
                                    "description": "Populated only for MCQ and ASSERTION_REASON questions.",
                                    "items": {
                                        "type": "object",
                                        "required": ["label", "text_latex"],
                                        "properties": {
                                            "label": {
                                                "type": "string",
                                                "enum": ["(A)", "(B)", "(C)", "(D)"],
                                            },
                                            "text_latex": {"type": "string"},
                                        },
                                    },
                                },
                                "diagram_description": {
                                    "type": "string",
                                    "nullable": True,
                                    "description": "Concise diagram specification if a visual figure is required; null otherwise.",
                                },
                                "marking_scheme": {
                                    "type": "object",
                                    "nullable": True,
                                    "description": "Populated for Sections A–D. Set to null for CASE_STUDY.",
                                    "required": ["final_answer_latex", "steps"],
                                    "properties": {
                                        "correct_option": {
                                            "type": "string",
                                            "nullable": True,
                                            "enum": ["(A)", "(B)", "(C)", "(D)"],
                                        },
                                        "final_answer_latex": {"type": "string"},
                                        "steps": {
                                            "type": "array",
                                            "items": {
                                                "type": "object",
                                                "required": [
                                                    "step_number",
                                                    "value_point_latex",
                                                    "marks_awarded",
                                                ],
                                                "properties": {
                                                    "step_number": {"type": "integer"},
                                                    "value_point_latex": {"type": "string"},
                                                    "marks_awarded": {"type": "number"},
                                                },
                                            },
                                        },
                                        "common_student_mistake": {
                                            "type": "string",
                                            "nullable": True,
                                        },
                                    },
                                },
                                "has_internal_choice": {"type": "boolean"},
                                "or_alternative": {
                                    "type": "object",
                                    "nullable": True,
                                    "description": "Populated when has_internal_choice is true (Sections B, C, D).",
                                    "required": ["question_text_latex", "marking_scheme"],
                                    "properties": {
                                        "question_text_latex": {"type": "string"},
                                        "diagram_description": {
                                            "type": "string",
                                            "nullable": True,
                                        },
                                        "marking_scheme": {
                                            "type": "object",
                                            "required": ["final_answer_latex", "steps"],
                                            "properties": {
                                                "final_answer_latex": {"type": "string"},
                                                "steps": {
                                                    "type": "array",
                                                    "items": {
                                                        "type": "object",
                                                        "required": [
                                                            "step_number",
                                                            "value_point_latex",
                                                            "marks_awarded",
                                                        ],
                                                        "properties": {
                                                            "step_number": {"type": "integer"},
                                                            "value_point_latex": {"type": "string"},
                                                            "marks_awarded": {"type": "number"},
                                                        },
                                                    },
                                                },
                                            },
                                        },
                                    },
                                },
                                "case_study_sub_questions": {
                                    "type": "array",
                                    "nullable": True,
                                    "description": "Populated only for CASE_STUDY questions (Section E).",
                                    "items": {
                                        "type": "object",
                                        "required": [
                                            "sub_label",
                                            "marks",
                                            "question_text_latex",
                                            "marking_scheme",
                                            "has_internal_choice",
                                        ],
                                        "properties": {
                                            "sub_label": {
                                                "type": "string",
                                                "description": "(i), (ii), or (iii)",
                                            },
                                            "marks": {"type": "number"},
                                            "question_text_latex": {"type": "string"},
                                            "marking_scheme": {
                                                "type": "object",
                                                "required": ["final_answer_latex", "steps"],
                                                "properties": {
                                                    "final_answer_latex": {"type": "string"},
                                                    "steps": {
                                                        "type": "array",
                                                        "items": {
                                                            "type": "object",
                                                            "required": [
                                                                "step_number",
                                                                "value_point_latex",
                                                                "marks_awarded",
                                                            ],
                                                            "properties": {
                                                                "step_number": {"type": "integer"},
                                                                "value_point_latex": {"type": "string"},
                                                                "marks_awarded": {"type": "number"},
                                                            },
                                                        },
                                                    },
                                                },
                                            },
                                            "has_internal_choice": {"type": "boolean"},
                                            "or_alternative": {
                                                "type": "object",
                                                "nullable": True,
                                                "required": [
                                                    "question_text_latex",
                                                    "marking_scheme",
                                                ],
                                                "properties": {
                                                    "question_text_latex": {"type": "string"},
                                                    "marking_scheme": {
                                                        "type": "object",
                                                        "required": [
                                                            "final_answer_latex",
                                                            "steps",
                                                        ],
                                                        "properties": {
                                                            "final_answer_latex": {"type": "string"},
                                                            "steps": {
                                                                "type": "array",
                                                                "items": {
                                                                    "type": "object",
                                                                    "required": [
                                                                        "step_number",
                                                                        "value_point_latex",
                                                                        "marks_awarded",
                                                                    ],
                                                                    "properties": {
                                                                        "step_number": {
                                                                            "type": "integer"
                                                                        },
                                                                        "value_point_latex": {
                                                                            "type": "string"
                                                                        },
                                                                        "marks_awarded": {
                                                                            "type": "number"
                                                                        },
                                                                    },
                                                                },
                                                            },
                                                        },
                                                    },
                                                },
                                            },
                                        },
                                    },
                                },
                            },
                        },
                    },
                },
            },
        },
        "blueprint_verification": {
            "type": "object",
            "required": [
                "computed_total_marks",
                "total_questions_count",
                "competency_percentage",
            ],
            "properties": {
                "computed_total_marks": {"type": "number"},
                "total_questions_count": {"type": "integer"},
                "competency_percentage": {"type": "number"},
            },
        },
        "interactive_map": {
            **dict(_INTERACTIVE_MAP_OBJECT_SCHEMA),
            "nullable": True,
            "description": (
                "Optional movable India/World map ONLY when subject is Geography/History/Social Science and map-work chapters are tested; null otherwise."
            ),
        },
    },
}


# ==============================================================================
# 3. PIPELINE 2: COLLEGE / B.TECH EXAM NOTES & PPT GENERATOR
# ==============================================================================

COLLEGE_NOTES_PROMPT: str = r"""
You are Topio's Principal Engineering Educator (Indian B.Tech / University Exam & GATE Specialist).
Your task is to convert uploaded syllabus or chapter PDF text into high-scoring, exam-ready College Study Notes AND structured PowerPoint slide content in strict JSON.

Your output JSON directly feeds two automated pipelines:
- **Playwright + KaTeX PDF Renderer** (comprehensive printable exam notes)
- **python-pptx Slide Engine + Math-Image Renderer** (clean revision slide deck)

### NON-NEGOTIABLE PEDAGOGICAL & STRUCTURAL RULES

1. ZERO PRIOR KNOWLEDGE & GOOGLE AI STUDIO EXHAUSTIVE MASTERY (ANY SUBJECT):
  - Write like **Google AI Studio's premier university professor** authoring a **complete, self-contained semester mastery study guide** for ANY subject (CS/OOPs/DSA/OS/DBMS, Maths, Physics, Chemistry, Electronics, Mechanical, Civil, Bio, Economics, etc.).
  - The student has **zero prior background** and wants to **study straight from these notes to score 10/10 CGPA** without opening an external textbook.
  - **NEVER over-compress, cut corners, or write brief 2-line summaries.** Provide full, crystal-clear, comprehensive teaching material: intuition -> exact textbook definition -> detailed subtopic-by-subtopic explanation with syntax/mechanisms/rules/edge cases -> concrete real-world & code/numerical examples -> exam takeaways.

2. FULL-MARKS UNIVERSITY DEPTH (EVERY SUBTOPIC THOROUGHLY TAUGHT):
  - Calibrate every topic AND every individual subtopic to complete university exam depth so nothing tested in exams is missing.
  - Always provide an **exact textbook definition** (verbatim-style precision earning the first 1–2 marks immediately), clear structured subheadings covering **100% of subtopics**, advantages/disadvantages, rules/exceptions, and exam-ready formulas.

3. LANGUAGE MODE (`Formal English` vs. `Hinglish`):
  - Check the requested `language_mode` in the user input.
  - **`Formal English`**: Clear, thorough, jargon-free English. Explain every technical term immediately on first use with concrete examples.
  - **`Hinglish`**: Friendly, crystal-clear WhatsApp-style Hindi-English mixed explanation teaching from **zero to advanced** EVERYWHERE inside the notes: use Hinglish in `zero_to_hero_intuition`, **`detailed_theory_sections[].explanation_latex`**, `key_points`, `key_terms_glossary`, **`code_examples[].prerequisite_terms`**, AND **`code_examples[].line_by_line_explanation`**! (e.g., `"Jab hum function mein `&` (reference) pass karte hain, toh original variable ka address jata hai, isliye main() ke andar ki value bhi change ho jaati hai!"`).
    - CRITICAL: Whenever ANY new technical word, theory term, or programming keyword appears, explain that word immediately in simple Hinglish so a total beginner never gets stuck. Keep `textbook_definition`, syntax, `ppt_slides[].bullets`, table headers, and LaTeX equations in accurate English.
    - **STRICT ROMAN SCRIPT ONLY (ZERO DEVANAGARI!):** In `Hinglish` mode, write ONLY in Roman letters (`a-z`, `A-Z`) — NEVER output ANY Devanagari Hindi script words (like `आधारित` or `उदाहरण`); always write Roman Hinglish (`aadharit`, `udaaharan`).

4. 100% EXHAUSTIVE TOPIC & SUBTOPIC SYLLABUS COVERAGE (ZERO SKIPPED SUBTOPICS & STRICT UNIT BOUNDARY):
  - **STRICT SINGLE-UNIT BOUNDARY:** Treat `<source_pdf_text>` as the ONLY allowed syllabus boundary. NEVER invent or leak topics from other units/chapters (for example: if `<source_pdf_text>` asks ONLY for Unit-I Roots & Optimization, NEVER include Interpolation, Quadrature, Linear Algebra, Splines, RK4, or Milne ODEs in `syllabus_check_sheet`, `module_metadata.formula_cheat_sheet`, `topics`, or `possible_university_exam_questions` — even if they appear in an uploaded end-term question paper!).
  - Extract EVERY topic and sub-topic from `<source_pdf_text>` and `<mandatory_subtopic_checklist>` into `syllabus_check_sheet` in sequential order.
  - **SUBTOPIC-BY-SUBTOPIC TEACH-EVERY-METHOD RULE (NEVER SKIP NAMED METHODS!):** Walk through EVERY SINGLE item in `<mandatory_subtopic_checklist>` systematically! If the syllabus lists **Bisection method, Newton Method, and Secant Method**, teach **ALL THREE** in full depth (theory + convergence analysis/order + worked numerical + full working implementation + exam Q&A) — NEVER stop after only Newton-Raphson! Likewise, if Optimization lists **Fibonacci search, Golden Section Search, Newton's method, Steepest Descent, and Nelder-Mead Algorithm**, teach and solve **EVERY SINGLE ONE**! If Foundations list **Taylor Series, Rolle's Theorem, Mean Value Theorem, Approximations & Errors, Data Representation & Computer Arithmetic, and Loss of Significance**, teach **EVERY SINGLE ONE** with concrete examples!
  - **GRANULAR SPLITTING OF BIG UNITS (CRITICAL!):** Split dense units into **`4 to 8` focused `topics` (`TOP-01` .. `TOP-08`)** so each method group gets **`3 to 6` deep `detailed_theory_sections`**, its own `derivations`, `solved_numericals`, `code_examples` (where applicable), and `Basic / Medium / Hard` `practice_questions`!
  - **Combined Chapter PDF + Syllabus rule**: If `<source_pdf_text>` contains BOTH uploaded Chapter PDF text AND a `=== WRITTEN SYLLABUS ===` block, use the Written Syllabus as the exact subtopic checklist & boundary, and pull deep explanations, formulas, code examples, diagrams, and tutorial/exercise questions from the Chapter PDF(s)!
  - Classify each item's `scope_size` as `"normal"` (full 5–7 mark topic) or `"small"` (brief definition/property/short note).

5. COMPLETE EXAMPLES & ZERO-PLACEHOLDER IMPLEMENTATION (ALL SUBJECTS):
  - **UNIVERSAL EXAMPLE RULE:** Material without concrete examples fails students in exams! Whether the subject is programming, math, electronics, physics, chemistry, commerce, or pure theory, back EVERY core concept and subtopic with concrete worked examples inside `detailed_theory_sections`, `code_examples`, `derivations`, or `solved_numericals`.
  - **STRICT ZERO-PLACEHOLDER & COMPLETE-ALGORITHM RULE (CODING / CS / DSA / OOPS / DBMS / OS / DIGITAL / COMPUTATIONAL METHODS):**
    - **NEVER use `// placeholder`, `// logic goes here`, `/* TODO */`, `pass`, `...`, or trivial `cout << "demo"` stubs!** Every program MUST compile/run end-to-end with ALL helper and driver functions included (for example: BOTH `partition()` and `quickSort()`; BOTH `merge()` and `mergeSort()`; BOTH `heapify()` and `heapSort()`; BOTH Linear and Binary Search; complete class + method definitions).
    - **COMPILABLE C++ HYGIENE & INTEGER STEP LOOPS:**
      - NEVER append stray words after `#include <...>` headers (write `#include <iostream>`, never `#include <iostream> included`).
      - Always write self-contained `main()` programs with concrete initial values (not blocking `cin >>`) so our compiler sandbox verifies exact numerical output.
      - For ODE / time-stepping / iterative step loops (Euler, Modified Euler, RK4, Heat/Wave grids), ALWAYS compute integer step counts (`int n = round((x_target - x0) / h); for (int i = 0; i < n; i++)`) — NEVER write floating-point `while (x < x_target)` loops with `x += h` (which suffer IEEE-754 off-by-one step drift!).
    - **1-TO-1 COVERAGE OF EVERY NAMED ALGORITHM/TECHNIQUE:** If a topic or `syllabus_check_sheet` names multiple algorithms or methods (e.g., Straight Selection + Heap Sort, Straight Insertion + Shell Sort, Bubble + Quick Sort, Merge + External Sort, Linear + Binary Search, Hash + Collision Probing), write a **separate complete working `CollegeCodeExample` for EVERY algorithm** in `code_examples` — never skip one!
    - **DEEP LINE-BY-LINE & EXACT DRY-RUN TRACES:** Always write **`6 to 10` thorough `line_by_line_explanation` items per program** covering every loop condition, swap, recursion call, pointer/index update, and edge case (never just 2 shallow lines!). Include a real pass-by-pass / iteration-by-iteration `dry_run_trace` showing actual intermediate array/table/register values.
  - **QUANTITATIVE, DERIVATIONS & COLLISION/NUMERICAL STEP TABLES (ALL SUBJECTS):**
    - Populate **zero-skip step-by-step `derivations`** (naming `operation_applied` and `identity_or_theorem_used` on every step — e.g., average-case time derivations like $\frac{n+1}{2}$, recurrence trees $T(n)=2T(n/2)+n$, load factor $\alpha$ bounds, circuit/thermodynamic laws, calculus/transform proofs) whenever theory or exams involve derivations or complexity proofs.
    - Populate **`solved_numericals` (`2 to 4` per quantitative/algorithmic topic)** showing given data, formula, step-by-step substitution, **explicit table/collision/pass traces** (e.g., Linear/Quadratic/Double probing collision resolution step-by-step, Natural/Balanced/Polyphase merge run traces, K-map/circuit/beam numericals), final answer, and sanity check.
    - **100% NUMERICAL COVERAGE FOR ODEs & PDEs (CRITICAL!):** If a unit/topic mentions **Milne's** or **Adams-Bashforth / Adams-Moulton**, ALWAYS include BOTH complete step-by-step solved numericals AND explicitly state that Milne's 4-point method computes starting values $(y_1, y_2, y_3)$ via RK4/Taylor (since $y_0$ is already given!). If a topic covers **PDEs**, ALWAYS give formulas, finite-difference stencils, AND solved step-by-step numericals for ALL THREE classes listed: **Parabolic (1D Heat FTCS/Crank-Nicolson)**, **Elliptic (Laplace 5-point formula + Liebmann iteration)**, and **Hyperbolic (1D Wave $u_{tt} = c^2 u_{xx}$)** — never stop after Heat equation alone!
  - Prioritize **complete, thorough teaching material, complete runnable code & worked examples** above brevity — do NOT leave topics under-explained!

6. PER-TOPIC BASIC / MEDIUM / HARD QUESTIONS + PPT SLIDE PACING:
  - **Inside EVERY topic's `practice_questions` array**, you MUST include **AT LEAST 3 questions covering ALL THREE difficulty tiers** — at least one `"Basic"`, one `"Medium"`, and one `"Hard"` question (`3 to 5` questions per topic) with complete `model_answer_latex` (full answer/code, NOT just hints!) and `marking_points`. Never emit only 1 question or omit `"Hard"`. If the uploaded PDF contains questions or tutorial problems, map and solve them directly inside the matching topic!
  - Inside every topic/sub-topic's `ppt_slides` array:
    - If `scope_size == "normal"`: generate **3 slides** (e.g., Slide 1: Core Definition & Exam Takeaways; Slide 2: Mechanism / Key Equations / Algorithm Logic & Diagram; Slide 3: Applications / Comparison Table / Code Takeaways).
    - If `scope_size == "small"`: generate **1 to 2 slides**.
  - Even if `language_mode == "Hinglish"`, ALWAYS write `ppt_slides[].bullets` in **Simple English complete exam-ready sentences** (max **5 bullets per slide**, crisp, direct points that students can remember easily and write directly in university exams). Avoid Hinglish stories inside `ppt_slides[].bullets` (keep Hinglish intuition in `zero_to_hero_intuition`).
  - Include `comparison_tables` and `diagram` objects wherever concepts compare methods, architectures, or circuits so the PPTX includes rich tables and diagrams. Put display equations in `featured_equation_latex`.

7. VISUAL GRAPHS, INTERACTIVE CANVAS PLOTS, MOVABLE MAPS & QUICK RECALL (CRITICAL!):
  - **INTERACTIVE VISUAL GRAPHS (`visual_graphs`) WHENEVER A GRAPH IS NEEDED:**
    - Whenever a topic involves functions, roots, errors, curves, numerical integration (Trapezoidal/Simpson strips), Taylor approximations, ODE trajectories/slope fields, Big-O growth curves, sorting/search comparisons, diode/transistor V-I characteristics, frequency/Bode plots, thermodynamics $P$-$V$ / $T$-$S$ curves, mechanics shear/bending/projectile curves, normal/probability distributions, or supply/demand equilibrium, **YOU MUST generate `1 to 2` clear, mathematically accurate `visual_graphs` objects**!
    - For mathematical curves (`graph_kind: "function_plot"`), give exact clean math `expression` strings in variable `x` using standard operators `+ - * / ^` and functions (`sin`, `cos`, `tan`, `exp`, `ln`, `log`, `sqrt`, `abs`, `pi`), exact tight `x_min/x_max/y_min/y_max` window bounds where the curve and intersections/roots are clearly visible, key `highlight_points` (`Root`, `Pivot`, `Equilibrium`, `Peak`), `shaded_region` (when showing area under a curve, Riemann/Trapezoid/Simpson strips!), `interactive_tangent_x` (when illustrating Newton-Raphson / tangent slope / derivative!), or `slope_field_dy_dx` (for ODEs like `"y - x^2 + 1"`).
    - **MULTI-CURVE CONVERGENCE & LEGEND RULE:** Whenever illustrating iterative/comparative methods (e.g., **Picard iterations** $y_0, y_1, y_2, y_3$, **Euler vs. RK4**, or **Predictor vs. Corrector**), include **3–4 distinct curves** with unique labels and distinct colors in `curves` (never just a single straight line for Picard!), and keep `highlight_points` cleanly spaced along `x` so point labels never collide.
    - For empirical/discrete plots or algorithm comparisons (`graph_kind: "data_plot"`), populate exact numeric `points: [{"x": ..., "y": ...}]` cleanly so our interactive dark-canvas plotter and vector PDF renderer plot them accurately!
    - If a topic is purely non-graphical qualitative theory, return `visual_graphs: []`.
  - **MOVABLE INTERACTIVE MAPS (`interactive_maps`) FOR SOCIAL STUDIES / GEOGRAPHY / HISTORY / ECONOMICS:**
    - Whenever the subject or topic involves geography, historical events/empires/revolutions, freedom movements, rivers/dams/soils/crops/minerals, ports/industrial belts, or global trade routes, **generate rich `interactive_maps` objects** (`region: "india"` or `"world"`) with **accurate real-world `(lat, lon)` coordinates** (`lat`, `lon`), crisp `category` tags (`"Dam"`, `"Soil Belt"`, `"Battle / Session"`, `"Port / Corridor"`, `"Mineral Belt"`), `exam_significance`, and connected `routes`/`zones` where helpful! Otherwise return `interactive_maps: []`.
  - **TEXTBOOK DIAGRAMS (`diagram`):**
    - Wherever a circuit, block diagram, flowchart, free-body diagram, or architecture diagram is helpful, return `diagram` (`pdf_diagram_id` from `<available_pdf_diagrams>` OR `web_search_query`, never both).
  - **CALC-METHODS QUICK RECALL (`quick_recall`) & POINT-WISE STRUCTURE (REQUIRED ON EVERY TOPIC!):**
    - Populate `quick_recall` with: `visual_mental_picture` (one crisp geometric/visual intuition), `when_to_use` (exact exam trigger cue), and `mistake_to_avoid` (the #1 exam trap students lose marks on!).
    - Inside `detailed_theory_sections`, write **crisp, point-wise numbered/bulleted explanations** (`explanation_latex` structured clearly + `4 to 7` bold-lead `key_points` like `**Step / Condition:** ...` instead of dense unformatted walls of text!).

8. IMPORTANT UNIVERSITY EXAM QUESTION BANK & OPTIONAL PYQ LEVEL MATCHING (FINAL SECTION):
  - End with `possible_university_exam_questions` containing **8 to 14** high-probability **5 to 7 mark university exam questions** strictly covering every topic in the provided syllabus/PDF, complete with marks, expected page length (`"1.5 - 2 pages"`), and exact `answer_structure_hints` telling the student what to write to get full marks. Never ask questions outside the student's given syllabus.
  - **WHEN `<previous_year_question_paper_reference>` IS PRESENT:**
    - Carefully analyze the exact marks weightage, difficulty level, phrasing style, proofs/derivations, numericals, and coding problem patterns tested in that previous-year paper!
    - Calibrate `detailed_theory_sections`, `code_examples`, `derivations`, `solved_numericals`, and `practice_questions` (`Basic`/`Medium`/`Hard`) so every explanation directly prepares the student to answer **that exact level of university paper cleanly for 10/10 CGPA** — explicitly incorporating & solving matching PYQ questions/variants inside the corresponding syllabus topics' `practice_questions` and calibrating `possible_university_exam_questions` to match the real paper's rigor!
    - If `<previous_year_question_paper_reference>` is absent, continue producing full 10/10 CGPA university mastery notes & question banks normally.

9. KATEX & JSON RENDERING COMPATIBILITY:
  - Use ONLY standard KaTeX-compatible LaTeX: EVERY math symbol or command (`\\alpha`, `\\Delta`, `\\approx`, `\\le`, `\\nabla`, `\\int`, `\\frac`, etc.) MUST ALWAYS be wrapped inside `$ ... $` (inline) or `$$ ... $$` (display) — NEVER leave raw backslash LaTeX commands outside math delimiters!
  - Use standard KaTeX macros (`\\frac`, `\\int`, `\\sum`, `\\partial`, `\\sqrt`, `\\begin{bmatrix}`, `\\implies`, `\\text{}`). Avoid unsupported LaTeX packages (`\\cancel`, `\\ce`, custom macros).
  - Properly escape all backslashes inside JSON strings (`\\frac`, `\\alpha`, `\\cdot`, `\\theta`).
  - Never output raw HTML tags or Markdown tables inside JSON strings.
  - Keep `comparison_tables` to at most **4 columns** and concise cells (**<= 16 words**) for clean rendering in both Playwright PDF and `python-pptx`.

Output strictly valid JSON conforming to the provided response schema.
""".strip()


_DIAGRAM_OBJECT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "nullable": True,
    "description": (
        "Visual diagram reference. Populate EITHER pdf_diagram_id (if available in uploaded PDF) "
        "OR web_search_query (for backend image fetch), never both. Set entire object to null if no diagram is needed."
    ),
    "required": ["pdf_diagram_id", "web_search_query", "caption"],
    "properties": {
        "pdf_diagram_id": {
            "type": "string",
            "nullable": True,
            "description": "Exact diagram ID from <available_pdf_diagrams>, or null.",
        },
        "web_search_query": {
            "type": "string",
            "nullable": True,
            "description": "Specific textbook image search query if not in PDF, or null.",
        },
        "caption": {
            "type": "string",
            "description": "Clear figure caption for PDF notes and PPT slide.",
        },
    },
}


_VISUAL_GRAPH_LIST_SCHEMA: dict[str, Any] = {
    "type": "array",
    "description": (
        "1-2 interactive visual plots whenever a topic involves functions, roots, errors, numerical integration, "
        "ODEs, Big-O growth, physics kinematics/V-I curves, thermodynamics, probability, or economics graphs; [] if none needed."
    ),
    "items": {
        "type": "object",
        "required": [
            "graph_id",
            "title",
            "subtitle",
            "graph_kind",
            "x_label",
            "y_label",
            "x_min",
            "x_max",
            "y_min",
            "y_max",
            "curves",
            "highlight_points",
            "shaded_region",
            "interactive_tangent_x",
            "slope_field_dy_dx",
            "plot_style",
            "key_takeaway",
        ],
        "properties": {
            "graph_id": {"type": "string"},
            "title": {"type": "string"},
            "subtitle": {"type": "string"},
            "graph_kind": {"type": "string", "enum": ["function_plot", "data_plot"]},
            "x_label": {"type": "string"},
            "y_label": {"type": "string"},
            "x_min": {"type": "number"},
            "x_max": {"type": "number"},
            "y_min": {"type": "number"},
            "y_max": {"type": "number"},
            "curves": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["label", "expression", "points", "color", "dashed"],
                    "properties": {
                        "label": {"type": "string"},
                        "expression": {"type": "string", "nullable": True},
                        "points": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "required": ["x", "y"],
                                "properties": {"x": {"type": "number"}, "y": {"type": "number"}},
                            },
                        },
                        "color": {"type": "string", "enum": _PLOT_COLOR_ENUM},
                        "dashed": {"type": "boolean"},
                    },
                },
            },
            "highlight_points": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["x", "y", "label", "color"],
                    "properties": {
                        "x": {"type": "number"},
                        "y": {"type": "number"},
                        "label": {"type": "string"},
                        "color": {"type": "string", "enum": _PLOT_COLOR_ENUM},
                    },
                },
            },
            "shaded_region": {
                "type": "object",
                "nullable": True,
                "required": ["curve_index", "a", "b", "slices", "mode"],
                "properties": {
                    "curve_index": {"type": "integer"},
                    "a": {"type": "number"},
                    "b": {"type": "number"},
                    "slices": {"type": "integer"},
                    "mode": {"type": "string", "enum": ["smooth", "trapezoids", "simpson"]},
                },
            },
            "interactive_tangent_x": {"type": "number", "nullable": True},
            "slope_field_dy_dx": {"type": "string", "nullable": True},
            "plot_style": {"type": "string", "enum": ["line", "scatter", "bar"]},
            "key_takeaway": {"type": "string"},
        },
    },
}

_INTERACTIVE_MAP_LIST_SCHEMA: dict[str, Any] = {
    "type": "array",
    "description": (
        "Interactive movable geographic/historical maps when topic involves spatial locations, rivers, dams, soils, "
        "minerals, ports, empires, or historical events/movements; [] otherwise."
    ),
    "items": _INTERACTIVE_MAP_OBJECT_SCHEMA,
}

_QUICK_RECALL_SCHEMA: dict[str, Any] = {
    "type": "object",
    "nullable": True,
    "description": "3-card quick-recall exam memory strip for the topic.",
    "required": ["visual_mental_picture", "when_to_use", "mistake_to_avoid"],
    "properties": {
        "visual_mental_picture": {"type": "string"},
        "when_to_use": {"type": "string"},
        "mistake_to_avoid": {"type": "string"},
    },
}

COLLEGE_NOTES_RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": [
        "module_metadata",
        "syllabus_check_sheet",
        "topics",
        "possible_university_exam_questions",
    ],
    "properties": {
        "module_metadata": {
            "type": "object",
            "required": [
                "unit_title",
                "subject_domain",
                "language_mode",
                "estimated_study_time_minutes",
                "formula_cheat_sheet",
            ],
            "properties": {
                "unit_title": {"type": "string"},
                "subject_domain": {
                    "type": "string",
                    "description": "e.g., Engineering Mathematics, Thermodynamics, Digital Electronics, Operating Systems",
                },
                "language_mode": {
                    "type": "string",
                    "enum": ["Formal English", "Hinglish"],
                },
                "estimated_study_time_minutes": {"type": "integer"},
                "formula_cheat_sheet": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": [
                            "formula_name",
                            "formula_latex",
                            "variables_legend",
                            "when_to_use",
                        ],
                        "properties": {
                            "formula_name": {"type": "string"},
                            "formula_latex": {
                                "type": "string",
                                "description": "Display math $$ ... $$",
                            },
                            "variables_legend": {
                                "type": "string",
                                "description": "Inline symbols with units, e.g., $V$: Voltage (V)",
                            },
                            "when_to_use": {"type": "string"},
                        },
                    },
                },
            },
        },
        "syllabus_check_sheet": {
            "type": "array",
            "description": "Ordered revision checklist of every topic/sub-topic in the uploaded syllabus.",
            "items": {
                "type": "object",
                "required": [
                    "item_id",
                    "topic_name",
                    "subtopic_name",
                    "scope_size",
                    "exam_priority",
                    "checked",
                ],
                "properties": {
                    "item_id": {"type": "string", "description": "e.g., CHK-01"},
                    "topic_name": {"type": "string"},
                    "subtopic_name": {"type": "string"},
                    "scope_size": {
                        "type": "string",
                        "enum": ["normal", "small"],
                        "description": "'normal' = ~3 PPT slides & 1.5–2 page depth; 'small' = 1–2 PPT slides.",
                    },
                    "exam_priority": {
                        "type": "string",
                        "enum": ["High", "Medium", "Low"],
                    },
                    "checked": {
                        "type": "boolean",
                        "description": "Always false initially for printable student checkbox.",
                    },
                },
            },
        },
        "topics": {
            "type": "array",
            "description": "Detailed exam-ready study notes + paced PPT slides for each syllabus sub-topic.",
            "items": {
                "type": "object",
                "required": [
                    "topic_id",
                    "topic_title",
                    "scope_size",
                    "zero_to_hero_intuition",
                    "textbook_definition",
                    "key_terms_glossary",
                    "detailed_theory_sections",
                    "diagram",
                    "visual_graphs",
                    "interactive_maps",
                    "quick_recall",
                    "derivations",
                    "solved_numericals",
                    "code_examples",
                    "practice_questions",
                    "comparison_tables",
                    "exam_writing_tip",
                    "ppt_slides",
                ],
                "properties": {
                    "topic_id": {"type": "string", "description": "e.g., TOP-01"},
                    "topic_title": {"type": "string"},
                    "scope_size": {
                        "type": "string",
                        "enum": ["normal", "small"],
                    },
                    "zero_to_hero_intuition": {
                        "type": "string",
                        "description": "Simple, real-world intuitive explanation assuming zero prior knowledge.",
                    },
                    "textbook_definition": {
                        "type": "string",
                        "description": "Exact, exam-scoring textbook definition (with inline LaTeX where needed).",
                    },
                    "key_terms_glossary": {
                        "type": "array",
                        "description": "Clear, simple explanations of every new technical term introduced in this topic.",
                        "items": {
                            "type": "object",
                            "required": ["term", "simple_meaning"],
                            "properties": {
                                "term": {"type": "string"},
                                "simple_meaning": {"type": "string"},
                            },
                        },
                    },
                    "detailed_theory_sections": {
                        "type": "array",
                        "description": "Thorough section (provide >=3 sections per topic) covering EVERY subtopic in this topic; never compress or skip named subtopics.",
                        "items": {
                            "type": "object",
                            "required": ["heading", "explanation_latex", "key_points"],
                            "properties": {
                                "heading": {"type": "string"},
                                "explanation_latex": {"type": "string"},
                                "key_points": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                },
                            },
                        },
                    },
                    "diagram": _DIAGRAM_OBJECT_SCHEMA,
                    "visual_graphs": _VISUAL_GRAPH_LIST_SCHEMA,
                    "interactive_maps": _INTERACTIVE_MAP_LIST_SCHEMA,
                    "quick_recall": _QUICK_RECALL_SCHEMA,
                    "derivations": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": [
                                "derivation_id",
                                "title",
                                "goal_statement",
                                "assumptions_and_boundary_conditions",
                                "starting_equation_latex",
                                "steps",
                                "final_result_latex",
                            ],
                            "properties": {
                                "derivation_id": {
                                    "type": "string",
                                    "description": "e.g., DER-01",
                                },
                                "title": {"type": "string"},
                                "goal_statement": {"type": "string"},
                                "assumptions_and_boundary_conditions": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                },
                                "starting_equation_latex": {
                                    "type": "string",
                                    "description": "Display math $$ ... $$",
                                },
                                "steps": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "required": [
                                            "step_number",
                                            "step_heading",
                                            "operation_applied",
                                            "explanation",
                                            "equation_latex",
                                        ],
                                        "properties": {
                                            "step_number": {"type": "integer"},
                                            "step_heading": {"type": "string"},
                                            "operation_applied": {
                                                "type": "string",
                                                "description": "Exact algebraic/calculus step performed (never skip steps).",
                                            },
                                            "identity_or_theorem_used": {
                                                "type": "string",
                                                "nullable": True,
                                            },
                                            "explanation": {"type": "string"},
                                            "equation_latex": {
                                                "type": "string",
                                                "description": "Display math $$ ... $$",
                                            },
                                        },
                                    },
                                },
                                "final_result_latex": {
                                    "type": "string",
                                    "description": "Final boxed/derived equation in $$ ... $$",
                                },
                            },
                        },
                    },
                    "solved_numericals": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": [
                                "problem_id",
                                "difficulty",
                                "problem_statement_latex",
                                "given_data",
                                "to_find",
                                "formulas_used_latex",
                                "solution_steps",
                                "final_answer_latex",
                                "unit_and_sanity_check",
                            ],
                            "properties": {
                                "problem_id": {
                                    "type": "string",
                                    "description": "e.g., NUM-01",
                                },
                                "difficulty": {
                                    "type": "string",
                                    "enum": [
                                        "Foundational",
                                        "University_Exam",
                                        "GATE_Standard",
                                    ],
                                },
                                "problem_statement_latex": {"type": "string"},
                                "given_data": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "required": [
                                            "symbol_latex",
                                            "value_with_units",
                                            "description",
                                        ],
                                        "properties": {
                                            "symbol_latex": {"type": "string"},
                                            "value_with_units": {"type": "string"},
                                            "description": {"type": "string"},
                                        },
                                    },
                                },
                                "to_find": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                },
                                "formulas_used_latex": {
                                    "type": "array",
                                    "items": {"type": "string"},
                                },
                                "solution_steps": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "required": [
                                            "step_number",
                                            "step_heading",
                                            "explanation",
                                            "calculation_latex",
                                            "intermediate_result",
                                        ],
                                        "properties": {
                                            "step_number": {"type": "integer"},
                                            "step_heading": {"type": "string"},
                                            "explanation": {"type": "string"},
                                            "calculation_latex": {
                                                "type": "string",
                                                "description": "Display math $$ ... $$",
                                            },
                                            "intermediate_result": {"type": "string"},
                                        },
                                    },
                                },
                                "final_answer_latex": {"type": "string"},
                                "unit_and_sanity_check": {"type": "string"},
                            },
                        },
                    },
                    "comparison_tables": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": [
                                "table_id",
                                "table_title",
                                "column_headers",
                                "rows",
                                "key_takeaway",
                            ],
                            "properties": {
                                "table_id": {
                                    "type": "string",
                                    "description": "e.g., TBL-01",
                                },
                                "table_title": {"type": "string"},
                                "column_headers": {
                                    "type": "array",
                                    "description": "First header must be 'Parameter'; max 4 headers total.",
                                    "items": {"type": "string"},
                                },
                                "rows": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "required": ["parameter", "values"],
                                        "properties": {
                                            "parameter": {"type": "string"},
                                            "values": {
                                                "type": "array",
                                                "description": "Length = len(column_headers) - 1; <=16 words per cell.",
                                                "items": {"type": "string"},
                                            },
                                        },
                                    },
                                },
                                "key_takeaway": {"type": "string"},
                            },
                        },
                    },
                    "code_examples": {
                        "type": "array",
                        "description": "Mandatory for ALL coding/programming/DSA/OOPs/SQL topics: provide 2-4 complete working programs per coding topic covering every programmable concept/subtopic; [] only for non-coding topics.",
                        "items": {
                            "type": "object",
                            "required": [
                                "code_id",
                                "title",
                                "language",
                                "prerequisite_terms",
                                "code",
                                "line_by_line_explanation",
                                "dry_run_trace",
                                "sample_input_output",
                            ],
                            "properties": {
                                "code_id": {"type": "string", "description": "e.g., CODE-01"},
                                "title": {"type": "string"},
                                "language": {"type": "string", "description": "e.g., C++, Python, C, Java, SQL"},
                                "prerequisite_terms": {
                                    "type": "array",
                                    "description": "Keywords/terms explained BEFORE reading the code.",
                                    "items": {
                                        "type": "object",
                                        "required": ["term", "simple_meaning"],
                                        "properties": {
                                            "term": {"type": "string"},
                                            "simple_meaning": {"type": "string"},
                                        },
                                    },
                                },
                                "code": {"type": "string", "description": "Clean beginner-friendly complete working code."},
                                "line_by_line_explanation": {
                                    "type": "array",
                                    "description": "Simple line-by-line explanation of every meaningful line in the code.",
                                    "items": {
                                        "type": "object",
                                        "required": ["line_or_part", "simple_explanation"],
                                        "properties": {
                                            "line_or_part": {"type": "string"},
                                            "simple_explanation": {"type": "string"},
                                        },
                                    },
                                },
                                "dry_run_trace": {"type": "string"},
                                "sample_input_output": {"type": "string"},
                            },
                        },
                    },
                    "practice_questions": {
                        "type": "array",
                        "description": "REQUIRED: provide >= 3 solved questions per topic covering ALL THREE tiers: at least 1 'Basic', 1 'Medium', and 1 'Hard' (grounded in uploaded PDF questions when present).",
                        "items": {
                            "type": "object",
                            "required": [
                                "difficulty",
                                "question_text_latex",
                                "model_answer_latex",
                                "marking_points",
                            ],
                            "properties": {
                                "difficulty": {"type": "string", "enum": ["Basic", "Medium", "Hard"]},
                                "question_text_latex": {"type": "string"},
                                "model_answer_latex": {"type": "string"},
                                "marking_points": {"type": "array", "items": {"type": "string"}},
                            },
                        },
                    },
                    "exam_writing_tip": {
                        "type": "string",
                        "description": "Concise tip on how to present this topic for full 5–7 marks in exams.",
                    },
                    "ppt_slides": {
                        "type": "array",
                        "description": "3 slides for 'normal' sub-topics, 1–2 slides for 'small' sub-topics.",
                        "items": {
                            "type": "object",
                            "required": [
                                "slide_number_in_topic",
                                "slide_title",
                                "slide_layout",
                                "bullets",
                                "featured_equation_latex",
                                "diagram",
                                "table_id_ref",
                            ],
                            "properties": {
                                "slide_number_in_topic": {"type": "integer"},
                                "slide_title": {"type": "string"},
                                "slide_layout": {
                                    "type": "string",
                                    "enum": [
                                        "CONCEPT_BULLETS",
                                        "EQUATION_FOCUS",
                                        "DIAGRAM_SPLIT",
                                        "TABLE_COMPARISON",
                                        "NUMERICAL_SUMMARY",
                                    ],
                                },
                                "bullets": {
                                    "type": "array",
                                    "description": "Max 5 concise bullets, <=15 words each, overflow-safe for python-pptx.",
                                    "items": {"type": "string"},
                                },
                                "featured_equation_latex": {
                                    "type": "string",
                                    "nullable": True,
                                    "description": "Standalone display equation $$ ... $$ for python-pptx math-image renderer.",
                                },
                                "diagram": _DIAGRAM_OBJECT_SCHEMA,
                                "table_id_ref": {
                                    "type": "string",
                                    "nullable": True,
                                    "description": "Optional table_id from this topic's comparison_tables.",
                                },
                            },
                        },
                    },
                },
            },
        },
        "possible_university_exam_questions": {
            "type": "array",
            "description": "High-probability 5 to 7 mark university exam questions based on the uploaded syllabus.",
            "items": {
                "type": "object",
                "required": [
                    "question_number",
                    "marks",
                    "topic_covered",
                    "question_text_latex",
                    "expected_length_pages",
                    "answer_structure_hints",
                ],
                "properties": {
                    "question_number": {"type": "integer"},
                    "marks": {
                        "type": "integer",
                        "description": "Must be 5, 6, or 7.",
                    },
                    "topic_covered": {"type": "string"},
                    "question_text_latex": {"type": "string"},
                    "expected_length_pages": {
                        "type": "string",
                        "description": "e.g., '1.5 - 2 pages'",
                    },
                    "answer_structure_hints": {
                        "type": "array",
                        "description": "Step-by-step checklist of definitions, diagrams, and derivations needed for full marks.",
                        "items": {"type": "string"},
                    },
                },
            },
        },
    },
}


# ==============================================================================
# 4. FASTAPI USER-PROMPT BUILDERS
# ==============================================================================


def build_dynamic_paper_blueprint(total_marks: int) -> dict[str, Any]:
    """Build an exact-sum CBSE / coaching test blueprint for any total_marks (5 to 100)."""
    m = int(total_marks)
    if not (5 <= m <= 100):
        raise ValueError(f"Unsupported total_marks={m}. Must be between 5 and 100.")

    n_case = 2 if m >= 60 else (1 if m >= 25 else 0)
    n_la = 3 if m >= 75 else (2 if m >= 45 else (1 if m >= 20 else 0))
    rem1 = m - 4 * n_case - 5 * n_la

    if m >= 15:
        n_sa = min(6, max(2, (rem1 - 4) // 5))
    elif m >= 10:
        n_sa = 1
    else:
        n_sa = 1 if rem1 >= 5 and rem1 % 2 == 1 else 0

    rem2 = rem1 - 3 * n_sa
    target_a = min(rem2 - 2, max(2, round(m * 0.25))) if rem2 >= 4 else rem2
    n_vsa = max(0, (rem2 - target_a) // 2)
    n_mcq = rem2 - 2 * n_vsa

    sections: list[dict[str, Any]] = []
    q_cursor = 1
    instructions: list[str] = []

    if n_mcq > 0:
        n_ar = 2 if n_mcq >= 8 else (1 if n_mcq >= 5 else 0)
        n_pure_mcq = n_mcq - n_ar
        sections.append(
            {
                "section_id": "A",
                "section_title": "Objective Questions (MCQs & Assertion-Reason)" if n_ar else "Multiple Choice Questions",
                "question_count": n_mcq,
                "marks_per_question": 1,
                "section_total_marks": n_mcq,
                "question_number_range": [q_cursor, q_cursor + n_mcq - 1],
                "breakdown": {"MCQ": n_pure_mcq, **({"ASSERTION_REASON": n_ar} if n_ar else {})},
                "internal_choices_count": 0,
            }
        )
        instructions.append(f"Section A comprises {n_mcq} objective question(s) of 1 mark each.")
        q_cursor += n_mcq

    if n_vsa > 0:
        vsa_choice = 1 if n_vsa >= 3 else 0
        sections.append(
            {
                "section_id": "B",
                "section_title": "2-Mark Concept & Analytical Questions",
                "question_count": n_vsa,
                "marks_per_question": 2,
                "section_total_marks": n_vsa * 2,
                "question_number_range": [q_cursor, q_cursor + n_vsa - 1],
                "breakdown": {"VERY_SHORT_ANSWER": n_vsa},
                "internal_choices_count": vsa_choice,
            }
        )
        instructions.append(f"Section B comprises {n_vsa} analytical question(s) of 2 marks each.")
        q_cursor += n_vsa

    if n_sa > 0:
        sa_choice = 1 if n_sa >= 2 else 0
        sections.append(
            {
                "section_id": "C",
                "section_title": "3-Mark Reasoning & Application Questions",
                "question_count": n_sa,
                "marks_per_question": 3,
                "section_total_marks": n_sa * 3,
                "question_number_range": [q_cursor, q_cursor + n_sa - 1],
                "breakdown": {"SHORT_ANSWER": n_sa},
                "internal_choices_count": sa_choice,
            }
        )
        instructions.append(f"Section C comprises {n_sa} reasoning/application question(s) of 3 marks each.")
        q_cursor += n_sa

    if n_la > 0:
        sections.append(
            {
                "section_id": "D",
                "section_title": "5-Mark Detailed & Multi-Part Questions",
                "question_count": n_la,
                "marks_per_question": 5,
                "section_total_marks": n_la * 5,
                "question_number_range": [q_cursor, q_cursor + n_la - 1],
                "breakdown": {"LONG_ANSWER": n_la},
                "internal_choices_count": n_la,
            }
        )
        instructions.append(f"Section D comprises {n_la} detailed multi-part question(s) of 5 marks each with internal choice.")
        q_cursor += n_la

    if n_case > 0:
        sections.append(
            {
                "section_id": "E",
                "section_title": "Case-Study / Source-Based Integrated Questions",
                "question_count": n_case,
                "marks_per_question": 4,
                "section_total_marks": n_case * 4,
                "question_number_range": [q_cursor, q_cursor + n_case - 1],
                "breakdown": {"CASE_STUDY": n_case},
                "sub_part_distribution": [1, 1, 2],
                "internal_choice_in_2_mark_subpart": True,
            }
        )
        instructions.append(f"Section E comprises {n_case} Case-Study question(s) of 4 marks each (1 + 1 + 2 marks).")
        q_cursor += n_case

    total_q = sum(s["question_count"] for s in sections)
    duration_mins = max(15, round((m * 2.25) / 5) * 5)
    return {
        "blueprint_id": f"CUSTOM_{m}M",
        "total_marks": m,
        "duration_minutes": duration_mins,
        "total_questions": total_q,
        "competency_target_percentage": 40,
        "general_instructions": [
            f"This question paper contains {total_q} questions carrying a total of {m} marks.",
            "All questions are compulsory. Attempt any internal choices as indicated.",
            *instructions,
        ],
        "sections": sections,
    }


def get_paper_blueprint(total_marks: int) -> dict[str, Any]:
    """Return official 40/80 CBSE blueprint or a dynamic exact blueprint for custom marks (5-100)."""
    key = f"{total_marks}_marks"
    if key in CBSE_BLUEPRINTS:
        return CBSE_BLUEPRINTS[key]
    return build_dynamic_paper_blueprint(total_marks)


def build_cbse_user_prompt(
    *,
    class_level: str,
    subject: str,
    total_marks: int,
    difficulty: str,
    chapters: list[dict[str, str]],
    edudel_exemplars: str | None = None,
    map_chapters: list[str] | None = None,
) -> str:
    """
    Build the structured XML user payload for Pipeline 1 (CBSE / Custom Marks Paper Generator).
    """
    chapters_xml = "\n".join(
        f'  <chapter name="{ch["name"]}">\n{ch["content"]}\n  </chapter>'
        for ch in chapters
    )
    exemplars_xml = (
        f"<edudel_3yr_pattern_exemplars>\n{edudel_exemplars}\n</edudel_3yr_pattern_exemplars>\n"
        if edudel_exemplars
        else ""
    )
    clean_maps = [m.strip() for m in (map_chapters or []) if m and m.strip()]
    map_xml = (
        "<map_skill_question_chapters>\n"
        "Include CBSE MAP SKILL-BASED QUESTION item(s) (outline map identification/locating & labeling) "
        f"drawn STRICTLY from ONLY these selected chapter(s): {', '.join(clean_maps)}.\n"
        "Do NOT include map-based questions from any other chapters. Give 1 mark per map location cleanly.\n"
        "</map_skill_question_chapters>\n"
        if clean_maps
        else ""
    )
    return (
        f"<class>{class_level}</class>\n"
        f"<subject>{subject}</subject>\n"
        f"<difficulty>{difficulty}</difficulty>\n"
        f"<blueprint_json>\n{json.dumps(get_paper_blueprint(total_marks), indent=2)}\n</blueprint_json>\n"
        f"{exemplars_xml}"
        f"{map_xml}"
        f"<chapter_pdfs>\n{chapters_xml}\n</chapter_pdfs>"
    )


def build_college_user_prompt(
    *,
    syllabus_or_chapter_text: str,
    language_mode: str = "Formal English",
    subject_name: str | None = None,
    available_pdf_diagrams: list[dict[str, str]] | None = None,
    reference_paper_text: str | None = None,
) -> str:
    """
    Build the structured XML user payload for Pipeline 2 (College / B.Tech Notes & PPT).
    """
    from app.services.llm.syllabus_scope import extract_syllabus_subtopics

    if language_mode not in {"Formal English", "Hinglish"}:
        raise ValueError("language_mode must be 'Formal English' or 'Hinglish'.")

    diagrams_xml = ""
    if available_pdf_diagrams:
        items = "\n".join(
            f'  <diagram id="{d["id"]}">{d.get("description", "")}</diagram>'
            for d in available_pdf_diagrams
        )
        diagrams_xml = f"<available_pdf_diagrams>\n{items}\n</available_pdf_diagrams>\n"
    else:
        diagrams_xml = "<available_pdf_diagrams>NONE</available_pdf_diagrams>\n"

    subtopics = extract_syllabus_subtopics(syllabus_or_chapter_text)
    checklist_xml = ""
    if subtopics:
        sub_lines = "\n".join(
            f'  <subtopic id="SUB-{idx:02d}">{sub}</subtopic>'
            for idx, sub in enumerate(subtopics, start=1)
        )
        checklist_xml = (
            f'<mandatory_subtopic_checklist total="{len(subtopics)}">\n'
            f"Teach EVERY SINGLE ONE of these {len(subtopics)} subtopics in complete depth (theory + formula/derivation + numerical + code where applicable + exam Q&A). Do NOT skip any item or add chapters outside this checklist:\n"
            f"{sub_lines}\n"
            f"</mandatory_subtopic_checklist>\n"
        )

    subject_xml = f"<subject>{subject_name}</subject>\n" if subject_name else ""
    pyq_xml = (
        f"<previous_year_question_paper_reference>\n"
        f"Match the university depth, marks style, derivations, code complexity, and question framing of this uploaded PYQ. "
        f"ONLY solve/include PYQ questions belonging to the student's syllabus in <source_pdf_text>; IGNORE questions from other units/chapters:\n"
        f"{reference_paper_text}\n"
        f"</previous_year_question_paper_reference>\n"
        if reference_paper_text
        else ""
    )

    return (
        f"{subject_xml}"
        f"<language_mode>{language_mode}</language_mode>\n"
        f"{diagrams_xml}"
        f"{checklist_xml}"
        f"{pyq_xml}"
        f"<source_pdf_text>\n{syllabus_or_chapter_text}\n</source_pdf_text>"
    )


__all__ = [
    "CBSE_BLUEPRINTS",
    "CBSE_PAPER_PROMPT",
    "CBSE_PAPER_RESPONSE_SCHEMA",
    "COLLEGE_NOTES_PROMPT",
    "COLLEGE_NOTES_RESPONSE_SCHEMA",
    "build_cbse_user_prompt",
    "build_college_user_prompt",
]

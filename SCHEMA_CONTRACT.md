# Topio v1 — Master JSON Schema Contract (`SCHEMA_CONTRACT.md`)

**Single Source of Truth** synced 100% with:
- `backend/app/services/llm/prompts/cbse_and_college.py` (Gemini 2.5 Flash)
- `backend/app/services/llm/prompts/school_notes.py` & `cheat_sheet.py` (OpenAI `gpt-4o-mini`)
- `backend/app/schemas/*.py` (Pydantic v2 `extra="forbid"`)
- `frontend/src/lib/schemas.ts`

---

## 1. Locked Multi-Model Router Rules

| `output_kind` | `doc_type` | Routed Model | Key Constraints |
| :--- | :--- | :--- | :--- |
| `school_notes` | `"school_notes"` | **OpenAI `gpt-4o-mini`** | `"Formal English"` or `"Hinglish"` (Romanized); zero-to-100 teaching; ≥1 `subtopic_questions` per sub-topic; 2–3 `summary_slides`; `mixed_practice_questions` (2, 3, 4, 5 marks). |
| `cheat_sheet` | `"cheat_sheet"` | **OpenAI `gpt-4o-mini`** | **Always `"Simple English"` only**; **9:16 vertical layout**; exported as **PDF & PNG** via Playwright + KaTeX. |
| `college_notes` | `"college_notes"` | **Gemini `gemini-2.5-flash`** (`max_output_tokens=16384`) | `syllabus_check_sheet`; 5–7 mark depth (1.5–2 pages/topic); zero-skip `derivations`; `ppt_slides` (`normal`: 3 slides, `small`: 1–2 slides); `possible_university_exam_questions`. |
| `cbse_paper` | `"cbse_paper"` | **Gemini `gemini-2.5-flash`** (`max_output_tokens=16384`) | Official 40M / 80M CBSE blueprints; nested `marking_scheme` inside each question/sub-question rendered onto a separate Answer Key page. |

---

## 2. Diagram Resolution Contract (`DiagramReference`)

Used across `SchoolSubtopic.diagrams`, `CollegeTopic.diagram`, `CollegePptSlide.diagram`, and `CheatSheetDocument.mini_diagrams`.

| Field | Type | Required | Rules |
| :--- | :--- | :--- | :--- |
| `pdf_diagram_id` | `string \| null` | Yes (nullable) | Exact ID from `<available_pdf_diagrams>` (e.g. `"diag_0_1"`), or `null`. **Never print raw IDs in final PDF/PPTX.** |
| `web_search_query` | `string \| null` | Yes (nullable) | Specific educational query for `web_image_fetcher.py` when not in PDF, or `null`. |
| `caption` | `string` | Yes | Clean human-readable caption below the embedded image. |

> **Mutual Exclusion Rule:** Populate EITHER `pdf_diagram_id` OR `web_search_query`—never both, never neither (set the whole `diagram` object to `null` if no diagram is needed).

---

## 3. Master Envelope (`TopioRenderPayload`)

- `meta`: `{ mode, class_level, class_band, subject, language ("Formal English" | "Hinglish"), output_kind, model_used, title, source_chapters[] }`
- `theme`: `"classes_6_8" | "classes_9_12" | "college"`
- `branding`: `{ enabled, institute_name, header_text, watermark_text, logo_storage_path }`
- `diagrams`: `DiagramAsset[]` (`{ diagram_id, source_type, source_pdf_index, page_number, bbox, storage_path, width_px, height_px, ocr_caption, search_query, source_url }`)
- `document`: One of `SchoolNotesDocument`, `CollegeNotesDocument`, `CheatSheetDocument`, `CbseQuestionPaperDocument`.

---

## 4. Document Contracts (Exact Field Names)

### A. `CbseQuestionPaperDocument` (Synced 100% with `CBSE_PAPER_RESPONSE_SCHEMA`)
- `doc_type`: `"cbse_paper"` (defaulted locally after Gemini response)
- `paper_metadata`:
  `{ title, class_level, subject, total_marks, duration_minutes, difficulty ("Easy" | "Medium" | "Board-Level"), chapters_covered[], general_instructions[] }`
- `sections[]`:
  `{ section_id ("A"|"B"|"C"|"D"|"E"), section_title, section_instructions, section_total_marks, questions[] }`
- `sections[].questions[]`:
  - `question_number`, `question_type` (`"MCQ" | "ASSERTION_REASON" | "VERY_SHORT_ANSWER" | "SHORT_ANSWER" | "LONG_ANSWER" | "CASE_STUDY"`), `marks`, `bloom_level` (`"Remembering" | "Understanding" | "Applying" | "Analyzing" | "Evaluating" | "Creating"`), `is_competency_based`, `source_chapter`, `question_text_latex`
  - `assertion_text_latex` (`string | null`), `reason_text_latex` (`string | null`)
  - `options`: `{ label: "(A)" | "(B)" | "(C)" | "(D)", text_latex: string }[] | null`
  - `diagram_description`: `string | null`
  - `marking_scheme`: `{ correct_option ("(A)".."(D)" | null), final_answer_latex, steps: { step_number, value_point_latex, marks_awarded }[], common_student_mistake } | null` (`null` for `CASE_STUDY`)
  - `has_internal_choice`: `boolean`
  - `or_alternative`: `{ question_text_latex, diagram_description, marking_scheme: { final_answer_latex, steps[] } } | null`
  - `case_study_sub_questions`: `{ sub_label, marks, question_text_latex, marking_scheme: { final_answer_latex, steps[] }, has_internal_choice, or_alternative: { question_text_latex, marking_scheme: { final_answer_latex, steps[] } } | null }[] | null`
- `blueprint_verification`:
  `{ computed_total_marks, total_questions_count, competency_percentage }`

---

### B. `CollegeNotesDocument` (Synced 100% with `COLLEGE_NOTES_RESPONSE_SCHEMA`)
- `doc_type`: `"college_notes"` (defaulted locally after Gemini response)
- `module_metadata`:
  `{ unit_title, subject_domain, language_mode ("Formal English" | "Hinglish"), estimated_study_time_minutes, formula_cheat_sheet: { formula_name, formula_latex, variables_legend, when_to_use }[] }`
- `syllabus_check_sheet[]`:
  `{ item_id, topic_name, subtopic_name, scope_size ("normal" | "small"), exam_priority ("High" | "Medium" | "Low"), checked }`
- `topics[]`:
  - `topic_id`, `topic_title`, `scope_size` (`"normal" | "small"`)
  - `zero_to_hero_intuition`, `textbook_definition`
  - `key_terms_glossary`: `{ term, simple_meaning }[]`
  - `detailed_theory_sections`: `{ heading, explanation_latex, key_points[] }[]`
  - `diagram`: `DiagramReference | null`
  - `derivations[]`: `{ derivation_id, title, goal_statement, assumptions_and_boundary_conditions[], starting_equation_latex, steps: { step_number, step_heading, operation_applied, identity_or_theorem_used, explanation, equation_latex }[], final_result_latex }`
  - `solved_numericals[]`: `{ problem_id, difficulty ("Foundational" | "University_Exam" | "GATE_Standard"), problem_statement_latex, given_data: { symbol_latex, value_with_units, description }[], to_find[], formulas_used_latex[], solution_steps: { step_number, step_heading, explanation, calculation_latex, intermediate_result }[], final_answer_latex, unit_and_sanity_check }`
  - `comparison_tables[]`: `{ table_id, table_title, column_headers[], rows: { parameter, values[] }[], key_takeaway }`
  - `exam_writing_tip`
  - `ppt_slides[]`: `{ slide_number_in_topic, slide_title, slide_layout ("CONCEPT_BULLETS" | "EQUATION_FOCUS" | "DIAGRAM_SPLIT" | "TABLE_COMPARISON" | "NUMERICAL_SUMMARY"), bullets[], featured_equation_latex, diagram: DiagramReference | null, table_id_ref }`
- `possible_university_exam_questions[]`:
  `{ question_number, marks (5–7), topic_covered, question_text_latex, expected_length_pages, answer_structure_hints[] }`

---

### C. `SchoolNotesDocument` (`backend/app/schemas/notes.py`)
- `doc_type`: `"school_notes"`
- `class_level` (6–12), `subject`, `language` (`"Formal English" | "Hinglish"`), `chapter_title`, `learning_objectives[]`
- `topics[]`: `{ topic_title, zero_to_hero_intro, subtopics[] }`
- `topics[].subtopics[]`: `{ subtopic_title, slide_hint_title, beginner_explanation, core_concepts[], exam_keywords[], callouts[], formulas[], worked_examples[], tables[], diagrams: DiagramReference[], flowcharts[], subtopic_questions: { question_text, marks (1|2|3|4|5), answer_text }[] }`
- `summary_slides[]` (2–3 items): `{ slide_title, bullet_points[], must_remember_formula_latex }`
- `mixed_practice_questions[]` (≥4): `{ q_no, marks (2|3|4|5), question_text, model_answer, marking_points[] }`

---

### D. `CheatSheetDocument` (`backend/app/schemas/cheatsheet.py`)
- `doc_type`: `"cheat_sheet"`
- `aspect_ratio`: `"9:16"`
- `language`: `"Simple English"`
- `export_formats`: `["pdf", "png"]`
- `title`, `subject`, `class_band` (`"classes_6_8" | "classes_9_12" | "college"`)
- `formula_cards[]`: `{ name, latex, condition_or_unit }`
- `key_definitions[]`: `{ term, concise_definition }`
- `high_yield_points[]`, `mini_diagrams`: `DiagramReference[]`, `quick_comparison_table`: `TableBlock | null`, `exam_traps_or_mnemonics[]`

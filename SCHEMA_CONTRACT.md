# Topio v1 — Master JSON Schema Contract (`SCHEMA_CONTRACT.md`)

**Single Source of Truth** for OpenAI (`gpt-4o-mini`), Google Gemini (`gemini-2.5-flash`), Python Renderers (Playwright + KaTeX & `python-pptx`), and TypeScript Frontend (`frontend/src/lib/schemas.ts`).

Every object sets `additionalProperties: false` (`ConfigDict(extra="forbid")`). Prompt templates MUST reference these **exact field names** with zero aliases or renaming.

---

## 1. Locked Multi-Model Router Rules

| `output_kind` | `document.doc_type` | Routed Model | Key Constraints |
| :--- | :--- | :--- | :--- |
| `school_notes` | `"school_notes"` | **OpenAI `gpt-4o-mini`** | Hinglish & Formal English; zero-prior-knowledge progression; ≥1 question per sub-topic; 2–3 summary slides; mixed 2/3/4/5 mark practice questions. |
| `cheat_sheet` | `"cheat_sheet"` | **OpenAI `gpt-4o-mini`** | **Always Simple English** (`language: "english"`); **9:16 vertical layout**; exported as both **PDF & PNG** via Playwright + KaTeX. |
| `college_notes` | `"college_notes"` | **Gemini `gemini-2.5-flash`** (`max_output_tokens=16384`) | Syllabus Check-Sheet at start; zero-skip derivations; 5–7 mark university depth (1.5–2 pages/major topic); PPT pacing directive; Possible Exam Questions at end. |
| `cbse_paper` | `"cbse_paper"` | **Gemini `gemini-2.5-flash`** (`max_output_tokens=16384`) | Strict CBSE blueprint adherence; **nested `marking_scheme` inside each question** rendered onto a separate Answer Key page. |

---

## 2. Diagram Resolution Contract (PDF Crop First → Web Search Fallback)

Used across `SchoolSubtopic.diagrams`, `CollegeSubtopic.diagrams`, `CheatSheetDocument.mini_diagrams`, and `CbseQuestion.diagram`.

### `DiagramReference`
| Field | Type | Required | Rules |
| :--- | :--- | :--- | :--- |
| `source_type` | `"pdf_crop" \| "web_search"` | Yes | Prefer `"pdf_crop"` if a matching figure exists in the uploaded PDF manifest. |
| `diagram_id` | `string \| null` | Conditional | Required when `source_type == "pdf_crop"` (e.g. `"diag_0_1"`). **NEVER print raw `diagram_id` in PDF/PPTX.** |
| `diagram_search_query` | `string \| null` | Conditional | Required when `source_type == "web_search"` (e.g. `"8085 microprocessor pin diagram labeled"`). Resolved by `web_image_fetcher.py`. |
| `caption` | `string` (3–220 chars) | Yes | Clean human-readable figure caption printed below the embedded image. |
| `exam_relevance_note` | `string \| null` (≤220 chars) | No | Optional callout on why/where to draw or label this diagram in exams. |

---

## 3. Master Envelope (`TopioRenderPayload`)

| Field | Type | Description |
| :--- | :--- | :--- |
| `meta` | `GenerationMeta` | `{ mode, class_level, class_band, subject, language, output_kind, model_used, title, source_chapters }` |
| `theme` | `"classes_6_8" \| "classes_9_12" \| "college"` | Selects PDF print-safe tokens (`#FFFFFF` bg) and PPTX slide tokens. |
| `branding` | `BrandingConfig` | `{ enabled, institute_name, header_text, watermark_text, logo_storage_path }` |
| `diagrams` | `DiagramAsset[]` | Resolved assets `{ diagram_id, source_type, source_pdf_index, page_number, bbox, storage_path, width_px, height_px, ocr_caption, search_query, source_url }` |
| `document` | Discriminated Union (`doc_type`) | One of `SchoolNotesDocument`, `CollegeNotesDocument`, `CheatSheetDocument`, `CbseQuestionPaperDocument`. |

---

## 4. Shared Block Contracts

### `CalloutBlock`
- `callout_type`: `"exam_tip" | "definition" | "warning" | "real_life"`
- `title`: `string`
- `body`: `string`

### `FormulaBlock`
- `label`: `string`
- `latex`: `string`
- `variables`: `{ symbol_latex: string, meaning: string }[]`

### `ZeroSkipDerivation`
- `title`: `string`
- `steps`: `{ step_no: number, explanation: string, equation_latex: string | null }[]`
- `final_result_latex`: `string | null`

### `NumericalExample`
- `problem_statement`: `string`
- `given_data`: `string[]`
- `solution_steps`: `string[]`
- `final_answer`: `string`

### `TableBlock`
- `caption`: `string`
- `headers`: `string[]` (min 2)
- `rows`: `string[][]` (min 1)

### `FlowchartBlock`
- `title`: `string`
- `direction`: `"LR" | "TD"`
- `nodes`: `{ id: string, label: string }[]` (2–8 nodes)
- `edges`: `{ from_id: string, to_id: string, label: string | null }[]`

### `CodeBlock`
- `language`: `string`
- `code`: `string`
- `caption`: `string`

---

## 5. Document Contracts (Exact Field Names)

### A. `SchoolNotesDocument` (`backend/app/schemas/notes.py`)
| Field | Type / Constraint | Notes |
| :--- | :--- | :--- |
| `doc_type` | `"school_notes"` | Discriminator literal |
| `class_level` | `integer` (6–12) | CBSE class |
| `subject` | `string` | |
| `language` | `"english" \| "hinglish"` | |
| `chapter_title` | `string` | |
| `learning_objectives` | `string[]` (2–6 items) | |
| `topics` | `SchoolTopic[]` (≥1) | `{ topic_title, zero_to_hero_intro, subtopics[] }` |
| `topics[].subtopics[]` | `SchoolSubtopic` | `{ subtopic_title, slide_hint_title, beginner_explanation, core_concepts[], exam_keywords[], callouts[], formulas[], worked_examples[], tables[], diagrams[], flowcharts[], subtopic_questions[] }` |
| `...subtopic_questions[]` | `SubtopicQuestion` (**≥1 required**) | `{ question_text, marks (1\|2\|3\|4\|5), answer_text }` |
| `summary_slides` | `SummarySlide[]` (**2–3 items**) | `{ slide_title, bullet_points[], must_remember_formula_latex }` |
| `mixed_practice_questions` | `MixedPracticeQuestion[]` (≥4) | `{ q_no, marks (2\|3\|4\|5), question_text, model_answer, marking_points[] }` |

---

### B. `CollegeNotesDocument` (`backend/app/schemas/college_notes.py`)
| Field | Type / Constraint | Notes |
| :--- | :--- | :--- |
| `doc_type` | `"college_notes"` | Discriminator literal |
| `subject` | `string` | |
| `language` | `"english" \| "hinglish"` | Easy Hinglish explains new technical terms |
| `module_title` | `string` | |
| `syllabus_check_sheet` | `SyllabusCheckItem[]` (≥1) | `{ topic_name, coverage_status ("covered_in_full" \| "covered_with_derivation" \| "conceptual_overview"), target_marks_weight ("5_marks" \| "7_marks" \| "10_marks"), key_focus }` |
| `major_topics` | `CollegeMajorTopic[]` (≥1) | `{ topic_title, estimated_page_depth ("1.5_pages" \| "2_pages"), subtopics[] }` |
| `major_topics[].subtopics[]` | `CollegeSubtopic` | `{ subtopic_title, slide_pacing ("standard_3_slides" \| "compact_1_2_slides"), exact_definition, new_terms_explained: { term, simple_meaning }[], detailed_explanation, derivations: ZeroSkipDerivation[], numerical_examples: NumericalExample[], tables[], code_blocks[], diagrams[], flowcharts[], university_answer_tip }` |
| `possible_exam_questions` | `CollegeExamQuestion[]` (≥3) | `{ q_no, marks (5\|7\|10), question_text, answer_outline_points[], key_formula_or_diagram_note }` |

---

### C. `CheatSheetDocument` (`backend/app/schemas/cheatsheet.py`)
| Field | Type / Constraint | Notes |
| :--- | :--- | :--- |
| `doc_type` | `"cheat_sheet"` | Discriminator literal |
| `aspect_ratio` | `"9:16"` | Vertical 1-page mobile infographic |
| `language` | `"english"` | **Always Simple English only** |
| `export_formats` | `("pdf" \| "png")[]` | Defaults to `["pdf", "png"]` |
| `title` | `string` | |
| `subject` | `string` | |
| `class_band` | `"classes_6_8" \| "classes_9_12" \| "college"` | |
| `formula_cards` | `{ name, latex, condition_or_unit }[]` (≤10) | |
| `key_definitions` | `{ term, concise_definition }[]` (2–8) | |
| `high_yield_points` | `string[]` (3–12) | |
| `mini_diagrams` | `DiagramReference[]` (≤2) | PDF crop or `diagram_search_query` |
| `quick_comparison_table` | `TableBlock \| null` | |
| `exam_traps_or_mnemonics` | `string[]` (≤6) | |

---

### D. `CbseQuestionPaperDocument` (`backend/app/schemas/cbse_paper.py`)
| Field | Type / Constraint | Notes |
| :--- | :--- | :--- |
| `doc_type` | `"cbse_paper"` | Discriminator literal |
| `paper_header` | `PaperHeader` | `{ class_level (6–12), subject, max_marks, duration_minutes, difficulty ("easy" \| "moderate" \| "board_standard" \| "hard") }` |
| `general_instructions` | `string[]` (≥2) | |
| `sections` | `CbseSection[]` (≥1) | `{ section_code ("A"\|"B"\|"C"\|"D"\|"E"), section_title, instructions, questions[] }` |
| `sections[].questions[]` | `CbseQuestion` | `{ q_no, question_type ("mcq" \| "assertion_reason" \| "short_answer" \| "long_answer" \| "case_study"), marks (1–5), prompt_text, diagram: DiagramReference \| null, mcq_options (4 items \| null), assertion, reason, case_passage, sub_questions: { label, text, marks (1\|2) }[] \| null, has_internal_choice, or_choice_prompt, marking_scheme }` |
| `...marking_scheme` | `QuestionMarkingScheme` (**nested per question**) | `{ correct_answer, step_marks: { step_point, marks_awarded }[], or_choice_answer }` — extracted by Playwright renderer onto a separate **Answer Key** page. |

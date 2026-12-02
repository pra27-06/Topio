/**
 * Mirrored TypeScript Schema Contract matching `backend/app/schemas/*`.
 * Keep 100% synchronized with `SCHEMA_CONTRACT.md`.
 */

export type GenerationMode = "school_cbse" | "college_ug";
export type ClassBand = "classes_6_8" | "classes_9_12" | "college";
export type OutputLanguage = "english" | "hinglish";
export type OutputKind = "school_notes" | "college_notes" | "cheat_sheet" | "cbse_paper";
export type LLMModelName = "gpt-4o-mini" | "gemini-2.5-flash";
export type DiagramSourceType = "pdf_crop" | "web_search";

export interface DiagramAsset {
  diagram_id: string;
  source_type: DiagramSourceType;
  source_pdf_index: number | null;
  page_number: number | null;
  bbox: [number, number, number, number] | null;
  storage_path: string;
  width_px: number;
  height_px: number;
  ocr_caption: string | null;
  search_query: string | null;
  source_url: string | null;
}

export interface DiagramReference {
  source_type: DiagramSourceType;
  diagram_id: string | null;
  diagram_search_query: string | null;
  caption: string;
  exam_relevance_note: string | null;
}

export interface CalloutBlock {
  callout_type: "exam_tip" | "definition" | "warning" | "real_life";
  title: string;
  body: string;
}

export interface FormulaVariable {
  symbol_latex: string;
  meaning: string;
}

export interface FormulaBlock {
  label: string;
  latex: string;
  variables: FormulaVariable[];
}

export interface DerivationStep {
  step_no: number;
  explanation: string;
  equation_latex: string | null;
}

export interface ZeroSkipDerivation {
  title: string;
  steps: DerivationStep[];
  final_result_latex: string | null;
}

export interface NumericalExample {
  problem_statement: string;
  given_data: string[];
  solution_steps: string[];
  final_answer: string;
}

export interface TableBlock {
  caption: string;
  headers: string[];
  rows: string[][];
}

export interface FlowchartNode {
  id: string;
  label: string;
}

export interface FlowchartEdge {
  from_id: string;
  to_id: string;
  label: string | null;
}

export interface FlowchartBlock {
  title: string;
  direction: "LR" | "TD";
  nodes: FlowchartNode[];
  edges: FlowchartEdge[];
}

export interface CodeBlock {
  language: string;
  code: string;
  caption: string;
}

export interface BrandingConfig {
  enabled: boolean;
  institute_name: string | null;
  header_text: string | null;
  watermark_text: string | null;
  logo_storage_path: string | null;
}

// --- School Mode A Notes ---
export interface SubtopicQuestion {
  question_text: string;
  marks: 1 | 2 | 3 | 4 | 5;
  answer_text: string;
}

export interface SchoolSubtopic {
  subtopic_title: string;
  slide_hint_title: string;
  beginner_explanation: string;
  core_concepts: string[];
  exam_keywords: string[];
  callouts: CalloutBlock[];
  formulas: FormulaBlock[];
  worked_examples: NumericalExample[];
  tables: TableBlock[];
  diagrams: DiagramReference[];
  flowcharts: FlowchartBlock[];
  subtopic_questions: SubtopicQuestion[];
}

export interface SchoolTopic {
  topic_title: string;
  zero_to_hero_intro: string;
  subtopics: SchoolSubtopic[];
}

export interface SummarySlide {
  slide_title: string;
  bullet_points: string[];
  must_remember_formula_latex: string | null;
}

export interface MixedPracticeQuestion {
  q_no: number;
  marks: 2 | 3 | 4 | 5;
  question_text: string;
  model_answer: string;
  marking_points: string[];
}

export interface SchoolNotesDocument {
  doc_type: "school_notes";
  class_level: number;
  subject: string;
  language: OutputLanguage;
  chapter_title: string;
  learning_objectives: string[];
  topics: SchoolTopic[];
  summary_slides: SummarySlide[];
  mixed_practice_questions: MixedPracticeQuestion[];
}

// --- College Mode B Notes ---
export interface SyllabusCheckItem {
  topic_name: string;
  coverage_status: "covered_in_full" | "covered_with_derivation" | "conceptual_overview";
  target_marks_weight: "5_marks" | "7_marks" | "10_marks";
  key_focus: string;
}

export interface NewTermGlossaryItem {
  term: string;
  simple_meaning: string;
}

export interface CollegeSubtopic {
  subtopic_title: string;
  slide_pacing: "standard_3_slides" | "compact_1_2_slides";
  exact_definition: string;
  new_terms_explained: NewTermGlossaryItem[];
  detailed_explanation: string;
  derivations: ZeroSkipDerivation[];
  numerical_examples: NumericalExample[];
  tables: TableBlock[];
  code_blocks: CodeBlock[];
  diagrams: DiagramReference[];
  flowcharts: FlowchartBlock[];
  university_answer_tip: string;
}

export interface CollegeMajorTopic {
  topic_title: string;
  estimated_page_depth: "1.5_pages" | "2_pages";
  subtopics: CollegeSubtopic[];
}

export interface CollegeExamQuestion {
  q_no: number;
  marks: 5 | 7 | 10;
  question_text: string;
  answer_outline_points: string[];
  key_formula_or_diagram_note: string | null;
}

export interface CollegeNotesDocument {
  doc_type: "college_notes";
  subject: string;
  language: OutputLanguage;
  module_title: string;
  syllabus_check_sheet: SyllabusCheckItem[];
  major_topics: CollegeMajorTopic[];
  possible_exam_questions: CollegeExamQuestion[];
}

// --- 9:16 Simple English Cheat Sheet ---
export interface CheatFormulaCard {
  name: string;
  latex: string;
  condition_or_unit: string;
}

export interface CheatDefinition {
  term: string;
  concise_definition: string;
}

export interface CheatSheetDocument {
  doc_type: "cheat_sheet";
  aspect_ratio: "9:16";
  language: "english";
  export_formats: ("pdf" | "png")[];
  title: string;
  subject: string;
  class_band: ClassBand;
  formula_cards: CheatFormulaCard[];
  key_definitions: CheatDefinition[];
  high_yield_points: string[];
  mini_diagrams: DiagramReference[];
  quick_comparison_table: TableBlock | null;
  exam_traps_or_mnemonics: string[];
}

// --- CBSE Blueprint Question Paper (Nested Marking Scheme) ---
export interface MarkingStep {
  step_point: string;
  marks_awarded: number;
}

export interface QuestionMarkingScheme {
  correct_answer: string;
  step_marks: MarkingStep[];
  or_choice_answer: string | null;
}

export interface CaseSubQuestion {
  label: string;
  text: string;
  marks: number;
}

export interface CbseQuestion {
  q_no: number;
  question_type: "mcq" | "assertion_reason" | "short_answer" | "long_answer" | "case_study";
  marks: number;
  prompt_text: string;
  diagram: DiagramReference | null;
  mcq_options: string[] | null;
  assertion: string | null;
  reason: string | null;
  case_passage: string | null;
  sub_questions: CaseSubQuestion[] | null;
  has_internal_choice: boolean;
  or_choice_prompt: string | null;
  marking_scheme: QuestionMarkingScheme;
}

export interface CbseSection {
  section_code: "A" | "B" | "C" | "D" | "E";
  section_title: string;
  instructions: string;
  questions: CbseQuestion[];
}

export interface PaperHeader {
  class_level: number;
  subject: string;
  max_marks: number;
  duration_minutes: number;
  difficulty: "easy" | "moderate" | "board_standard" | "hard";
}

export interface CbseQuestionPaperDocument {
  doc_type: "cbse_paper";
  paper_header: PaperHeader;
  general_instructions: string[];
  sections: CbseSection[];
}

export type DocumentUnion =
  | SchoolNotesDocument
  | CollegeNotesDocument
  | CheatSheetDocument
  | CbseQuestionPaperDocument;

export interface GenerationMeta {
  mode: GenerationMode;
  class_level: number | null;
  class_band: ClassBand;
  subject: string;
  language: OutputLanguage;
  output_kind: OutputKind;
  model_used: LLMModelName;
  title: string;
  source_chapters: string[];
}

export interface TopioRenderPayload {
  meta: GenerationMeta;
  theme: ClassBand;
  branding: BrandingConfig;
  diagrams: DiagramAsset[];
  document: DocumentUnion;
}

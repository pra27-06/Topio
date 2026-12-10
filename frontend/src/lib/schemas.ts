/**
 * Mirrored TypeScript Schema Contract matching `backend/app/schemas/*` and
 * `backend/app/services/llm/prompts/cbse_and_college.py`.
 * Keep 100% synchronized with `SCHEMA_CONTRACT.md`.
 */

export type GenerationMode = "school_cbse" | "college_ug";
export type ClassBand = "classes_6_8" | "classes_9_12" | "college";
export type OutputLanguage = "Formal English" | "Hinglish";
export type OutputKind =
  | "school_notes"
  | "college_notes"
  | "cheat_sheet"
  | "cbse_paper"
  | "assignment_solutions";
export type LLMModelName =
  | "gpt-4o-mini"
  | "gemini-2.5-flash"
  | "gemini-3.5-flash-lite"
  | "gemini-flash-latest";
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
  pdf_diagram_id: string | null;
  web_search_query: string | null;
  caption: string;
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

export interface BrandingConfig {
  enabled: boolean;
  institute_name: string | null;
  header_text: string | null;
  watermark_text: string | null;
  include_logo?: boolean;
  logo_storage_path: string | null;
  logo_data_url?: string | null;
}

export type PlotColor = "cyan" | "orange" | "emerald" | "violet" | "rose";

export interface XYPoint {
  x: number;
  y: number;
}

export interface VisualGraphCurve {
  label: string;
  expression: string | null;
  points: XYPoint[];
  color: PlotColor;
  dashed: boolean;
}

export interface VisualGraphPoint {
  x: number;
  y: number;
  label: string;
  color: PlotColor;
}

export interface VisualGraphShadedRegion {
  curve_index: number;
  a: number;
  b: number;
  slices: number;
  mode: "smooth" | "trapezoids" | "simpson";
}

export interface VisualGraphSpec {
  graph_id: string;
  title: string;
  subtitle: string;
  graph_kind: "function_plot" | "data_plot";
  x_label: string;
  y_label: string;
  x_min: number;
  x_max: number;
  y_min: number;
  y_max: number;
  curves: VisualGraphCurve[];
  highlight_points: VisualGraphPoint[];
  shaded_region: VisualGraphShadedRegion | null;
  interactive_tangent_x: number | null;
  slope_field_dy_dx: string | null;
  plot_style: "line" | "scatter" | "bar";
  key_takeaway: string;
}

export interface LatLonPoint {
  lat: number;
  lon: number;
}

export interface InteractiveMapMarker {
  marker_id: string;
  label: string;
  category: string;
  lat: number;
  lon: number;
  description: string;
  exam_significance: string;
}

export interface InteractiveMapRoute {
  label: string;
  points: LatLonPoint[];
  color: PlotColor;
}

export interface InteractiveMapZone {
  label: string;
  points: LatLonPoint[];
  color: PlotColor;
}

export interface InteractiveMapSpec {
  map_id: string;
  title: string;
  region: "india" | "world";
  center_lat: number;
  center_lon: number;
  initial_zoom: number;
  markers: InteractiveMapMarker[];
  routes: InteractiveMapRoute[];
  zones: InteractiveMapZone[];
  study_tip: string;
}

export interface TopicQuickRecall {
  visual_mental_picture: string;
  when_to_use: string;
  mistake_to_avoid: string;
}

// --- School Mode A Notes (OpenAI gpt-4o-mini) ---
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
  visual_graphs?: VisualGraphSpec[];
  interactive_maps?: InteractiveMapSpec[];
  quick_recall?: TopicQuickRecall | null;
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

// --- College Mode B Notes (Gemini 2.5 Flash, synced with cbse_and_college.py) ---
export interface FormulaCheatItem {
  formula_name: string;
  formula_latex: string;
  variables_legend: string;
  when_to_use: string;
}

export interface ModuleMetadata {
  unit_title: string;
  subject_domain: string;
  language_mode: OutputLanguage;
  estimated_study_time_minutes: number;
  formula_cheat_sheet: FormulaCheatItem[];
}

export interface SyllabusCheckItem {
  item_id: string;
  topic_name: string;
  subtopic_name: string;
  scope_size: "normal" | "small";
  exam_priority: "High" | "Medium" | "Low";
  checked: boolean;
}

export interface KeyTermGlossaryItem {
  term: string;
  simple_meaning: string;
}

export interface DetailedTheorySection {
  heading: string;
  explanation_latex: string;
  key_points: string[];
}

export interface CollegeDerivationStep {
  step_number: number;
  step_heading: string;
  operation_applied: string;
  identity_or_theorem_used: string | null;
  explanation: string;
  equation_latex: string;
}

export interface CollegeDerivation {
  derivation_id: string;
  title: string;
  goal_statement: string;
  assumptions_and_boundary_conditions: string[];
  starting_equation_latex: string;
  steps: CollegeDerivationStep[];
  final_result_latex: string;
}

export interface GivenDataItem {
  symbol_latex: string;
  value_with_units: string;
  description: string;
}

export interface NumericalSolutionStep {
  step_number: number;
  step_heading: string;
  explanation: string;
  calculation_latex: string;
  intermediate_result: string;
}

export interface SolvedNumerical {
  problem_id: string;
  difficulty: "Foundational" | "University_Exam" | "GATE_Standard";
  problem_statement_latex: string;
  given_data: GivenDataItem[];
  to_find: string[];
  formulas_used_latex: string[];
  solution_steps: NumericalSolutionStep[];
  final_answer_latex: string;
  unit_and_sanity_check: string;
}

export interface ComparisonTableRow {
  parameter: string;
  values: string[];
}

export interface ComparisonTable {
  table_id: string;
  table_title: string;
  column_headers: string[];
  rows: ComparisonTableRow[];
  key_takeaway: string;
}

export interface CollegePptSlide {
  slide_number_in_topic: number;
  slide_title: string;
  slide_layout:
    | "CONCEPT_BULLETS"
    | "EQUATION_FOCUS"
    | "DIAGRAM_SPLIT"
    | "TABLE_COMPARISON"
    | "NUMERICAL_SUMMARY";
  bullets: string[];
  featured_equation_latex: string | null;
  diagram: DiagramReference | null;
  table_id_ref: string | null;
}

export interface CodeLineExplanation {
  line_or_part: string;
  simple_explanation: string;
}

export interface CollegeCodeExample {
  code_id: string;
  title: string;
  language: string;
  prerequisite_terms: KeyTermGlossaryItem[];
  code: string;
  line_by_line_explanation: CodeLineExplanation[];
  dry_run_trace: string;
  sample_input_output: string;
}

export interface CollegeTopicPracticeQA {
  difficulty: "Basic" | "Medium" | "Hard";
  question_text_latex: string;
  model_answer_latex: string;
  marking_points: string[];
}

export interface CollegeTopic {
  topic_id: string;
  topic_title: string;
  scope_size: "normal" | "small";
  zero_to_hero_intuition: string;
  textbook_definition: string;
  key_terms_glossary: KeyTermGlossaryItem[];
  detailed_theory_sections: DetailedTheorySection[];
  diagram: DiagramReference | null;
  visual_graphs?: VisualGraphSpec[];
  interactive_maps?: InteractiveMapSpec[];
  quick_recall?: TopicQuickRecall | null;
  derivations: CollegeDerivation[];
  solved_numericals: SolvedNumerical[];
  code_examples?: CollegeCodeExample[];
  practice_questions?: CollegeTopicPracticeQA[];
  comparison_tables: ComparisonTable[];
  exam_writing_tip: string;
  ppt_slides: CollegePptSlide[];
}

export interface UniversityExamQuestion {
  question_number: number;
  marks: number;
  topic_covered: string;
  question_text_latex: string;
  expected_length_pages: string;
  answer_structure_hints: string[];
}

export interface CollegeNotesDocument {
  doc_type: "college_notes";
  module_metadata: ModuleMetadata;
  syllabus_check_sheet: SyllabusCheckItem[];
  topics: CollegeTopic[];
  possible_university_exam_questions: UniversityExamQuestion[];
}

// --- A4 Vertical Simple English Cheat Sheet ---
export interface CheatFormulaCard {
  name: string;
  latex: string;
  condition_or_unit: string;
}

export interface CheatDefinition {
  term: string;
  concise_definition: string;
}

export interface CheatTopicRevision {
  topic_name: string;
  summary_points: string[];
  key_equation_or_flow: string | null;
}

export interface CheatCodeSyntaxItem {
  title: string;
  language: string;
  syntax_snippet: string;
  purpose_note: string;
}

export interface CheatSheetDocument {
  doc_type: "cheat_sheet";
  aspect_ratio: "A4" | "9:16";
  language: "Simple English";
  export_formats: ("pdf" | "png")[];
  title: string;
  subject: string;
  class_band: ClassBand;
  topic_revisions?: CheatTopicRevision[];
  code_syntax_blocks?: CheatCodeSyntaxItem[];
  formula_cards: CheatFormulaCard[];
  key_definitions: CheatDefinition[];
  high_yield_points: string[];
  mini_diagrams: DiagramReference[];
  quick_comparison_table: TableBlock | null;
  extra_comparison_tables?: TableBlock[];
  exam_traps_or_mnemonics: string[];
}

// --- CBSE Blueprint Question Paper (Gemini 2.5 Flash, synced with cbse_and_college.py) ---
export interface PaperMetadata {
  title: string;
  class_level: string;
  subject: string;
  total_marks: number;
  duration_minutes: number;
  difficulty: "Easy" | "Medium" | "Board-Level";
  chapters_covered: string[];
  general_instructions: string[];
}

export interface CbseOption {
  label: "(A)" | "(B)" | "(C)" | "(D)";
  text_latex: string;
}

export interface MarkingStep {
  step_number: number;
  value_point_latex: string;
  marks_awarded: number;
}

export interface QuestionMarkingScheme {
  correct_option: "(A)" | "(B)" | "(C)" | "(D)" | null;
  final_answer_latex: string;
  steps: MarkingStep[];
  common_student_mistake: string | null;
}

export interface SubMarkingScheme {
  final_answer_latex: string;
  steps: MarkingStep[];
}

export interface OrAlternative {
  question_text_latex: string;
  diagram_description: string | null;
  marking_scheme: SubMarkingScheme;
}

export interface CaseOrAlternative {
  question_text_latex: string;
  marking_scheme: SubMarkingScheme;
}

export interface CaseStudySubQuestion {
  sub_label: string;
  marks: number;
  question_text_latex: string;
  marking_scheme: SubMarkingScheme;
  has_internal_choice: boolean;
  or_alternative: CaseOrAlternative | null;
}

export interface CbseQuestion {
  question_number: number;
  question_type:
    | "MCQ"
    | "ASSERTION_REASON"
    | "VERY_SHORT_ANSWER"
    | "SHORT_ANSWER"
    | "LONG_ANSWER"
    | "CASE_STUDY";
  marks: number;
  bloom_level:
    | "Remembering"
    | "Understanding"
    | "Applying"
    | "Analyzing"
    | "Evaluating"
    | "Creating";
  is_competency_based: boolean;
  source_chapter: string;
  question_text_latex: string;
  assertion_text_latex: string | null;
  reason_text_latex: string | null;
  options: CbseOption[] | null;
  diagram_description: string | null;
  marking_scheme: QuestionMarkingScheme | null;
  has_internal_choice: boolean;
  or_alternative: OrAlternative | null;
  case_study_sub_questions: CaseStudySubQuestion[] | null;
}

export interface CbseSection {
  section_id: "A" | "B" | "C" | "D" | "E";
  section_title: string;
  section_instructions: string;
  section_total_marks: number;
  questions: CbseQuestion[];
}

export interface BlueprintVerification {
  computed_total_marks: number;
  total_questions_count: number;
  competency_percentage: number;
}

export interface CbseQuestionPaperDocument {
  doc_type: "cbse_paper";
  paper_metadata: PaperMetadata;
  sections: CbseSection[];
  blueprint_verification: BlueprintVerification;
  interactive_map?: InteractiveMapSpec | null;
}

export interface AssignmentDerivationStep {
  step_number: number;
  step_heading: string;
  explanation: string;
  equation_latex: string;
}

export interface AssignmentQuestionSolution {
  question_number: string;
  question_text: string;
  criteria_covered: string[];
  answer_points: string[];
  derivation_steps: AssignmentDerivationStep[];
  final_answer: string;
}

export interface AssignmentSolutionDocument {
  doc_type: "assignment_solutions";
  assignment_title: string;
  subject: string;
  language: OutputLanguage;
  criteria_summary: string[];
  questions: AssignmentQuestionSolution[];
}

export type DocumentUnion =
  | SchoolNotesDocument
  | CollegeNotesDocument
  | CheatSheetDocument
  | CbseQuestionPaperDocument
  | AssignmentSolutionDocument;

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

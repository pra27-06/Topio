"""Deterministic post-validators for all Topio structured output contracts."""

from __future__ import annotations

import math
import re

from app.schemas.assignment import AssignmentSolutionDocument
from app.schemas.cbse_paper import CbseQuestionPaperDocument
from app.schemas.cheatsheet import CheatSheetDocument
from app.schemas.college_notes import CollegeNotesDocument, CollegeTopic
from app.schemas.notes import SchoolNotesDocument
from app.services.llm.prompts.cbse_and_college import get_paper_blueprint

_PLACEHOLDER_CODE_RE = re.compile(
    r"(?i)(?:\bplaceholder\b|\btodo\b|\bfixme\b|your\s+code\s+here|"
    r"write\s+(?:the\s+)?(?:logic|code)\s+here|logic\s+goes\s+here|"
    r"implementation\s+(?:goes\s+)?here|insert\s+code\s+here|to\s+be\s+implemented|"
    r"dummy\s+(?:code|output|example)|rest\s+of\s+(?:the\s+)?code)"
)
_ELLIPSIS_STUB_RE = re.compile(r"(?m)(?://|#)\s*\.\.\.\s*$|/\*\s*\.\.\.\s*\*/|^\s*pass\s*(?:#.*)?$")
_STOP_WORDS = {
    "and",
    "the",
    "of",
    "in",
    "to",
    "for",
    "with",
    "on",
    "using",
    "concept",
    "introduction",
    "overview",
    "basics",
    "method",
    "methods",
    "algorithm",
    "algorithms",
    "types",
    "topic",
}
_CODING_DOMAIN_MARKERS = (
    "programming",
    "coding",
    "data structure",
    "dsa",
    "algorithm design",
    "algorithms",
    "oops",
    "object oriented",
    "c++",
    "python",
    "java",
    "sql",
    "dbms",
    "database",
    "operating system",
    "compiler",
    "sorting",
    "searching",
    "hashing",
    "linked list",
    "stack",
    "queue",
    "binary tree",
    "graph",
    "recursion",
    "software",
    "computer science",
    "vhdl",
    "verilog",
)
_CODE_IMPLEMENTATION_SUBJECT_MARKERS = (
    "sort",
    "search",
    "heap",
    "shell",
    "quick",
    "merge",
    "bubble",
    "insertion",
    "selection",
    "radix",
    "hash",
    "tree",
    "graph",
    "traversal",
    "bfs",
    "dfs",
    "dijkstra",
    "linked list",
    "stack",
    "queue",
    "recursion",
    "dynamic programming",
    "greedy",
    "backtracking",
    "inheritance",
    "polymorphism",
    "overloading",
    "template",
    "exception",
    "file handling",
    "sql",
    "join",
    "trigger",
    "scheduling",
    "semaphore",
    "pointer",
    "array",
    "string",
    "matrix",
    "bisection",
    "newton",
    "secant",
    "fibonacci",
    "golden section",
    "steepest",
    "nelder",
    "implementation",
)
_QUANT_TOPIC_MARKERS = (
    "derivation",
    "average case",
    "complexity",
    "hashing",
    "probing",
    "load factor",
    "collision",
    "bucket",
    "circuit",
    "transient",
    "differential",
    "laplace",
    "fourier",
    "transform",
    "matrix",
    "probability",
    "distribution",
    "entropy",
    "scheduling",
    "paging",
    "k-map",
    "thermodynamic",
    "numerical",
    "external sort",
    "polyphase",
)
_ALGORITHM_LABEL_RE = re.compile(
    r"\b([A-Za-z][A-Za-z0-9\+\-]{2,}\s+(?:Sort|Search|Hashing|Traversal|Tree|List|Queue|Stack|Query|Algorithm|Method|Descent))\b",
    re.I,
)


def _find_placeholder_issues(code: str, label: str) -> list[str]:
    issues: list[str] = []
    if _PLACEHOLDER_CODE_RE.search(code) or _ELLIPSIS_STUB_RE.search(code):
        issues.append(f"{label} contains placeholder/TODO/ellipsis stub code instead of complete runnable implementation")

    non_comment_lines = [
        ln.strip()
        for ln in code.splitlines()
        if ln.strip() and not ln.strip().startswith(("//", "#", "/*", "*", "*/"))
    ]
    joined = "\n".join(non_comment_lines).lower()
    has_real_logic = any(
        tok in joined
        for tok in (
            "for ",
            "for(",
            "while ",
            "while(",
            "if ",
            "if(",
            "class ",
            "struct ",
            "def ",
            "switch",
            "select ",
            "join ",
            "create table",
            "template",
            "->",
            "[",
            "return ",
        )
    )
    if len(non_comment_lines) < 5 or (len(non_comment_lines) <= 7 and not has_real_logic):
        issues.append(f"{label} is too trivial/short (looks like a print-only stub); provide a complete compilable implementation")
    return issues


_UNFAIR_1M_ITEMS_RE = re.compile(
    r"(?i)\b(?:name|list|state|mention|give|identify|suggest|write|highlight|explain|discuss)\s+"
    r"(?:any\s+)?(three|3|four|4|five|5)\s+"
    r"(?:states?|reasons?|causes?|factors?|ways?|methods?|features?|characteristics?|advantages?|disadvantages?|arguments?|provisions?|examples?|points?|practices?|measures?|types?|steps?)\b"
)
_LEGACY_PAPER_BANNER_RE = re.compile(
    r"(?i)\b(?:very short answer questions|short answer questions|long answer questions)\b"
)


def _check_cbse_mark_to_item_fairness(q_num: int, question_text: str, marks: float, qtype: str) -> list[str]:
    errs: list[str] = []
    if qtype in ("MCQ", "ASSERTION_REASON"):
        return errs
    # Check 1-mark whole question
    if math.isclose(marks, 1.0, abs_tol=1e-6) and _UNFAIR_1M_ITEMS_RE.search(question_text):
        errs.append(
            f"Q{q_num}: unfair 1-mark question asking for 3+ items (partial answers like 2/3 become ungradable). Ask for 1 item (1M) or 2 items (0.5+0.5M), or allocate 3 marks."
        )
        return errs
    # Check explicit '(1 mark)' sub-parts inside multi-mark questions (e.g., "(a) Name three states... (1 mark)")
    for segment in re.split(r"\([a-e]\)|\(\s*[ivx]+\s*\)", question_text, flags=re.I):
        if re.search(r"\(\s*1\s*marks?\s*\)", segment, re.I) and _UNFAIR_1M_ITEMS_RE.search(segment):
            errs.append(
                f"Q{q_num}: a (1 mark) sub-part asks for 3+ items (e.g. 3 states for 1 mark). Change to 1 item for 1 mark or give 3 marks (1 mark each)."
            )
            break
    return errs


def validate_cbse_paper_blueprint(
    paper: CbseQuestionPaperDocument,
    expected_total_marks: int,
) -> list[str]:
    """Verify CBSE / coaching paper counts, section totals, internal choices, and step-marks math."""
    errors: list[str] = []
    try:
        bp = get_paper_blueprint(expected_total_marks)
    except ValueError as exc:
        return [str(exc)]
    if paper.paper_metadata.total_marks != bp["total_marks"]:
        errors.append(
            f"paper_metadata.total_marks={paper.paper_metadata.total_marks} != {bp['total_marks']}"
        )

    bp_sections = {s["section_id"]: s for s in bp["sections"]}
    paper_sections = {s.section_id: s for s in paper.sections}

    if set(paper_sections.keys()) != set(bp_sections.keys()):
        errors.append(
            f"Section IDs mismatch: got {sorted(paper_sections.keys())}, expected {sorted(bp_sections.keys())}"
        )
        return errors

    computed_total = 0.0
    total_questions = 0

    for sec_id, bp_sec in bp_sections.items():
        sec = paper_sections[sec_id]
        if _LEGACY_PAPER_BANNER_RE.search(sec.section_title):
            errors.append(
                f"Section {sec_id}: remove 'Very Short Answer / Short Answer / Long Answer Questions' label from section_title"
            )
        if len(sec.questions) != bp_sec["question_count"]:
            errors.append(
                f"Section {sec_id}: got {len(sec.questions)} questions, expected {bp_sec['question_count']}"
            )

        sec_sum = sum(q.marks for q in sec.questions)
        if not math.isclose(sec_sum, bp_sec["section_total_marks"], abs_tol=1e-6):
            errors.append(
                f"Section {sec_id}: question marks sum to {sec_sum}, expected {bp_sec['section_total_marks']}"
            )

        if sec.section_total_marks != bp_sec["section_total_marks"]:
            errors.append(
                f"Section {sec_id}: section_total_marks={sec.section_total_marks}, expected {bp_sec['section_total_marks']}"
            )

        if "internal_choices_count" in bp_sec:
            choices = sum(1 for q in sec.questions if q.has_internal_choice)
            if choices != bp_sec["internal_choices_count"]:
                errors.append(
                    f"Section {sec_id}: internal choices={choices}, expected {bp_sec['internal_choices_count']}"
                )

        for q in sec.questions:
            total_questions += 1
            computed_total += q.marks
            errors.extend(
                _check_cbse_mark_to_item_fairness(
                    q.question_number, q.question_text_latex, q.marks, q.question_type
                )
            )
            if q.has_internal_choice and q.or_alternative:
                errors.extend(
                    _check_cbse_mark_to_item_fairness(
                        q.question_number,
                        q.or_alternative.question_text_latex,
                        q.marks,
                        q.question_type,
                    )
                )

            if q.question_type == "CASE_STUDY":
                if not q.case_study_sub_questions:
                    errors.append(f"Q{q.question_number}: CASE_STUDY missing case_study_sub_questions")
                else:
                    sub_sum = sum(sq.marks for sq in q.case_study_sub_questions)
                    if not math.isclose(sub_sum, q.marks, abs_tol=1e-6):
                        errors.append(
                            f"Q{q.question_number}: case-study sub-question marks sum to {sub_sum} != {q.marks}"
                        )
                    for sq in q.case_study_sub_questions:
                        step_sum = sum(st.marks_awarded for st in sq.marking_scheme.steps)
                        if not math.isclose(step_sum, sq.marks, abs_tol=1e-6):
                            errors.append(
                                f"Q{q.question_number}{sq.sub_label}: marking steps sum to {step_sum} != {sq.marks}"
                            )
                        if sq.has_internal_choice:
                            if not sq.or_alternative:
                                errors.append(
                                    f"Q{q.question_number}{sq.sub_label}: has_internal_choice=True but or_alternative is None"
                                )
                            else:
                                or_sum = sum(
                                    st.marks_awarded for st in sq.or_alternative.marking_scheme.steps
                                )
                                if not math.isclose(or_sum, sq.marks, abs_tol=1e-6):
                                    errors.append(
                                        f"Q{q.question_number}{sq.sub_label} OR: marking steps sum to {or_sum} != {sq.marks}"
                                    )
            else:
                if not q.marking_scheme:
                    errors.append(f"Q{q.question_number}: missing marking_scheme")
                else:
                    step_sum = sum(st.marks_awarded for st in q.marking_scheme.steps)
                    if not math.isclose(step_sum, q.marks, abs_tol=1e-6):
                        errors.append(
                            f"Q{q.question_number}: marking steps sum to {step_sum} != {q.marks}"
                        )
                if q.has_internal_choice:
                    if not q.or_alternative:
                        errors.append(
                            f"Q{q.question_number}: has_internal_choice=True but or_alternative is None"
                        )
                    else:
                        or_sum = sum(
                            st.marks_awarded for st in q.or_alternative.marking_scheme.steps
                        )
                        if not math.isclose(or_sum, q.marks, abs_tol=1e-6):
                            errors.append(
                                f"Q{q.question_number} OR: marking steps sum to {or_sum} != {q.marks}"
                            )

    if not math.isclose(computed_total, bp["total_marks"], abs_tol=1e-6):
        errors.append(f"Paper total marks={computed_total} != {bp['total_marks']}")
    if total_questions != bp["total_questions"]:
        errors.append(f"Total questions={total_questions} != {bp['total_questions']}")

    return errors


def validate_school_notes(doc: SchoolNotesDocument) -> list[str]:
    """Verify mandatory sub-topic depth, check questions, summary slides, and non-stub answers."""
    errors: list[str] = []
    if not (2 <= len(doc.summary_slides) <= 3):
        errors.append(f"summary_slides must contain 2-3 slides, got {len(doc.summary_slides)}")

    for topic in doc.topics:
        for sub in topic.subtopics:
            if len(sub.beginner_explanation.strip()) < 35:
                errors.append(
                    f"Subtopic '{sub.subtopic_title}' beginner_explanation is too brief; teach from zero to board mastery"
                )
            if len(sub.core_concepts) < 2:
                errors.append(
                    f"Subtopic '{sub.subtopic_title}' must include at least 2 complete core_concepts"
                )
            if len(sub.subtopic_questions) < 1:
                errors.append(
                    f"Subtopic '{sub.subtopic_title}' must include at least 1 subtopic_question"
                )
            for sq in sub.subtopic_questions:
                if _PLACEHOLDER_CODE_RE.search(sq.answer_text) or len(sq.answer_text.strip()) < 15:
                    errors.append(
                        f"Subtopic '{sub.subtopic_title}' has incomplete/placeholder answer_text"
                    )

    marks_present = {q.marks for q in doc.mixed_practice_questions}
    if len(marks_present) < 2:
        errors.append(
            "mixed_practice_questions must cover multiple mark values across 2, 3, 4, and 5 marks"
        )
    for mpq in doc.mixed_practice_questions:
        if _PLACEHOLDER_CODE_RE.search(mpq.model_answer) or len(mpq.model_answer.strip()) < 15:
            errors.append(f"Mixed practice Q{mpq.q_no} needs a complete exam-ready model_answer")
    return errors


def _is_coding_college_doc(doc: CollegeNotesDocument) -> bool:
    if any(len(t.code_examples) > 0 for t in doc.topics):
        return True
    meta_text = f"{doc.module_metadata.subject_domain} {doc.module_metadata.unit_title}".lower()
    if any(tok in meta_text for tok in _CODING_DOMAIN_MARKERS):
        return True
    sheet_text = " ".join(
        f"{item.topic_name} {item.subtopic_name}" for item in doc.syllabus_check_sheet
    ).lower()
    return any(tok in sheet_text for tok in _CODING_DOMAIN_MARKERS)


def validate_college_topic(
    topic: CollegeTopic,
    *,
    is_coding_unit: bool,
) -> list[str]:
    """Validate depth, working code completeness, derivations/numericals, Q&As, and slides for one topic."""
    errors: list[str] = []
    slide_count = len(topic.ppt_slides)
    if slide_count < 1:
        errors.append(
            f"College topic '{topic.topic_title}' must have at least 1 summary ppt_slide"
        )
    if topic.scope_size == "normal" and len(topic.detailed_theory_sections) < 2:
        errors.append(
            f"College topic '{topic.topic_title}' has scope_size='normal' and needs >= 2 detailed_theory_sections covering all subtopics (got {len(topic.detailed_theory_sections)})"
        )

    for sec in topic.detailed_theory_sections:
        if len(sec.explanation_latex.strip()) < 45 or _PLACEHOLDER_CODE_RE.search(sec.explanation_latex):
            errors.append(
                f"College topic '{topic.topic_title}' section '{sec.heading}' is too shallow or contains placeholders"
            )

    topic_surface = " ".join(
        [topic.topic_title] + [s.heading for s in topic.detailed_theory_sections]
    ).lower()
    needs_code = is_coding_unit and topic.scope_size == "normal" and (
        any(tok in topic_surface for tok in _CODE_IMPLEMENTATION_SUBJECT_MARKERS)
        or len(topic.code_examples) > 0
    )

    if needs_code and len(topic.code_examples) == 0:
        errors.append(
            f"Coding topic '{topic.topic_title}' is missing complete working code_examples for its algorithms/techniques"
        )

    # Check if topic names specific multi-word algorithms (e.g., "Heap Sort", "Quick Sort", "Shell Sort", "Merge Sort")
    # and require every named implementation to appear inside code_examples when topic needs code.
    if needs_code and topic.code_examples:
        named_algos = []
        for match in _ALGORITHM_LABEL_RE.finditer(topic_surface):
            phrase = re.sub(r"\s+", " ", match.group(1).strip().lower())
            if phrase.startswith(
                (
                    "external ",
                    "internal ",
                    "stability ",
                    "sorting ",
                    "searching ",
                    "direct ",
                    "iterative ",
                    "graphical ",
                    "analytical ",
                    "numerical ",
                    "standard ",
                    "conventional ",
                    "given ",
                    "general ",
                    "simple ",
                )
            ):
                continue
            named_algos.append(phrase)
        distinct_algos = list(dict.fromkeys(named_algos))
        combined_code_blob = "\n".join(
            f"{ex.title}\n{ex.code}" for ex in topic.code_examples
        ).lower()
        for algo in distinct_algos:
            head_tok = algo.split()[0]
            if len(head_tok) >= 4 and head_tok not in combined_code_blob:
                errors.append(
                    f"Coding topic '{topic.topic_title}' discusses '{algo.title()}' but has NO working code implementation for '{head_tok}' in code_examples"
                )

    for ex in topic.code_examples:
        errors.extend(
            _find_placeholder_issues(
                ex.code,
                f"Code '{ex.code_id}' ({ex.title}) in '{topic.topic_title}'",
            )
        )
        if "c" in (ex.language or "").lower() and "python" not in (ex.language or "").lower():
            from app.services.verification.code_runner import (
                check_cpp_syntax,
                is_cpp_code,
                lint_cpp_code,
            )

            if is_cpp_code(ex.language, ex.code):
                for lint_err in lint_cpp_code(ex.code, topic_context=topic_surface):
                    errors.append(f"Code '{ex.code_id}' ({ex.title}): {lint_err}")
                comp_ok, comp_err = check_cpp_syntax(ex.code, allow_missing_gpp=True)
                if not comp_ok:
                    errors.append(
                        f"Code '{ex.code_id}' ({ex.title}) failed C++ g++ compile check: {comp_err}"
                    )
        if len(ex.line_by_line_explanation) < 4:
            errors.append(
                f"Code '{ex.code_id}' ({ex.title}) in '{topic.topic_title}' needs >= 4 detailed line_by_line_explanation entries (got {len(ex.line_by_line_explanation)})"
            )
        if len((ex.dry_run_trace or "").strip()) < 35:
            errors.append(
                f"Code '{ex.code_id}' ({ex.title}) in '{topic.topic_title}' needs a real step-by-step dry_run_trace"
            )

    if (
        topic.scope_size == "normal"
        and any(tok in topic_surface for tok in _QUANT_TOPIC_MARKERS)
        and len(topic.derivations) == 0
        and len(topic.solved_numericals) == 0
    ):
        errors.append(
            f"Quantitative/algorithmic topic '{topic.topic_title}' needs at least 1 step-by-step solved_numerical or derivation (do not skip numericals or complexity/method derivations)"
        )

    # Conceptual & subtopic completeness guards for Numerical Methods / ODEs / PDEs
    solved_corpus = " ".join(
        f"{n.problem_statement_latex} {n.final_answer_latex} "
        + " ".join(f"{s.step_heading} {s.calculation_latex}" for s in n.solution_steps)
        for n in topic.solved_numericals
    ).lower()
    theory_corpus = " ".join(
        f"{s.heading} {s.explanation_latex}" for s in topic.detailed_theory_sections
    ).lower()
    if "milne" in topic_surface:
        if "milne" not in solved_corpus:
            errors.append(
                f"Topic '{topic.topic_title}' discusses Milne's method but lacks a complete solved_numerical for Milne"
            )
        if re.search(r"milne[^.]{0,120}\(\s*y_?0\s*,\s*y_?1\s*,\s*y_?2\s*\)", theory_corpus + " " + solved_corpus):
            errors.append(
                f"Topic '{topic.topic_title}' wrongly lists Milne starting values as (y_0, y_1, y_2); must use (y_1, y_2, y_3) since y_0 is already given"
            )
    if "adams" in topic_surface and "adams" not in solved_corpus:
        errors.append(
            f"Topic '{topic.topic_title}' discusses Adams-Bashforth/Moulton but lacks a complete solved_numerical for Adams"
        )
    if any(tok in topic_surface for tok in ("partial differential", "pde", "elliptic", "hyperbolic", "parabolic")):
        if ("elliptic" in topic_surface or "laplace" in topic_surface) and not any(
            k in solved_corpus for k in ("laplace", "elliptic", "liebmann", "5-point", "five-point")
        ):
            errors.append(
                f"PDE topic '{topic.topic_title}' lists Elliptic/Laplace equation but has NO solved_numerical for Laplace/Liebmann"
            )
        if ("hyperbolic" in topic_surface or "wave equation" in topic_surface) and not any(
            k in solved_corpus for k in ("wave", "hyperbolic")
        ):
            errors.append(
                f"PDE topic '{topic.topic_title}' lists Hyperbolic/Wave equation but has NO solved_numerical for 1D Wave equation"
            )

    diffs = {pq.difficulty for pq in topic.practice_questions}
    missing = {"Basic", "Medium", "Hard"} - diffs
    if missing:
        errors.append(
            f"College topic '{topic.topic_title}' practice_questions must include Basic, Medium, and Hard questions (missing: {', '.join(sorted(missing))})"
        )
    for idx, pq in enumerate(topic.practice_questions, start=1):
        if len(pq.model_answer_latex.strip()) < 25 or _PLACEHOLDER_CODE_RE.search(pq.model_answer_latex):
            errors.append(
                f"College topic '{topic.topic_title}' practice_questions[{idx}] needs a complete solution instead of a stub"
            )

    return errors


def find_sparse_college_topics(doc: CollegeNotesDocument) -> dict[int, list[str]]:
    """Return {topic_index: [error_messages]} for every CollegeTopic failing strict quality validation."""
    is_coding = _is_coding_college_doc(doc)
    sparse: dict[int, list[str]] = {}
    for idx, topic in enumerate(doc.topics):
        errs = validate_college_topic(topic, is_coding_unit=is_coding)
        if errs:
            sparse[idx] = errs
    return sparse


def _missing_syllabus_items(doc: CollegeNotesDocument) -> list[str]:
    corpus = " ".join(
        [
            t.topic_title
            + " "
            + " ".join(f"{s.heading} {s.explanation_latex}" for s in t.detailed_theory_sections)
            + " "
            + " ".join(f"{c.title} {c.code}" for c in t.code_examples)
            + " "
            + " ".join(d.title for d in t.derivations)
            + " "
            + " ".join(n.problem_statement_latex for n in t.solved_numericals)
            for t in doc.topics
        ]
    ).lower()
    corpus_tokens = set(re.findall(r"[a-z0-9]+", corpus))
    errors: list[str] = []
    for item in doc.syllabus_check_sheet:
        tokens = [
            tok
            for tok in re.findall(r"[a-z0-9]+", item.subtopic_name.lower())
            if len(tok) >= 4 and tok not in _STOP_WORDS
        ]
        if not tokens:
            continue
        if not any(tok in corpus_tokens for tok in tokens):
            errors.append(
                f"Syllabus item '{item.subtopic_name}' from syllabus_check_sheet is not covered inside any topic's theory/code/numericals"
            )
    return errors


def validate_college_notes(
    doc: CollegeNotesDocument,
    *,
    source_syllabus_text: str | None = None,
) -> list[str]:
    """Verify syllabus check-sheet completeness, strict unit boundary, zero-placeholder code, derivations/numericals, Q&A tiers, and slides."""
    from app.services.llm.syllabus_scope import (
        find_missing_syllabus_subtopics,
        is_topic_on_syllabus,
    )

    errors: list[str] = []
    if not doc.syllabus_check_sheet:
        errors.append("syllabus_check_sheet must not be empty")

    for topic_errs in find_sparse_college_topics(doc).values():
        errors.extend(topic_errs)

    errors.extend(_missing_syllabus_items(doc))

    if source_syllabus_text and len(source_syllabus_text.strip()) >= 15:
        for topic in doc.topics:
            if not is_topic_on_syllabus(topic, source_syllabus_text):
                errors.append(
                    f"Off-syllabus topic '{topic.topic_title}' falls outside the student's entered syllabus/unit; remove off-syllabus chapters."
                )
        for missing_sub in find_missing_syllabus_subtopics(doc, source_syllabus_text):
            errors.append(
                f"Missing requested syllabus subtopic '{missing_sub}' — teach it with explanation, numerical/derivation, code (if applicable), and Q&A."
            )

    return errors


def validate_cheat_sheet(doc: CheatSheetDocument) -> list[str]:
    errors: list[str] = []
    if doc.language != "Simple English":
        errors.append("CheatSheetDocument.language must be 'Simple English'")
    if doc.aspect_ratio not in ("A4", "9:16"):
        errors.append("CheatSheetDocument.aspect_ratio must be 'A4' or '9:16'")
    for block in doc.code_syntax_blocks:
        if _PLACEHOLDER_CODE_RE.search(block.syntax_snippet):
            errors.append(f"Cheat sheet code block '{block.title}' contains placeholder comments")
    return errors


def validate_assignment_solutions(doc: AssignmentSolutionDocument) -> list[str]:
    errors: list[str] = []
    if not doc.questions:
        errors.append("questions must contain at least 1 solved question")
    for q in doc.questions:
        if not q.answer_points:
            errors.append(f"{q.question_number}: answer_points cannot be empty")
        if not q.final_answer.strip():
            errors.append(f"{q.question_number}: final_answer cannot be empty")
    return errors

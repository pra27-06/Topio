"""Tests for systemic anti-placeholder validation, coverage checks, and parallel topic enrichment."""

from __future__ import annotations

import copy
import json
from types import SimpleNamespace

import pytest

from app.core.config import Settings
from app.schemas.cheatsheet import CheatSheetDocument
from app.schemas.college_notes import CollegeNotesDocument
from app.schemas.common import ClassBand, OutputKind
from app.services.llm.gemini_client import GeminiLLMClient, _thinking_config_for_model
from app.services.llm.normalizer import normalize_and_validate
from app.services.llm.router import LLMRouter, RouterRequest
from app.services.llm.validators import (
    find_sparse_college_topics,
    validate_cheat_sheet,
    validate_college_notes,
)
from google.genai import types


def _complete_code_example(code_id: str, title: str, code: str) -> dict:
    return {
        "code_id": code_id,
        "title": title,
        "language": "C++",
        "prerequisite_terms": [{"term": "Pivot / Divide", "simple_meaning": "Element or midpoint splitting array."}],
        "code": code,
        "line_by_line_explanation": [
            {"line_or_part": "Line 1", "simple_explanation": "Include iostream header for standard I/O."},
            {"line_or_part": "Loop / condition", "simple_explanation": "Compare indices and partition/merge subranges."},
            {"line_or_part": "Swap / update", "simple_explanation": "Place elements into sorted positions iteratively."},
            {"line_or_part": "Recursion / return", "simple_explanation": "Recurse on left and right subarrays cleanly."},
        ],
        "dry_run_trace": "Pass 1: [34, 54, 12] -> pivot swaps produce [12, 34, 54]. Pass 2: subarrays base-case.",
        "sample_input_output": "Input: 34 54 12 -> Output: 12 34 54",
    }


def _complete_college_topic(topic_id: str = "TOP-01", title: str = "Quick Sort & Bubble Sort") -> dict:
    return {
        "topic_id": topic_id,
        "topic_title": title,
        "scope_size": "normal",
        "zero_to_hero_intuition": "Sorting arranges unordered records cleanly for fast retrieval.",
        "textbook_definition": "Sorting orders elements monotonically based on a key comparison relation.",
        "key_terms_glossary": [{"term": "Pivot", "simple_meaning": "Reference key used in partition."}],
        "detailed_theory_sections": [
            {
                "heading": "Bubble Sort Working",
                "explanation_latex": "Repeatedly compares adjacent elements and swaps out-of-order pairs per pass.",
                "key_points": ["Stable", "In-place $O(1)$ space"],
            },
            {
                "heading": "Quick Sort Partitioning",
                "explanation_latex": "Selects a pivot and places smaller keys left and larger keys right in $O(n)$.",
                "key_points": ["Divide and Conquer", "Average $O(n \\log n)$"],
            },
            {
                "heading": "Complexity Comparison",
                "explanation_latex": "Bubble Sort takes $\\Theta(n^2)$ swaps whereas Quick Sort averages $O(n \\log n)$.",
                "key_points": ["Best vs worst case pivot choice"],
            },
        ],
        "diagram": None,
        "derivations": [
            {
                "derivation_id": "DRV-01",
                "title": "Average Case Time Recurrence",
                "goal_statement": "Solve $T(n) = 2T(n/2) + n$",
                "assumptions_and_boundary_conditions": ["$T(1) = c$"],
                "starting_equation_latex": "$$T(n) = 2T(n/2) + n$$",
                "steps": [
                    {
                        "step_number": 1,
                        "step_heading": "Expand recurrence",
                        "operation_applied": "Substitute $T(n/2)$",
                        "identity_or_theorem_used": "Master Theorem Case 2",
                        "explanation": "Work across $\\log_2 n$ levels sums to $n \\log_2 n$.",
                        "equation_latex": "$$T(n) = \\Theta(n \\log n)$$",
                    }
                ],
                "final_result_latex": "$$T(n) = \\Theta(n \\log n)$$",
            }
        ],
        "solved_numericals": [],
        "code_examples": [
            _complete_code_example(
                "CODE-01",
                "Bubble Sort Implementation",
                "#include <iostream>\nusing namespace std;\nvoid bubbleSort(int a[], int n) {\n  for (int i = 0; i < n - 1; i++) {\n    for (int j = 0; j < n - i - 1; j++) {\n      if (a[j] > a[j + 1]) swap(a[j], a[j + 1]);\n    }\n  }\n}\n",
            ),
            _complete_code_example(
                "CODE-02",
                "Quick Sort Partition and Sort",
                "#include <iostream>\nusing namespace std;\nint partition(int a[], int l, int h) {\n  int p = a[h], i = l - 1;\n  for (int j = l; j < h; j++) if (a[j] < p) swap(a[++i], a[j]);\n  swap(a[i + 1], a[h]);\n  return i + 1;\n}\nvoid quickSort(int a[], int l, int h) {\n  if (l < h) { int pi = partition(a, l, h); quickSort(a, l, pi - 1); quickSort(a, pi + 1, h); }\n}\n",
            ),
        ],
        "practice_questions": [
            {"difficulty": "Basic", "question_text_latex": "Define stability in sorting.", "model_answer_latex": "A stable sort preserves relative order of equal keys across sorting passes cleanly.", "marking_points": ["Equal keys preserved"]},
            {"difficulty": "Medium", "question_text_latex": "Trace Bubble Sort on [5, 1, 4, 2].", "model_answer_latex": "Pass 1: [1, 4, 2, 5]; Pass 2: [1, 2, 4, 5]; early stop after zero swaps.", "marking_points": ["Pass states"]},
            {"difficulty": "Hard", "question_text_latex": "When does Quick Sort hit $O(n^2)$?", "model_answer_latex": "Sorted or reverse-sorted input with end-element pivot causes unbalanced $(n-1)$ partitions.", "marking_points": ["Skewed partition"]},
        ],
        "comparison_tables": [],
        "exam_writing_tip": "Always draw the partition swap table before complexity formulas.",
        "ppt_slides": [
            {"slide_number_in_topic": 1, "slide_title": "Bubble Sort", "slide_layout": "CONCEPT_BULLETS", "bullets": ["Adjacent comparison swaps", "O(n^2) worst case"]},
            {"slide_number_in_topic": 2, "slide_title": "Quick Sort", "slide_layout": "EQUATION_FOCUS", "bullets": ["Divide and conquer partitioning", "Average O(n log n)"]},
        ],
    }


def test_validator_catches_placeholder_code_even_in_7_topic_unit():
    base_topic = _complete_college_topic("TOP-05", "Merge Sort & External Sort")
    base_topic["code_examples"] = [
        {
            "code_id": "CODE-05",
            "title": "Merge Sort",
            "language": "C++",
            "prerequisite_terms": [],
            "code": "#include <iostream>\nvoid merge(int a[], int l, int m, int r) {\n  // Merging logic placeholder\n}\n",
            "line_by_line_explanation": [
                {"line_or_part": "Line 1", "simple_explanation": "Header"},
                {"line_or_part": "Line 2", "simple_explanation": "Function"},
            ],
            "dry_run_trace": "Output",
            "sample_input_output": "1 2 3",
        }
    ]
    topics = [_complete_college_topic(f"TOP-0{i}", f"Bubble Sort Part {i}") for i in range(1, 7)]
    topics.append(base_topic)

    doc = CollegeNotesDocument.model_validate(
        {
            "module_metadata": {
                "unit_title": "Unit 3: Sorting, Searching & Hashing",
                "subject_domain": "Data Structures",
                "language_mode": "Formal English",
                "estimated_study_time_minutes": 90,
                "formula_cheat_sheet": [],
            },
            "syllabus_check_sheet": [
                {"item_id": "CHK-01", "topic_name": "Exchange Sorts", "subtopic_name": "Quick Sort", "scope_size": "normal", "exam_priority": "High"},
                {"item_id": "CHK-02", "topic_name": "Merge", "subtopic_name": "Merge Sort", "scope_size": "normal", "exam_priority": "High"},
            ],
            "topics": topics,
            "possible_university_exam_questions": [
                {"question_number": 1, "marks": 5, "topic_covered": "Merge Sort", "question_text_latex": "Explain Merge Sort with trace.", "expected_length_pages": "1.5 pages", "answer_structure_hints": ["Code + recurrence"]}
            ],
        }
    )

    errors = validate_college_notes(doc)
    joined = "\n".join(errors)
    assert "placeholder" in joined.lower()
    assert ">= 4 detailed line_by_line_explanation" in joined
    assert "dry_run_trace" in joined
    sparse = find_sparse_college_topics(doc)
    assert 6 in sparse


def test_validator_catches_missing_named_algorithm_in_bundled_topic():
    topic = _complete_college_topic("TOP-02", "Selection Sorts: Straight Selection & Heap Sort")
    topic["code_examples"] = [
        _complete_code_example(
            "CODE-01",
            "Straight Selection Sort",
            "#include <iostream>\nvoid selectionSort(int a[], int n) {\n  for (int i = 0; i < n; i++) {\n    int m = i;\n    for (int j = i + 1; j < n; j++) if (a[j] < a[m]) m = j;\n    std::swap(a[i], a[m]);\n  }\n}\n",
        )
    ]
    doc = CollegeNotesDocument.model_validate(
        {
            "module_metadata": {
                "unit_title": "Data Structures",
                "subject_domain": "Computer Science",
                "language_mode": "Formal English",
                "estimated_study_time_minutes": 60,
                "formula_cheat_sheet": [],
            },
            "syllabus_check_sheet": [
                {"item_id": "CHK-01", "topic_name": "Selection", "subtopic_name": "Selection Sort", "scope_size": "normal", "exam_priority": "High"}
            ],
            "topics": [topic],
            "possible_university_exam_questions": [
                {"question_number": 1, "marks": 5, "topic_covered": "Heap Sort", "question_text_latex": "Write Heap Sort algorithm.", "expected_length_pages": "1.5 pages", "answer_structure_hints": ["heapify + heapSort"]}
            ],
        }
    )
    errors = validate_college_notes(doc)
    assert any("Heap Sort" in e and "heap" in e.lower() for e in errors)


def test_gemini3_uses_low_thinking_for_large_outputs_and_minimal_for_chat():
    cfg_large = types.GenerateContentConfig(max_output_tokens=65536)
    cfg_chat = types.GenerateContentConfig(max_output_tokens=4096)
    assert _thinking_config_for_model("gemini-3-flash-preview", cfg_large).thinking_config.thinking_level == "LOW"
    assert _thinking_config_for_model("gemini-3-flash-preview", cfg_chat).thinking_config.thinking_level == "MINIMAL"


@pytest.mark.asyncio
async def test_router_enriches_only_sparse_college_topics_in_parallel():
    broken_topic = _complete_college_topic("TOP-02", "Shell Sort & Insertion Sort")
    broken_topic["code_examples"] = []  # Sparse coding topic!
    broken_topic["derivations"] = []

    good_topic = _complete_college_topic("TOP-01", "Bubble Sort & Quick Sort")
    repaired_topic = _complete_college_topic("TOP-02", "Shell Sort & Insertion Sort")
    repaired_topic["detailed_theory_sections"] = [
        {
            "heading": "Insertion Sort Working",
            "explanation_latex": "Inserts each key from the unsorted prefix into its sorted position iteratively.",
            "key_points": ["Adaptive", "Best case $O(n)$"],
        },
        {
            "heading": "Shell Sort Gap Sequencing",
            "explanation_latex": "Compares and shifts elements at diminishing gaps $g = n/2, n/4, \\dots, 1$ before final insertion.",
            "key_points": ["Diminishing increment sort", "Beats $O(n^2)$ swaps"],
        },
        {
            "heading": "Shell vs Insertion Complexity",
            "explanation_latex": "Shell Sort reduces long-distance inversions rapidly compared to adjacent-only swaps.",
            "key_points": ["Sub-quadratic practical performance"],
        },
    ]
    repaired_topic["code_examples"] = [
        _complete_code_example(
            "CODE-03",
            "Insertion Sort",
            "#include <iostream>\nvoid insertionSort(int a[], int n) {\n  for (int i = 1; i < n; i++) {\n    int k = a[i], j = i - 1;\n    while (j >= 0 && a[j] > k) { a[j + 1] = a[j]; j--; }\n    a[j + 1] = k;\n  }\n}\n",
        ),
        _complete_code_example(
            "CODE-04",
            "Shell Sort",
            "#include <iostream>\nvoid shellSort(int a[], int n) {\n  for (int g = n / 2; g > 0; g /= 2)\n    for (int i = g; i < n; i++) {\n      int t = a[i], j = i;\n      while (j >= g && a[j - g] > t) { a[j] = a[j - g]; j -= g; }\n      a[j] = t;\n    }\n}\n",
        ),
    ]

    full_doc = {
        "module_metadata": {
            "unit_title": "Data Structures Sorting",
            "subject_domain": "Computer Science",
            "language_mode": "Formal English",
            "estimated_study_time_minutes": 60,
            "formula_cheat_sheet": [],
        },
        "syllabus_check_sheet": [
            {"item_id": "CHK-01", "topic_name": "Bubble & Quick", "subtopic_name": "Quick Sort", "scope_size": "normal", "exam_priority": "High"},
            {"item_id": "CHK-02", "topic_name": "Shell & Insertion", "subtopic_name": "Shell Sort", "scope_size": "normal", "exam_priority": "High"},
        ],
        "topics": [good_topic, broken_topic],
        "possible_university_exam_questions": [
            {"question_number": 1, "marks": 5, "topic_covered": "Sorting", "question_text_latex": "Compare Quick vs Shell sort.", "expected_length_pages": "1.5 pages", "answer_structure_hints": ["Complexity + Code"]}
        ],
    }

    responses = [json.dumps(full_doc), json.dumps(repaired_topic)]

    class _FakeGenAI:
        def __init__(self):
            self.calls = 0

        @property
        def aio(self):
            outer = self

            class _Models:
                async def generate_content(self, **_kwargs):
                    idx = outer.calls
                    outer.calls += 1
                    return SimpleNamespace(text=responses[idx])

            return SimpleNamespace(models=_Models())

    fake_ai = _FakeGenAI()
    gem = GeminiLLMClient(client=fake_ai, model="gemini-3-flash-preview")
    router = LLMRouter(gemini_client=gem, settings=Settings(llm_provider_mode="gemini_only"))

    result, _ = await router.generate(
        RouterRequest(
            output_kind=OutputKind.COLLEGE_NOTES,
            class_level=None,
            class_band=ClassBand.COLLEGE,
            subject="Data Structures",
            language="Formal English",
            chapters=[],
            combined_text="Bubble, Quick, Insertion, Shell Sort",
            available_pdf_diagrams=[],
        )
    )
    assert fake_ai.calls == 2  # Pass 1 + 1 single-topic enrichment (NOT full re-generation!)
    assert len(result.topics[1].code_examples) == 2


def test_college_cheatsheet_accepts_long_dsu_graph_code_syntax_blocks():
    long_dsu_code = (
        "struct DSU {\n"
        "  vector<int> parent, rank;\n"
        "  DSU(int n) : parent(n), rank(n, 0) { iota(parent.begin(), parent.end(), 0); }\n"
        "  int find(int x) { return parent[x] == x ? x : parent[x] = find(parent[x]); }\n"
        "  bool unite(int a, int b) {\n"
        "    a = find(a); b = find(b);\n"
        "    if (a == b) return false;\n"
        "    if (rank[a] < rank[b]) swap(a, b);\n"
        "    parent[b] = a;\n"
        "    if (rank[a] == rank[b]) rank[a]++;\n"
        "    return true;\n"
        "  }\n"
        "}; // Path compression + union by rank keeps amortized time nearly constant O(alpha(n))"
    )
    assert len(long_dsu_code) > 420
    raw = {
        "doc_type": "cheat_sheet",
        "aspect_ratio": "A4",
        "language": "Simple English",
        "title": "Graphs, DSU, MST & Shortest Paths Cheat Sheet",
        "subject": "Data Structures",
        "class_band": "college",
        "topic_revisions": [
            {"topic_name": "Disjoint Set Union", "summary_points": ["Path compression", "Union by rank"], "key_equation_or_flow": "find(x) -> O(alpha(n))"}
        ],
        "code_syntax_blocks": [
            {
                "title": "DSU (Union-Find with Path Compression)",
                "language": "C++",
                "syntax_snippet": long_dsu_code,
                "purpose_note": "Cycle detection and Kruskal MST component merging in O(alpha(n)) amortized time.",
            }
        ],
        "key_definitions": [
            {"term": "MST", "concise_definition": "Subgraph connecting all vertices with minimum total edge weight."},
            {"term": "BFS", "concise_definition": "Queue-based level order graph traversal finding unweighted shortest paths."},
        ],
        "high_yield_points": [
            "Kruskal sorts edges and uses DSU to avoid cycles.",
            "Dijkstra requires non-negative edge weights.",
            "Bellman-Ford detects negative weight cycles.",
        ],
    }
    doc = normalize_and_validate(json.dumps(raw), CheatSheetDocument)
    assert doc.code_syntax_blocks[0].syntax_snippet.startswith("struct DSU")
    assert validate_cheat_sheet(doc) == []


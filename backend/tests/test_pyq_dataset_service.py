"""Unit tests for Supabase PYQ dataset chapter filtering, difficulty calibration, and PDF ingestion."""

from __future__ import annotations

import fitz
import pytest

from app.services.pyq_dataset_service import (
    fetch_dataset_pyq_exemplars,
    ingest_pyq_pdf_bytes,
    parse_pyq_pdf_bytes,
)


class _FakeResponse:
    def __init__(self, data):
        self.data = data


class _FakeQuery:
    def __init__(self, rows: list[dict], upsert_sink: list[list[dict]]):
        self._rows = list(rows)
        self._upsert_sink = upsert_sink
        self._filters: dict[str, object] = {}
        self._in_filters: dict[str, set[object]] = {}
        self._limit = 100

    def select(self, *_args, **_kwargs):
        return self

    def eq(self, col: str, val: object):
        self._filters[col] = val
        return self

    def in_(self, col: str, vals: list[object]):
        self._in_filters[col] = set(vals)
        return self

    def order(self, col: str, desc: bool = False):
        self._rows.sort(key=lambda r: r.get(col) or 0, reverse=desc)
        return self

    def limit(self, n: int):
        self._limit = n
        return self

    def upsert(self, records: list[dict], on_conflict: str = "content_hash"):
        self._upsert_sink.append(records)
        return self

    def execute(self):
        filtered = []
        for row in self._rows:
            if any(row.get(k) != v for k, v in self._filters.items()):
                continue
            if any(row.get(k) not in vals for k, vals in self._in_filters.items()):
                continue
            filtered.append(row)
        return _FakeResponse(filtered[: self._limit])


class _FakeSupabaseClient:
    def __init__(self, rows: list[dict]):
        self.rows = rows
        self.upserted_batches: list[list[dict]] = []

    def table(self, name: str):
        assert name == "pyq_questions"
        return _FakeQuery(self.rows, self.upserted_batches)


def _sample_pyq_pdf_bytes() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    text = (
        "SECTION A\n"
        "1. Define Ohm's law.\n"
        "2. In an experiment on light reflection and refraction using a convex lens and concave mirror, "
        "(a) calculate the effective focal length when combined and (b) draw a ray diagram to justify "
        "why image inversion occurs for object distance 15 cm [5 marks]\n"
        "3. Assertion (A): Carbon forms covalent bonds in ethanol to ethanoic acid conversion. "
        "Reason (R): Explain why balanced chemical oxidation uses alkaline KMnO4. [3 marks]\n"
    )
    page.insert_textbox((40, 40, 550, 750), text)
    raw = doc.tobytes()
    doc.close()
    return raw


def test_class_10_dataset_returns_only_hardest_chapter_matched_pyqs():
    rows = [
        {
            "class_level": 10,
            "subject_key": "science",
            "chapter_name": "Light - Reflection and Refraction",
            "chapter_key": "light reflection and refraction",
            "source_label": "CBSE 2024 Q34",
            "marks": 5,
            "question_type": "Multi-Part HOTS",
            "question_text": "Combined convex lens and concave mirror focal length problem (i) calculate power (ii) draw ray diagram.",
            "hardness_score": 15,
        },
        {
            "class_level": 10,
            "subject_key": "science",
            "chapter_name": "Light - Reflection and Refraction",
            "chapter_key": "light reflection and refraction",
            "source_label": "CBSE 2023 Q12",
            "marks": 2,
            "question_type": "Short / Conceptual",
            "question_text": "State laws of reflection of light.",
            "hardness_score": 2,
        },
        {
            "class_level": 10,
            "subject_key": "science",
            "chapter_name": "Heredity",
            "chapter_key": "heredity",
            "source_label": "CBSE 2024 Q30",
            "marks": 4,
            "question_type": "Case-Based",
            "question_text": "In a dihybrid cross producing 1600 F2 seeds, calculate tall wrinkled ratio.",
            "hardness_score": 17,
        },
    ]
    client = _FakeSupabaseClient(rows)

    out = fetch_dataset_pyq_exemplars(
        class_level=10,
        subject="Science",
        chapter_names=["Light - Reflection and Refraction"],
        difficulty="Hard",
        supabase_client=client,
    )

    assert "SAVED CBSE CLASS 10 HARDEST CHAPTER-MATCHED PYQ DATASET" in out
    assert "Combined convex lens and concave mirror" in out
    assert "dihybrid cross" not in out  # strict chapter match excluded unselected Heredity chapter
    assert out.index("Rigor 15") < out.index("Rigor 2")  # hardest first


def test_class_8_calibrates_rigor_from_class_10_without_syllabus_leakage():
    rows = [
        {
            "class_level": 10,
            "subject_key": "science",
            "chapter_name": "Carbon and its Compounds",
            "chapter_key": "carbon and its compounds",
            "source_label": "CBSE 2024 Q36",
            "marks": 5,
            "question_type": "Multi-Part HOTS",
            "question_text": "Write IUPAC esterification reaction of ethanol with ethanoic acid.",
            "hardness_score": 14,
        }
    ]
    client = _FakeSupabaseClient(rows)

    out = fetch_dataset_pyq_exemplars(
        class_level=8,
        subject="Science",
        chapter_names=["Force and Pressure"],
        supabase_client=client,
    )

    assert "BOARD PYQ DIFFICULTY CALIBRATION FOR CLASS 8" in out
    assert "Benchmark: Class 10 Dataset" in out
    assert "Force and Pressure" in out
    assert "esterification" not in out  # must never leak Class 10 chapter content into Class 8!


def test_fetch_dataset_gracefully_returns_empty_when_unconfigured(monkeypatch):
    monkeypatch.setattr("app.services.pyq_dataset_service.get_supabase_admin", lambda: None)
    assert (
        fetch_dataset_pyq_exemplars(
            class_level=10,
            subject="Science",
            chapter_names=["Electricity"],
        )
        == ""
    )


def test_parse_and_ingest_pyq_pdf_tags_chapters_and_scores_hardness():
    pdf_bytes = _sample_pyq_pdf_bytes()
    chapters = [
        "Light - Reflection and Refraction",
        "Carbon and its Compounds",
        "Electricity",
    ]
    rows = parse_pyq_pdf_bytes(
        pdf_bytes,
        class_level=10,
        subject="Science",
        chapter_names=chapters,
        exam_year=2025,
        source_label="CBSE 2025 Set 1",
    )
    assert len(rows) >= 2
    assert rows[0]["hardness_score"] >= rows[-1]["hardness_score"]
    light_rows = [r for r in rows if "Light" in r["chapter_name"]]
    assert len(light_rows) == 1
    assert light_rows[0]["marks"] == 5
    assert light_rows[0]["is_board_benchmark"] is True

    fake_client = _FakeSupabaseClient([])
    res = ingest_pyq_pdf_bytes(
        pdf_bytes,
        class_level=10,
        subject="Science",
        chapter_names=chapters,
        exam_year=2025,
        supabase_client=fake_client,
    )
    assert res["parsed_count"] == len(rows)
    assert res["saved_count"] == len(rows)
    assert len(fake_client.upserted_batches) == 1

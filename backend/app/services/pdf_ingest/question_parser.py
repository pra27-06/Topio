"""Question-by-Question Gemini Vision Exam Parser & Printed-Diagram Cropper.

Reads Xerox-cleaned page images strictly in sequence (`Q1(a)` .. `Qn(...)`),
preserving exact expressions, data arrays, traversals, marks, and units while
cropping ONLY embedded printed diagrams (ignoring student pencil scribbles).
"""

from __future__ import annotations

import asyncio
import io
import json
import logging
from pathlib import Path
import re
from typing import Any

from PIL import Image
from pydantic import BaseModel, Field

from app.schemas.common import DiagramAsset, DiagramSourceType
from app.schemas.ingestion import PromptDiagramItem
from app.services.llm.normalizer import parse_llm_json

logger = logging.getLogger(__name__)


class ExtractedExamQuestion(BaseModel):
    question_number: str = Field(..., description="Exact label e.g. Q1(a), Q4(b)")
    unit: str = Field(default="General", description="Unit / section header e.g. Compulsory, Unit-I, Unit-II")
    marks: float = Field(default=0.0, ge=0.0, le=100.0)
    question_text: str = Field(..., min_length=2)
    topic_tag: str = Field(default="Core Concept")
    has_diagram: bool = False
    diagram_bbox: list[int] | None = Field(
        default=None,
        description="Optional normalized [ymin, xmin, ymax, xmax] (0..1000) of embedded PRINTED diagram.",
    )
    diagram_caption: str = Field(default="")
    page_number: int = Field(default=1, ge=1)
    diagram_id: str | None = None


class ParsedExamPaperPayload(BaseModel):
    exam_title: str = ""
    paper_code: str = ""
    subject_name: str = ""
    questions: list[ExtractedExamQuestion] = Field(default_factory=list)


_QUESTION_PARSER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["exam_title", "paper_code", "subject_name", "questions"],
    "properties": {
        "exam_title": {"type": "string"},
        "paper_code": {"type": "string"},
        "subject_name": {"type": "string"},
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "required": [
                    "question_number",
                    "unit",
                    "marks",
                    "question_text",
                    "topic_tag",
                    "has_diagram",
                    "diagram_bbox",
                    "diagram_caption",
                    "page_number",
                ],
                "properties": {
                    "question_number": {
                        "type": "string",
                        "description": "Exact question + subpart label in sequence, e.g. 'Q1(a)', 'Q1(b)', 'Q4(c)'.",
                    },
                    "unit": {
                        "type": "string",
                        "description": "Active exam section/unit, e.g. 'Compulsory', 'Unit-I', 'Unit-II', 'Section A'.",
                    },
                    "marks": {
                        "type": "number",
                        "description": "Exact marks printed on the right margin for this subpart (e.g. 2.5, 5, 7, 8).",
                    },
                    "question_text": {
                        "type": "string",
                        "description": "Verbatim question with clean LaTeX math, exact sequences, traversals, arrays, and expressions.",
                    },
                    "topic_tag": {
                        "type": "string",
                        "description": "Concise 2-5 word topic label, e.g. 'AVL Tree Rotations', 'B-Tree Deletion', 'Kruskal MST'.",
                    },
                    "has_diagram": {
                        "type": "boolean",
                        "description": "True ONLY if the printed question includes an embedded diagram/tree/graph/circuit.",
                    },
                    "diagram_bbox": {
                        "type": "array",
                        "nullable": True,
                        "description": "Normalized [ymin, xmin, ymax, xmax] integers 0..1000 framing ONLY the printed diagram, or null.",
                        "items": {"type": "integer"},
                    },
                    "diagram_caption": {"type": "string"},
                    "page_number": {"type": "integer"},
                },
            },
        },
    },
}

_PARSER_INSTRUCTION = (
    "You are Topio's Precision Exam Paper Vision Parser. Examine EVERY uploaded Xeroxed exam page in exact order (Page 1..N) "
    "and extract EVERY SINGLE QUESTION & SUB-QUESTION sequentially (`Q1(a)`, `Q1(b)`, ..., `Q9(b)`). "
    "Rules:\n"
    "1. NEVER skip any sub-question or unit! Read left-to-right, top-to-bottom across every page.\n"
    "2. Transcribe mathematical expressions, arrays/lists (e.g. `64, 1, 14, 26, 13, 110, 98, 85`), infix/postfix strings "
    "(`A + (B * C - (D / E ^ F) * G) * H`), tree traversals (`Preorder: F A E K C D H G B`), and graph weights with 100% accuracy.\n"
    "3. Track the active `unit` header (`Compulsory`, `Unit-I`, `Unit-II`, `Unit-III`, `Unit-IV`, or `Section A..E`). If a unit splits across pages (e.g. Q4(c) at top of Page 2 continues Unit-II), carry `Unit-II` cleanly!\n"
    "4. `has_diagram` + `diagram_bbox` [ymin, xmin, ymax, xmax] (scale 0..1000): crop ONLY clean PRINTED embedded diagrams (like a B-tree diagram or weighted graph). "
    "STRICTLY IGNORE handwritten student pencil/pen sketches, rough calculations, Exam Roll Numbers, checkmarks, circled letters, or hand-drawn trees at the margins/bottom of the page!"
)


def _crop_question_diagrams(
    *,
    questions: list[ExtractedExamQuestion],
    cleaned_page_images: list[tuple[int, bytes]],
    output_dir: Path,
    storage_prefix: str,
    pdf_index: int = 0,
) -> tuple[list[DiagramAsset], list[PromptDiagramItem]]:
    """Crop clean printed diagrams identified by Vision bounding boxes on Xeroxed pages."""
    page_img_map: dict[int, Image.Image] = {}
    for pno, raw_bytes in cleaned_page_images:
        try:
            page_img_map[pno] = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
        except Exception:
            continue

    output_dir.mkdir(parents=True, exist_ok=True)
    assets: list[DiagramAsset] = []
    prompt_items: list[PromptDiagramItem] = []

    for idx, q in enumerate(questions):
        if not q.has_diagram or not q.diagram_bbox or len(q.diagram_bbox) != 4:
            continue
        img = page_img_map.get(q.page_number)
        if img is None:
            continue

        ymin, xmin, ymax, xmax = q.diagram_bbox
        # Reject absurdly thin, huge full-page, or bottom-margin rough-work boxes
        if ymax <= ymin or xmax <= xmin:
            continue
        if (ymax - ymin) < 60 or (xmax - xmin) < 100 or ((ymax - ymin) > 780 and (xmax - xmin) > 850):
            continue

        w, h = img.size
        pad = 12
        left = max(0, int((xmin / 1000.0) * w) - pad)
        top = max(0, int((ymin / 1000.0) * h) - pad)
        right = min(w, int((xmax / 1000.0) * w) + pad)
        bottom = min(h, int((ymax / 1000.0) * h) + pad)
        if right - left < 60 or bottom - top < 45:
            continue

        cropped = img.crop((left, top, right, bottom))
        clean_qnum = re.sub(r"[^A-Za-z0-9]+", "_", q.question_number).strip("_").lower() or f"q_{idx + 1}"
        diag_id = f"xerox_{clean_qnum}"
        out_path = output_dir / f"{diag_id}.png"
        cropped.save(out_path, format="PNG", optimize=True)

        q.diagram_id = diag_id
        caption = (q.diagram_caption or f"{q.question_number} Printed Figure ({q.topic_tag})")[:220]
        assets.append(
            DiagramAsset(
                diagram_id=diag_id,
                source_type=DiagramSourceType.PDF_CROP,
                source_pdf_index=pdf_index,
                page_number=q.page_number,
                bbox=[float(left), float(top), float(right), float(bottom)],
                storage_path=f"{storage_prefix}/{diag_id}.png",
                width_px=cropped.width,
                height_px=cropped.height,
                ocr_caption=caption,
            )
        )
        prompt_items.append(
            PromptDiagramItem(
                id=diag_id,
                description=f"{q.question_number} ({q.unit}): {caption}",
            )
        )

    return assets, prompt_items


def format_questions_as_text(payload: ParsedExamPaperPayload) -> str:
    """Format sequential extracted questions into clean structured exam text for prompts."""
    if not payload.questions:
        return ""
    header_parts = [p for p in (payload.exam_title, payload.paper_code, payload.subject_name) if p]
    lines: list[str] = []
    if header_parts:
        lines.append("=== " + " · ".join(header_parts) + " ===")

    current_unit = None
    for q in payload.questions:
        if q.unit and q.unit != current_unit:
            current_unit = q.unit
            lines.append(f"\n[{current_unit}]")
        marks_str = (
            f"{int(q.marks)}" if abs(q.marks - round(q.marks)) < 1e-6 else f"{q.marks:g}"
        )
        diag_note = f" [Diagram: {q.diagram_id or q.diagram_caption or 'embedded figure'}]" if q.has_diagram else ""
        lines.append(
            f"{q.question_number} ({marks_str}M | {q.topic_tag}){diag_note}: {q.question_text}"
        )
    return "\n".join(lines).strip()


async def _parse_page_batch(
    *,
    batch: list[tuple[int, bytes]],
    filename: str,
    vision_client: Any,
    types_mod: Any,
) -> ParsedExamPaperPayload:
    contents: list[Any] = []
    for pno, img_bytes in batch:
        mime = "image/png" if img_bytes[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
        contents.append(f"--- Page {pno} of {filename} ---")
        contents.append(types_mod.Part.from_bytes(data=img_bytes, mime_type=mime))

    contents.append(
        f"Extract EVERY single question & sub-question shown on Page(s) {', '.join(str(p[0]) for p in batch)} "
        "in exact sequential order. Include printed diagrams' [ymin, xmin, ymax, xmax] (0..1000) while "
        "strictly ignoring student handwritten doodles/roll numbers. Set exact page_number for each question."
    )

    cfg = types_mod.GenerateContentConfig(
        system_instruction=_PARSER_INSTRUCTION,
        temperature=0.1,
        max_output_tokens=8192,
        response_mime_type="application/json",
        response_schema=_QUESTION_PARSER_SCHEMA,
        thinking_config=types_mod.ThinkingConfig(thinking_budget=512),
    )

    raw_text = await vision_client._call_gemini(contents=contents, config=cfg)
    raw_dict = parse_llm_json(raw_text)
    return ParsedExamPaperPayload.model_validate(raw_dict)


async def parse_questions_from_xerox_pages(
    *,
    cleaned_page_images: list[tuple[int, bytes]],
    filename: str,
    diagram_output_dir: Path,
    storage_prefix: str,
    vision_client: Any = None,
) -> tuple[ParsedExamPaperPayload, list[DiagramAsset], list[PromptDiagramItem]]:
    """Call Gemini Vision on crisp Xeroxed pages in fast parallel batches to parse Q1..Qn sequentially."""
    if not cleaned_page_images:
        return ParsedExamPaperPayload(), [], []

    if vision_client is None:
        from app.services.llm.gemini_client import GeminiLLMClient

        vision_client = GeminiLLMClient(request_timeout_seconds=22.0)

    from google.genai import types

    # Split multi-page papers into 2-page parallel batches so 6 pages parse in ~6-9s instead of timing out
    ordered_pages = sorted(cleaned_page_images, key=lambda item: item[0])
    batch_size = 2
    batches = [ordered_pages[i : i + batch_size] for i in range(0, len(ordered_pages), batch_size)]

    if len(batches) == 1:
        payload = await _parse_page_batch(
            batch=batches[0],
            filename=filename,
            vision_client=vision_client,
            types_mod=types,
        )
    else:
        sem = asyncio.Semaphore(4)

        async def _run_batch(b: list[tuple[int, bytes]]) -> ParsedExamPaperPayload:
            async with sem:
                return await _parse_page_batch(
                    batch=b,
                    filename=filename,
                    vision_client=vision_client,
                    types_mod=types,
                )

        batch_results = await asyncio.gather(*(_run_batch(b) for b in batches), return_exceptions=True)
        merged_title = ""
        merged_code = ""
        merged_subj = ""
        merged_questions: list[ExtractedExamQuestion] = []
        seen_keys: set[tuple[str, str]] = set()
        last_unit = "General"

        for b_idx, res in enumerate(batch_results):
            if isinstance(res, Exception):
                logger.warning("Vision batch %d/%d failed for %s: %s", b_idx + 1, len(batches), filename, res)
                continue
            if not merged_title and res.exam_title:
                merged_title = res.exam_title
            if not merged_code and res.paper_code:
                merged_code = res.paper_code
            if not merged_subj and res.subject_name:
                merged_subj = res.subject_name
            for q in res.questions:
                if q.unit and q.unit.lower() != "general":
                    last_unit = q.unit
                elif last_unit and (not q.unit or q.unit.lower() == "general"):
                    q.unit = last_unit
                dedup_key = (q.question_number.strip().lower(), q.question_text[:45].strip().lower())
                if dedup_key in seen_keys:
                    continue
                seen_keys.add(dedup_key)
                merged_questions.append(q)

        if not merged_questions:
            first_err = next((r for r in batch_results if isinstance(r, Exception)), None)
            if first_err is not None:
                raise first_err

        merged_questions.sort(key=lambda item: item.page_number)
        payload = ParsedExamPaperPayload(
            exam_title=merged_title,
            paper_code=merged_code,
            subject_name=merged_subj,
            questions=merged_questions,
        )

    diagrams, prompt_diagrams = _crop_question_diagrams(
        questions=payload.questions,
        cleaned_page_images=cleaned_page_images,
        output_dir=diagram_output_dir,
        storage_prefix=storage_prefix,
    )
    return payload, diagrams, prompt_diagrams

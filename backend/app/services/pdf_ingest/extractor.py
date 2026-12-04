"""PyMuPDF (`fitz`) multi-PDF text extraction, chapter detection, and SHA-256 hashing."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import hashlib
import re
from pathlib import Path
from statistics import median

import fitz

from app.schemas.ingestion import ExtractedPage, ExtractedPdfDocument

_WHITESPACE_RE = re.compile(r"[ \t]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compute_combined_hash(pdf_hashes: list[str]) -> str:
    """Deterministic bundle hash independent of upload ordering."""
    canonical = ":".join(sorted(pdf_hashes))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _clean_page_text(raw_text: str) -> str:
    lines = [_WHITESPACE_RE.sub(" ", line).strip() for line in raw_text.splitlines()]
    joined = "\n".join(lines)
    return _MULTI_NEWLINE_RE.sub("\n\n", joined).strip()


def _extract_headings_from_page(page: fitz.Page) -> list[str]:
    """Detect probable section/chapter headings using relative font-size heuristics."""
    text_dict = page.get_text("dict")
    sizes: list[float] = []
    spans_info: list[tuple[float, str]] = []

    for block in text_dict.get("blocks", []):
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            line_text_parts: list[str] = []
            line_max_size = 0.0
            for span in line.get("spans", []):
                txt = span.get("text", "").strip()
                if not txt:
                    continue
                sz = float(span.get("size", 0.0))
                sizes.append(sz)
                if sz > line_max_size:
                    line_max_size = sz
                line_text_parts.append(txt)
            full_line = _WHITESPACE_RE.sub(" ", " ".join(line_text_parts)).strip()
            if full_line and len(full_line) <= 120:
                spans_info.append((line_max_size, full_line))

    if not sizes:
        return []

    body_size = median(sizes)
    threshold = body_size * 1.15
    headings: list[str] = []
    seen: set[str] = set()
    for sz, text in spans_info:
        if sz >= threshold and len(text) >= 3 and text not in seen:
            seen.add(text)
            headings.append(text)
            if len(headings) >= 6:
                break
    return headings


def _infer_chapter_title(pages: list[ExtractedPage], fallback_filename: str) -> str:
    if pages:
        for heading in pages[0].detected_headings:
            if len(heading) >= 4 and not heading.isdigit():
                return heading
        for line in pages[0].text.splitlines():
            clean = line.strip()
            if 4 <= len(clean) <= 100:
                return clean
    stem = Path(fallback_filename).stem.replace("_", " ").replace("-", " ").strip()
    return stem or "Uploaded Document"


def extract_pdf_bytes(pdf_bytes: bytes, filename: str, pdf_index: int) -> ExtractedPdfDocument:
    """Extract page-by-page text, headings, and SHA-256 hash from a single PDF."""
    if not pdf_bytes or not pdf_bytes.lstrip().startswith(b"%PDF"):
        raise ValueError(f"File '{filename}' is not a valid PDF document.")

    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise ValueError(f"Failed to parse PDF '{filename}': {exc}") from exc

    try:
        if doc.needs_pass:
            raise ValueError(f"PDF '{filename}' is password-protected and cannot be read.")
        if doc.page_count == 0:
            raise ValueError(f"PDF '{filename}' contains zero pages.")

        pages: list[ExtractedPage] = []
        page_chunks: list[str] = []

        for idx in range(doc.page_count):
            page = doc.load_page(idx)
            cleaned = _clean_page_text(page.get_text("text"))
            # Only page 0 headings are needed to infer chapter_title; avoids heavy dict parsing per page
            headings = _extract_headings_from_page(page) if idx == 0 else []
            page_num = idx + 1
            pages.append(
                ExtractedPage(
                    page_number=page_num,
                    text=cleaned,
                    detected_headings=headings,
                )
            )
            if cleaned:
                page_chunks.append(f"[Page {page_num}]\n{cleaned}")

        chapter_title = _infer_chapter_title(pages, filename)
        full_text = "\n\n".join(page_chunks).strip()
        if not full_text:
            raise ValueError(
                f"PDF '{filename}' yielded no extractable text (it may be an un-OCRed scan)."
            )

        return ExtractedPdfDocument(
            pdf_index=pdf_index,
            filename=filename,
            sha256_hash=compute_sha256(pdf_bytes),
            chapter_title=chapter_title,
            page_count=doc.page_count,
            full_text=full_text,
            pages=pages,
        )
    finally:
        doc.close()
        fitz.TOOLS.store_shrink(100)


def extract_multiple_pdfs(
    files: list[tuple[str, bytes]],
) -> tuple[str, list[ExtractedPdfDocument], str]:
    """Extract 1-N PDFs and return (combined_hash, documents, combined_text_for_prompt)."""
    if not files:
        raise ValueError("At least one PDF file is required.")

    workers = min(2, len(files))
    if workers > 1:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            documents = list(
                pool.map(
                    lambda item: extract_pdf_bytes(
                        pdf_bytes=item[1][1], filename=item[1][0], pdf_index=item[0]
                    ),
                    enumerate(files),
                )
            )
    else:
        documents = [
            extract_pdf_bytes(pdf_bytes=content, filename=name, pdf_index=idx)
            for idx, (name, content) in enumerate(files)
        ]
    combined_hash = compute_combined_hash([d.sha256_hash for d in documents])
    combined_text = "\n\n".join(
        f"=== SOURCE PDF {d.pdf_index + 1}: {d.chapter_title} ({d.filename}) ===\n{d.full_text}"
        for d in documents
    )
    return combined_hash, documents, combined_text

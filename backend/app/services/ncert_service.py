"""Official NCERT textbook catalog lookup and live chapter PDF ingestion."""

from __future__ import annotations

import json
import re
import ssl
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Any

import httpx

from app.schemas.ingestion import (
    IngestResponse,
    NcertBookInfo,
    NcertCatalogResponse,
    NcertChapterInfo,
    NcertClassCatalog,
    NcertSubjectInfo,
)
from app.services.pdf_ingest.diagram_cropper import crop_diagrams_from_pdfs
from app.services.pdf_ingest.extractor import extract_multiple_pdfs

_CATALOG_PATH = Path(__file__).resolve().parent / "ncert_catalog_data.json"
_NCERT_CACHE_DIR = Path(tempfile.gettempdir()) / "topio_ingest" / "ncert_cache"
_INGEST_WORK_ROOT = Path(tempfile.gettempdir()) / "topio_ingest"

_PREFERRED_SUBJECT_ORDER = [
    "Science",
    "Mathematics",
    "Physics",
    "Chemistry",
    "Biology",
    "Social Science",
    "English",
    "Economics",
    "Accountancy",
    "Business Studies",
    "Computer Science",
    "Informatics Practices",
    "History",
    "Geography",
    "Political Science",
    "Biotechnology",
    "Psychology",
    "Sociology",
]


def _make_ncert_ssl_context() -> ssl.SSLContext:
    """Create a strict TLS context, importing Windows ROOT/CA certs when available.

    ncert.nic.in omits intermediate NIC/CCA certificates from its TLS handshake,
    which standard desktop OS trust stores already carry. Never disables verification.
    """
    ctx = ssl.create_default_context()
    enum_certs = getattr(ssl, "enum_certificates", None)
    if enum_certs is not None:
        for store in ("ROOT", "CA"):
            try:
                for cert, encoding, _ in enum_certs(store):
                    if encoding == "x509_asn":
                        try:
                            ctx.load_verify_locations(
                                cadata=ssl.DER_cert_to_PEM_cert(cert)
                            )
                        except Exception:
                            pass
            except Exception:
                pass
    return ctx


@lru_cache(maxsize=1)
def _load_raw_catalog() -> dict[str, dict[str, list[dict[str, Any]]]]:
    if not _CATALOG_PATH.exists():
        return {}
    return json.loads(_CATALOG_PATH.read_text(encoding="utf-8"))


def _subject_sort_key(subj: str) -> tuple[int, str]:
    try:
        return (_PREFERRED_SUBJECT_ORDER.index(subj), subj)
    except ValueError:
        return (len(_PREFERRED_SUBJECT_ORDER), subj)


def get_ncert_catalog(class_level: int | None = None) -> NcertCatalogResponse:
    raw = _load_raw_catalog()
    classes_out: list[NcertClassCatalog] = []

    target_keys = (
        [str(class_level)]
        if class_level is not None and str(class_level) in raw
        else sorted(raw.keys(), key=int)
    )

    for c_key in target_keys:
        cls_num = int(c_key)
        subj_map = raw[c_key]
        subj_list: list[NcertSubjectInfo] = []
        for subj_name in sorted(subj_map.keys(), key=_subject_sort_key):
            books_out = [
                NcertBookInfo(
                    book_code=b["book_code"],
                    book_title=b["book_title"],
                    chapter_count=int(b["chapter_count"]),
                    chapters=[
                        NcertChapterInfo(number=int(c["number"]), title=str(c["title"]))
                        for c in b.get("chapters", [])
                    ],
                )
                for b in subj_map[subj_name]
            ]
            subj_list.append(NcertSubjectInfo(subject=subj_name, books=books_out))
        classes_out.append(NcertClassCatalog(class_level=cls_num, subjects=subj_list))

    return NcertCatalogResponse(classes=classes_out)


def _find_book(book_code: str) -> dict[str, Any] | None:
    raw = _load_raw_catalog()
    clean_code = book_code.strip().lower()
    for subj_map in raw.values():
        for books in subj_map.values():
            for book in books:
                if str(book["book_code"]).lower() == clean_code:
                    return book
    return None


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", value).strip("_")
    return slug[:36] or "chapter"


def _download_chapter_pdf(client: httpx.Client, book_code: str, chapter_num: int) -> bytes:
    _NCERT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    safe_code = re.sub(r"[^a-zA-Z0-9]", "", book_code).lower()
    cache_file = _NCERT_CACHE_DIR / f"{safe_code}_{chapter_num:02d}.pdf"

    if cache_file.exists() and cache_file.stat().st_size > 1024:
        data = cache_file.read_bytes()
        if data.startswith(b"%PDF"):
            return data

    url = f"https://ncert.nic.in/textbook/pdf/{safe_code}{chapter_num:02d}.pdf"
    last_exc: Exception | None = None
    for _ in range(2):
        try:
            resp = client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200 and resp.content.startswith(b"%PDF"):
                cache_file.write_bytes(resp.content)
                return resp.content
        except Exception as exc:
            last_exc = exc

    raise ValueError(
        f"Could not download NCERT chapter PDF '{safe_code}{chapter_num:02d}.pdf' from ncert.nic.in."
        + (f" ({last_exc})" if last_exc else "")
    )


def ingest_ncert_chapters(
    *,
    class_level: int,
    subject: str,
    book_code: str,
    chapter_numbers: list[int],
) -> IngestResponse:
    """Download 1-N official NCERT chapter PDFs, extract text & crop diagrams."""
    book = _find_book(book_code)
    if book is None:
        raise ValueError(f"Unknown NCERT book code '{book_code}'.")

    unique_chapters = sorted({int(ch) for ch in chapter_numbers})
    max_ch = int(book["chapter_count"])
    invalid = [ch for ch in unique_chapters if ch < 1 or ch > max_ch]
    if invalid:
        raise ValueError(
            f"Invalid chapter numbers {invalid} for Class {class_level} {subject} ({book['book_title']}, 1-{max_ch})."
        )

    chapter_titles = {
        int(c["number"]): str(c["title"]) for c in book.get("chapters", [])
    }

    ctx = _make_ncert_ssl_context()
    loaded_files: list[tuple[str, bytes]] = []
    friendly_titles: list[str] = []

    with httpx.Client(verify=ctx, timeout=25.0, follow_redirects=True) as client:
        for ch_num in unique_chapters:
            pdf_bytes = _download_chapter_pdf(client, book_code, ch_num)
            ch_title = chapter_titles.get(ch_num, f"Chapter {ch_num}")
            slug = _slugify(ch_title)
            filename = f"NCERT_Cl{class_level}_{book_code}_Ch{ch_num:02d}_{slug}.pdf"
            loaded_files.append((filename, pdf_bytes))
            friendly_titles.append(f"Ch {ch_num}: {ch_title}")

    combined_hash, documents, combined_text = extract_multiple_pdfs(loaded_files)

    # Ensure every extracted chapter carries its official NCERT title cleanly
    for idx, doc in enumerate(documents):
        if idx < len(friendly_titles):
            doc.chapter_title = friendly_titles[idx]

    crop_dir = _INGEST_WORK_ROOT / combined_hash / "diagrams"
    diagrams, prompt_diagrams = crop_diagrams_from_pdfs(
        files=loaded_files,
        output_dir=crop_dir,
        storage_prefix=f"extracted-diagrams/{combined_hash}",
    )

    return IngestResponse(
        combined_hash=combined_hash,
        pdf_count=len(documents),
        documents=documents,
        diagrams=diagrams,
        available_pdf_diagrams=prompt_diagrams,
        combined_text_for_prompt=combined_text,
    )

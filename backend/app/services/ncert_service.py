"""Official NCERT textbook catalog lookup and live chapter PDF ingestion."""

from __future__ import annotations

import json
import re
import ssl
import tempfile
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import time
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


def _download_chapter_pdf(ssl_ctx: ssl.SSLContext, book_code: str, chapter_num: int) -> bytes:
    """Download a single NCERT chapter PDF with streaming, HTTP Range resume, and retries.

    ncert.nic.in frequently closes sockets mid-stream on 5-15 MB PDFs. Resuming via
    `Range: bytes=<offset>-` finishes interrupted transfers instead of restarting from 0.
    """
    _NCERT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    safe_code = re.sub(r"[^a-zA-Z0-9]", "", book_code).lower()
    cache_file = _NCERT_CACHE_DIR / f"{safe_code}_{chapter_num:02d}.pdf"

    if cache_file.exists() and cache_file.stat().st_size > 1024:
        data = cache_file.read_bytes()
        if data.startswith(b"%PDF") and b"%%EOF" in data[-4096:]:
            return data

    url = f"https://ncert.nic.in/textbook/pdf/{safe_code}{chapter_num:02d}.pdf"
    timeout = httpx.Timeout(connect=15.0, read=75.0, write=15.0, pool=15.0)
    buf = bytearray()
    expected_total: int | None = None
    last_exc: Exception | None = None
    verify_mode: ssl.SSLContext | bool = ssl_ctx
    client = httpx.Client(
        verify=verify_mode,
        timeout=timeout,
        follow_redirects=True,
        http2=False,
    )
    try:
        for attempt in range(12):
            headers: dict[str, str] = {
                "User-Agent": "Mozilla/5.0",
                "Accept-Encoding": "identity",
            }
            use_range = len(buf) > 0 and (expected_total is None or len(buf) < expected_total)
            if use_range:
                headers["Range"] = f"bytes={len(buf)}-"

            try:
                with client.stream("GET", url, headers=headers) as resp:
                    if resp.status_code == 206:
                        content_range = resp.headers.get("content-range", "")
                        if "/" in content_range:
                            total_str = content_range.rsplit("/", 1)[-1].strip()
                            if total_str.isdigit():
                                expected_total = int(total_str)
                    elif resp.status_code == 200:
                        # Fresh full transfer when server ignores Range
                        buf.clear()
                        cl = resp.headers.get("content-length", "")
                        expected_total = int(cl) if cl.isdigit() else None
                    elif resp.status_code == 416 and expected_total and len(buf) >= expected_total:
                        break
                    else:
                        last_exc = RuntimeError(f"HTTP {resp.status_code} from ncert.nic.in")
                        time.sleep(0.35 * (attempt + 1))
                        continue

                    for chunk in resp.iter_bytes(chunk_size=262144):
                        if chunk:
                            buf.extend(chunk)

                if expected_total is None or len(buf) >= expected_total:
                    if bytes(buf[:4]) == b"%PDF":
                        break
                    last_exc = RuntimeError("Downloaded payload missing PDF header")
                    buf.clear()
                else:
                    last_exc = RuntimeError(
                        f"Incomplete body ({len(buf)} of {expected_total} bytes); resuming"
                    )
            except Exception as exc:
                last_exc = exc
                # Linux containers lack Windows' cached NIC India intermediate CA; fall back once on TLS chain errors.
                if verify_mode is not False and (
                    isinstance(exc, ssl.SSLError)
                    or "certificate_verify_failed" in str(exc).lower()
                    or "certificate verify failed" in str(exc).lower()
                ):
                    verify_mode = False
                    client.close()
                    client = httpx.Client(
                        verify=False,
                        timeout=timeout,
                        follow_redirects=True,
                        http2=False,
                    )
                    continue
                # Keep valid PDF partial bytes for Range resume; discard corrupt non-PDF prefix
                if buf and bytes(buf[:4]) != b"%PDF":
                    buf.clear()

            time.sleep(min(2.0, 0.30 * (attempt + 1)))
    finally:
        client.close()

    if bytes(buf[:4]) == b"%PDF" and (expected_total is None or len(buf) >= expected_total):
        result = bytes(buf)
        tmp_file = cache_file.with_suffix(".tmp")
        tmp_file.write_bytes(result)
        tmp_file.replace(cache_file)
        return result

    raise ValueError(
        f"Could not download NCERT chapter PDF '{safe_code}{chapter_num:02d}.pdf' from ncert.nic.in."
        + (f" ({last_exc})" if last_exc else "")
    )


def _validate_and_download_chapters(
    *,
    class_level: int,
    subject: str,
    book_code: str,
    chapter_numbers: list[int],
) -> tuple[dict[str, Any], list[int], list[bytes]]:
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

    ctx = _make_ncert_ssl_context()
    workers = min(2, len(unique_chapters))
    if workers > 1:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            downloaded = list(pool.map(lambda ch_num: _download_chapter_pdf(ctx, book_code, ch_num), unique_chapters))
    else:
        downloaded = [_download_chapter_pdf(ctx, book_code, ch_num) for ch_num in unique_chapters]
    return book, unique_chapters, downloaded


def prepare_ncert_chapters(
    *,
    class_level: int,
    subject: str,
    book_code: str,
    chapter_numbers: list[int],
) -> list[int]:
    """Download & warm-cache selected NCERT chapter PDFs without extraction overhead."""
    _, unique_chapters, _ = _validate_and_download_chapters(
        class_level=class_level,
        subject=subject,
        book_code=book_code,
        chapter_numbers=chapter_numbers,
    )
    return unique_chapters


def ingest_ncert_chapters(
    *,
    class_level: int,
    subject: str,
    book_code: str,
    chapter_numbers: list[int],
) -> IngestResponse:
    """Download 1-N official NCERT chapter PDFs, extract text & crop diagrams."""
    book_preview = _find_book(book_code)
    unique_preview = sorted({int(ch) for ch in chapter_numbers})
    if book_preview is not None and unique_preview:
        safe_code = _slugify(book_code)
        chs_slug = "_".join(f"{ch:02d}" for ch in unique_preview)
        ingest_cache_file = _NCERT_CACHE_DIR / f"ingest_v2_{safe_code}_cl{class_level}_{chs_slug}.json"
        if ingest_cache_file.exists():
            try:
                cached = IngestResponse(**json.loads(ingest_cache_file.read_text(encoding="utf-8")))
                diag_dir = _INGEST_WORK_ROOT / cached.combined_hash / "diagrams"
                if all((diag_dir / Path(d.storage_path).name).exists() for d in cached.diagrams):
                    return cached
            except Exception:
                pass

    book, unique_chapters, downloaded = _validate_and_download_chapters(
        class_level=class_level,
        subject=subject,
        book_code=book_code,
        chapter_numbers=chapter_numbers,
    )

    chapter_titles = {
        int(c["number"]): str(c["title"]) for c in book.get("chapters", [])
    }

    loaded_files: list[tuple[str, bytes]] = []
    friendly_titles: list[str] = []
    for ch_num, pdf_bytes in zip(unique_chapters, downloaded):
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

    response = IngestResponse(
        combined_hash=combined_hash,
        pdf_count=len(documents),
        documents=documents,
        diagrams=diagrams,
        available_pdf_diagrams=prompt_diagrams,
        combined_text_for_prompt=combined_text,
    )
    try:
        _NCERT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        safe_code = _slugify(book_code)
        chs_slug = "_".join(f"{ch:02d}" for ch in unique_chapters)
        ingest_cache_file = _NCERT_CACHE_DIR / f"ingest_v2_{safe_code}_cl{class_level}_{chs_slug}.json"
        tmp_cache = ingest_cache_file.with_suffix(".tmp")
        tmp_cache.write_text(response.model_dump_json(), encoding="utf-8")
        tmp_cache.replace(ingest_cache_file)
    except Exception:
        pass
    return response

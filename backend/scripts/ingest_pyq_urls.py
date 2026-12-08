"""CLI to ingest public PYQ website PDFs or local question paper PDFs into Supabase.

Usage examples:
  python scripts/ingest_pyq_urls.py --class-level 10 --subject Science --year 2025 \
      --url https://example.edu/cbse-class-10-science-2025-pyq.pdf

  python scripts/ingest_pyq_urls.py --class-level 12 --subject Physics --year 2024 \
      --pdf-dir ./downloads/physics_pyqs --dry-run
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Iterable
from urllib.parse import urljoin

import httpx

_BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from app.services.pyq_dataset_service import (  # noqa: E402
    ingest_pyq_pdf_bytes,
    parse_pyq_pdf_bytes,
    upsert_pyq_records,
)

_NCERT_CATALOG_PATH = _BACKEND_ROOT / "app" / "services" / "ncert_catalog_data.json"


def load_ncert_chapter_titles(class_level: int | None, subject: str) -> list[str]:
    """Load official chapter titles for a CBSE class/subject to auto-tag parsed questions."""
    if class_level is None or not _NCERT_CATALOG_PATH.exists():
        return []
    catalog = json.loads(_NCERT_CATALOG_PATH.read_text(encoding="utf-8"))
    class_entry = catalog.get(str(class_level), {})
    target_norm = re.sub(r"[^a-z0-9]+", "", subject.lower())
    titles: list[str] = []
    for subj_name, books in class_entry.items():
        subj_norm = re.sub(r"[^a-z0-9]+", "", subj_name.lower())
        if target_norm in subj_norm or subj_norm in target_norm:
            for book in books:
                for ch in book.get("chapters", []):
                    title = str(ch.get("title") or "").strip()
                    if title:
                        titles.append(title)
    return list(dict.fromkeys(titles))


def extract_pdf_links_from_html(base_url: str, html: str) -> list[str]:
    """Discover `.pdf` question paper links on an HTML index page."""
    hrefs = re.findall(r"""href\s*=\s*["']([^"'#]+\.pdf(?:\?[^"']*)?)["']""", html, re.I)
    return list(dict.fromkeys(urljoin(base_url, href) for href in hrefs))


def fetch_pdfs_from_url(url: str, max_pdfs: int = 8) -> list[tuple[str, bytes]]:
    """Fetch either a direct PDF URL or `.pdf` links embedded in a public webpage."""
    results: list[tuple[str, bytes]] = []
    with httpx.Client(timeout=20.0, follow_redirects=True, headers={"User-Agent": "TopioPYQIngestor/1.0"}) as client:
        resp = client.get(url)
        resp.raise_for_status()
        content_type = (resp.headers.get("content-type") or "").lower()
        if "pdf" in content_type or url.lower().split("?")[0].endswith(".pdf"):
            return [(url, resp.content)]

        pdf_links = extract_pdf_links_from_html(url, resp.text)[:max_pdfs]
        for link in pdf_links:
            try:
                sub_resp = client.get(link)
                sub_resp.raise_for_status()
                if b"%PDF" in sub_resp.content[:16]:
                    results.append((link, sub_resp.content))
            except Exception as exc:
                print(f"[warn] Skipped {link}: {exc}", file=sys.stderr)
    return results


def iter_local_pdfs(pdf_paths: Iterable[str], pdf_dir: str | None) -> list[tuple[str, bytes]]:
    files: list[Path] = [Path(p) for p in pdf_paths]
    if pdf_dir:
        files.extend(sorted(Path(pdf_dir).glob("*.pdf")))
    out: list[tuple[str, bytes]] = []
    for path in files:
        if path.is_file():
            out.append((str(path), path.read_bytes()))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest PYQ PDFs/websites into Topio's Supabase dataset.")
    parser.add_argument("--class-level", type=int, default=None, help="Class 6-12 (omit for College/UG).")
    parser.add_argument("--subject", required=True, help="Subject name (e.g., Science, Physics, DBMS).")
    parser.add_argument("--chapters", default="", help="Comma-separated chapter names (auto-loaded from NCERT if omitted).")
    parser.add_argument("--year", type=int, default=None, help="Exam year (e.g., 2025).")
    parser.add_argument("--label", default="Board PYQ", help="Source label saved alongside questions.")
    parser.add_argument("--board", default="CBSE", help="Board/University tag (default: CBSE).")
    parser.add_argument("--url", action="append", default=[], help="Public PYQ PDF or webpage URL (repeatable).")
    parser.add_argument("--pdf", action="append", default=[], help="Local PYQ PDF path (repeatable).")
    parser.add_argument("--pdf-dir", default=None, help="Directory of local PYQ PDFs.")
    parser.add_argument("--dry-run", action="store_true", help="Parse and print summary without writing to Supabase.")
    args = parser.parse_args()

    chapters = [c.strip() for c in args.chapters.split(",") if c.strip()]
    if not chapters and args.class_level is not None:
        chapters = load_ncert_chapter_titles(args.class_level, args.subject)

    pdf_inputs: list[tuple[str, bytes]] = []
    for url in args.url:
        try:
            pdf_inputs.extend(fetch_pdfs_from_url(url))
        except Exception as exc:
            print(f"[error] Failed fetching {url}: {exc}", file=sys.stderr)
    pdf_inputs.extend(iter_local_pdfs(args.pdf, args.pdf_dir))

    if not pdf_inputs:
        print("No PDF sources found to ingest.", file=sys.stderr)
        return 1

    total_parsed = 0
    total_saved = 0
    for src, raw_bytes in pdf_inputs:
        src_url = src if src.startswith(("http://", "https://")) else None
        if args.dry_run:
            rows = parse_pyq_pdf_bytes(
                raw_bytes,
                class_level=args.class_level,
                subject=args.subject,
                chapter_names=chapters,
                exam_year=args.year,
                source_url=src_url,
                source_label=args.label,
                board=args.board,
            )
            total_parsed += len(rows)
            print(f"[dry-run] {src}: parsed {len(rows)} questions (auto-chapters: {len(chapters)})")
            for sample in rows[:5]:
                print(
                    f"  - [Rigor {sample['hardness_score']} | {sample['chapter_name']} | {sample['question_type']}] "
                    f"{sample['question_text'][:120]}"
                )
        else:
            res = ingest_pyq_pdf_bytes(
                raw_bytes,
                class_level=args.class_level,
                subject=args.subject,
                chapter_names=chapters,
                exam_year=args.year,
                source_url=src_url,
                source_label=args.label,
                board=args.board,
            )
            total_parsed += res["parsed_count"]
            total_saved += res["saved_count"]
            print(f"[ingested] {src}: parsed={res['parsed_count']} saved={res['saved_count']}")

    print(f"Done. parsed={total_parsed} saved={total_saved}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

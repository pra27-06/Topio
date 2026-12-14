"""PyMuPDF native diagram extraction: extracts educational figures while filtering mascots/icons."""

from __future__ import annotations

import gc
import hashlib
import json
import re
import time
from collections import Counter
from pathlib import Path
from typing import Any

import fitz

from app.schemas.common import DiagramAsset, DiagramSourceType
from app.schemas.ingestion import PromptDiagramItem

_CAPTION_RE = re.compile(r"^(fig(?:ure)?\.?\s*\d*[\.\d]*|diagram|graph|chart|schematic)\b", re.I)
_MASCOT_RE = re.compile(r"\b(boojho|paheli)\b", re.I)

_MIN_RASTER_W_PT = 95.0
_MIN_RASTER_H_PT = 75.0
_MIN_VECTOR_W_PT = 110.0
_MIN_VECTOR_H_PT = 80.0
_MIN_UNCAPTIONED_AREA_PT2 = 18000.0
_MAX_PAGE_COVERAGE = 0.80
_MAX_ASPECT_RATIO = 5.5
_VECTOR_CLUSTER_GAP_PT = 16.0
_CROP_PADDING_PT = 8.0
_MAX_DIAGRAMS_PER_PDF = 6
_RENDER_MATRIX = fitz.Matrix(1.15, 1.15)
_MAX_MASCOT_PIXELS = 650_000
_MAX_VECTOR_PRIMITIVES = 2500
_DEFAULT_CROP_TIME_BUDGET_SEC = 7.0


def _rect_area(r: fitz.Rect) -> float:
    return max(0.0, r.width) * max(0.0, r.height)


def _rects_overlap_or_close(a: fitz.Rect, b: fitz.Rect, gap: float) -> bool:
    expanded = fitz.Rect(a.x0 - gap, a.y0 - gap, a.x1 + gap, a.y1 + gap)
    return expanded.intersects(b)


def _iou(a: fitz.Rect, b: fitz.Rect) -> float:
    inter = a & b
    if inter.is_empty:
        return 0.0
    inter_area = _rect_area(inter)
    union_area = _rect_area(a) + _rect_area(b) - inter_area
    return inter_area / union_area if union_area > 0 else 0.0


def _containment_ratio(inner: fitz.Rect, outer: fitz.Rect) -> float:
    inter = inner & outer
    if inter.is_empty:
        return 0.0
    area = _rect_area(inner)
    return _rect_area(inter) / area if area > 0 else 0.0


def _is_valid_aspect(r: fitz.Rect) -> bool:
    if r.width <= 0 or r.height <= 0:
        return False
    ratio = r.width / r.height
    return (1.0 / _MAX_ASPECT_RATIO) <= ratio <= _MAX_ASPECT_RATIO


def _in_margin_strip(r: fitz.Rect, page_rect: fitz.Rect) -> bool:
    # Ignore header/footer banners or narrow side-margin badges unless explicitly captioned
    if r.y1 < page_rect.height * 0.09 or r.y0 > page_rect.height * 0.91:
        return True
    if r.x1 < page_rect.width * 0.16 or r.x0 > page_rect.width * 0.84:
        return True
    return False


def _has_nearby_mascot_text(
    page: fitz.Page,
    bbox: fitz.Rect,
    text_blocks: list[Any] | None = None,
) -> bool:
    """Detect NCERT Boojho/Paheli cartoon character callouts near an image."""
    search_rect = fitz.Rect(bbox.x0 - 110, bbox.y0 - 45, bbox.x1 + 110, bbox.y1 + 65) & page.rect
    blocks = text_blocks if text_blocks is not None else page.get_text("blocks")
    for block in blocks:
        if len(block) < 5:
            continue
        b_rect = fitz.Rect(block[0], block[1], block[2], block[3])
        if search_rect.intersects(b_rect):
            if _MASCOT_RE.search(str(block[4])):
                return True
    return False


def _count_repeated_raster_hashes(
    doc: fitz.Document,
) -> tuple[Counter[int], Counter[str], dict[int, str]]:
    """Count image xref & small-icon hash occurrences across pages without decompressing full-page artwork."""
    xref_pages: dict[int, set[int]] = {}
    wh_xrefs: dict[tuple[int, int], set[int]] = {}
    xref_wh: dict[int, tuple[int, int]] = {}

    for page_idx in range(doc.page_count):
        page = doc.load_page(page_idx)
        for img_info in page.get_images(full=False):
            xref = int(img_info[0])
            w = int(img_info[2] or 0)
            h = int(img_info[3] or 0)
            xref_pages.setdefault(xref, set()).add(page_idx)
            xref_wh[xref] = (w, h)
            if 0 < w * h <= _MAX_MASCOT_PIXELS:
                wh_xrefs.setdefault((w, h), set()).add(xref)

    # Only extract & SHA-256 small images whose pixel dimensions repeat across 2+ distinct xrefs
    candidate_xrefs = {
        xref
        for wh, xrefs in wh_xrefs.items()
        if len(xrefs) >= 2
        for xref in xrefs
    }
    hash_pages: dict[str, set[int]] = {}
    xref_digests: dict[int, str] = {}
    for xref in candidate_xrefs:
        try:
            img_dict = doc.extract_image(xref)
            raw = img_dict.get("image") if img_dict else None
            if raw:
                digest = hashlib.sha256(raw).hexdigest()
                xref_digests[xref] = digest
                hash_pages.setdefault(digest, set()).update(xref_pages.get(xref, ()))
            del img_dict, raw
        except Exception:
            pass

    fitz.TOOLS.store_shrink(100)
    return (
        Counter({k: len(v) for k, v in xref_pages.items()}),
        Counter({k: len(v) for k, v in hash_pages.items()}),
        xref_digests,
    )


def _collect_raster_rects(
    page: fitz.Page,
    xref_counts: Counter[int],
    hash_counts: Counter[str],
    xref_digests: dict[int, str],
) -> list[fitz.Rect]:
    page_area = _rect_area(page.rect)
    rects: list[fitz.Rect] = []
    seen_xrefs: set[int] = set()

    for info in page.get_image_info(xrefs=True):
        xref = int(info.get("xref") or 0)
        if xref <= 0 or xref in seen_xrefs:
            continue
        seen_xrefs.add(xref)

        # Skip repeated mascots/logos/icons appearing on 2+ pages
        if xref_counts.get(xref, 0) >= 2:
            continue
        digest = xref_digests.get(xref, "")
        if digest and hash_counts.get(digest, 0) >= 2:
            continue

        bbox = info.get("bbox")
        if not bbox:
            continue
        r = fitz.Rect(bbox) & page.rect
        if r.is_empty:
            continue
        if r.width < _MIN_RASTER_W_PT or r.height < _MIN_RASTER_H_PT:
            continue
        if not _is_valid_aspect(r):
            continue
        if page_area > 0 and (_rect_area(r) / page_area) > _MAX_PAGE_COVERAGE:
            continue
        rects.append(r)
    return rects


def _collect_vector_clusters(page: fitz.Page) -> list[fitz.Rect]:
    """Extract clustered vector diagram bounding boxes cleanly via lightweight C `get_bboxlog()`."""
    page_rect = page.rect
    page_area = _rect_area(page_rect)
    pw, ph = page_rect.width, page_rect.height

    bboxlog = page.get_bboxlog()
    path_rects: list[fitz.Rect] = []
    total_paths = 0
    for op_type, rt in bboxlog:
        if "path" not in op_type:
            continue
        total_paths += 1
        # Dense halftone/textured vector illustrations (>2,500 primitives) bog down containers
        if total_paths > _MAX_VECTOR_PRIMITIVES:
            return []
        cx0 = max(float(rt[0]), 0.0)
        cy0 = max(float(rt[1]), 0.0)
        cx1 = min(float(rt[2]), pw)
        cy1 = min(float(rt[3]), ph)
        w = cx1 - cx0
        h = cy1 - cy0
        if w <= 0.0 or h <= 0.0:
            continue
        if page_area > 0 and ((w * h) / page_area) > 0.65:
            continue
        if w < 4.0 and h < 4.0:
            continue
        if (w > pw * 0.70 and h < 8.0) or (h > ph * 0.70 and w < 8.0):
            continue
        path_rects.append(fitz.Rect(cx0, cy0, cx1, cy1))

    del bboxlog
    if not path_rects:
        return []

    clusters = list(path_rects)
    changed = True
    while changed:
        changed = False
        merged: list[fitz.Rect] = []
        while clusters:
            current = clusters.pop(0)
            i = 0
            while i < len(clusters):
                if _rects_overlap_or_close(current, clusters[i], _VECTOR_CLUSTER_GAP_PT):
                    current = current | clusters.pop(i)
                    changed = True
                else:
                    i += 1
            merged.append(current)
        clusters = merged

    valid: list[fitz.Rect] = []
    for r in clusters:
        if r.width < _MIN_VECTOR_W_PT or r.height < _MIN_VECTOR_H_PT:
            continue
        if not _is_valid_aspect(r):
            continue
        if page_area > 0 and (_rect_area(r) / page_area) > _MAX_PAGE_COVERAGE:
            continue
        valid.append(r)
    return valid


def _deduplicate_rects(raster_rects: list[fitz.Rect], vector_rects: list[fitz.Rect]) -> list[fitz.Rect]:
    combined = list(raster_rects)
    for vr in vector_rects:
        duplicate = False
        for rr in combined:
            if _iou(vr, rr) >= 0.45 or _containment_ratio(vr, rr) >= 0.70 or _containment_ratio(rr, vr) >= 0.70:
                duplicate = True
                break
        if not duplicate:
            combined.append(vr)
    combined.sort(key=lambda rect: (round(rect.y0, 1), round(rect.x0, 1)))
    return combined


def _find_nearby_caption(
    page: fitz.Page,
    bbox: fitz.Rect,
    text_blocks: list[Any] | None = None,
) -> tuple[str | None, bool]:
    """Look for a nearby figure caption; returns (caption_text, has_explicit_fig_label)."""
    best_caption: str | None = None
    best_has_label = False
    best_score = float("inf")

    blocks = text_blocks if text_blocks is not None else page.get_text("blocks")
    for block in blocks:
        if len(block) < 5:
            continue
        bx0, by0, bx1, by1, text = block[0], block[1], block[2], block[3], str(block[4]).strip()
        if not text or len(text) > 220:
            continue
        clean = " ".join(text.split())
        if _MASCOT_RE.search(clean):
            continue
        if bx1 < bbox.x0 - 45 or bx0 > bbox.x1 + 45:
            continue

        below_dist = by0 - bbox.y1
        above_dist = bbox.y0 - by1
        dist = None
        # Allow small overlap (-18pt) because `get_bboxlog()` includes stroke-width margins
        if -18 <= below_dist <= 55:
            dist = abs(below_dist)
        elif -18 <= above_dist <= 40:
            dist = abs(above_dist) + 10.0

        if dist is None:
            continue

        is_fig_label = bool(_CAPTION_RE.match(clean))
        score = dist - (45.0 if is_fig_label else 0.0)
        if score < best_score:
            best_score = score
            best_caption = clean
            best_has_label = is_fig_label

    return best_caption, best_has_label


def crop_diagrams_from_pdf(
    pdf_bytes: bytes,
    pdf_index: int,
    output_dir: Path,
    storage_prefix: str = "extracted-diagrams",
    max_diagrams: int = _MAX_DIAGRAMS_PER_PDF,
    max_seconds: float = _DEFAULT_CROP_TIME_BUDGET_SEC,
) -> list[DiagramAsset]:
    """Extract crisp PNG crops of genuine educational diagrams within strict latency & memory bounds."""
    output_dir.mkdir(parents=True, exist_ok=True)
    started_at = time.monotonic()
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    candidates: list[tuple[int, int, fitz.Rect, str | None, bool]] = []

    try:
        xref_counts, hash_counts, xref_digests = _count_repeated_raster_hashes(doc)

        for page_idx in range(doc.page_count):
            if page_idx > 0 and (time.monotonic() - started_at) > max_seconds:
                break
            page = doc.load_page(page_idx)
            raster_rects = _collect_raster_rects(page, xref_counts, hash_counts, xref_digests)
            vector_rects = _collect_vector_clusters(page)
            figure_rects = _deduplicate_rects(raster_rects, vector_rects)

            if figure_rects:
                text_blocks = page.get_text("blocks")
                for rect in figure_rects:
                    if _has_nearby_mascot_text(page, rect, text_blocks=text_blocks):
                        continue

                    caption, has_explicit_label = _find_nearby_caption(
                        page, rect, text_blocks=text_blocks
                    )
                    if not has_explicit_label:
                        if _in_margin_strip(rect, page.rect):
                            continue
                        if _rect_area(rect) < _MIN_UNCAPTIONED_AREA_PT2:
                            continue

                    priority = 2 if has_explicit_label else 1
                    candidates.append((priority, page_idx, rect, caption, has_explicit_label))
            if (page_idx + 1) % 6 == 0:
                fitz.TOOLS.store_shrink(80)

        # Keep top educational diagrams (explicitly captioned figures first, then largest area)
        if len(candidates) > max_diagrams:
            candidates.sort(key=lambda c: (-c[0], -_rect_area(c[2])))
            candidates = candidates[:max_diagrams]
            candidates.sort(key=lambda c: (c[1], round(c[2].y0, 1), round(c[2].x0, 1)))

        assets: list[DiagramAsset] = []
        seen_crop_hashes: set[str] = set()
        fig_counter = 0

        # Group by page order so repeated crops on the same page reuse MuPDF's decoded page store
        candidates.sort(key=lambda c: (c[1], round(c[2].y0, 1), round(c[2].x0, 1)))
        last_page_idx = -1
        for _prio, page_idx, rect, caption, _has_label in candidates:
            if page_idx != last_page_idx:
                page = doc.load_page(page_idx)
                last_page_idx = page_idx
            clip = fitz.Rect(
                rect.x0 - _CROP_PADDING_PT,
                rect.y0 - _CROP_PADDING_PT,
                rect.x1 + _CROP_PADDING_PT,
                rect.y1 + _CROP_PADDING_PT,
            ) & page.rect
            if clip.is_empty:
                continue

            pix = page.get_pixmap(matrix=_RENDER_MATRIX, clip=clip, alpha=False, annots=False)
            w_px, h_px = pix.width, pix.height
            if w_px < 120 or h_px < 90:
                del pix
                continue

            png_bytes = pix.tobytes("png")
            del pix

            crop_hash = hashlib.sha256(png_bytes).hexdigest()
            if crop_hash in seen_crop_hashes:
                continue
            seen_crop_hashes.add(crop_hash)

            diagram_id = f"diag_{pdf_index}_{fig_counter}"
            fig_counter += 1
            filename = f"{diagram_id}.png"
            (output_dir / filename).write_bytes(png_bytes)

            assets.append(
                DiagramAsset(
                    diagram_id=diagram_id,
                    source_type=DiagramSourceType.PDF_CROP,
                    source_pdf_index=pdf_index,
                    page_number=page_idx + 1,
                    bbox=[
                        round(clip.x0, 2),
                        round(clip.y0, 2),
                        round(clip.x1, 2),
                        round(clip.y1, 2),
                    ],
                    storage_path=f"{storage_prefix}/{filename}",
                    width_px=w_px,
                    height_px=h_px,
                    ocr_caption=caption,
                )
            )
        return assets
    finally:
        doc.close()
        fitz.TOOLS.store_shrink(100)
        gc.collect()


def crop_diagrams_from_pdfs(
    files: list[tuple[str, bytes]],
    output_dir: Path,
    storage_prefix: str = "extracted-diagrams",
    *,
    skip_pdf_indices: set[int] | None = None,
) -> tuple[list[DiagramAsset], list[PromptDiagramItem]]:
    """Extract diagrams across 1-N PDFs with disk manifest caching and bounded 2-worker parallelism."""
    if not files:
        return [], []

    skip_set = set(skip_pdf_indices or ())
    active_items = [(idx, pdf_bytes) for idx, (_name, pdf_bytes) in enumerate(files) if idx not in skip_set]
    if not active_items:
        return [], []

    manifest_path = output_dir / "diagrams_manifest.json"
    skip_key = sorted(skip_set)
    if manifest_path.exists():
        try:
            cached = json.loads(manifest_path.read_text(encoding="utf-8"))
            if cached.get("skip") == skip_key:
                cached_assets = [DiagramAsset(**item) for item in cached.get("assets") or []]
                if all((output_dir / Path(asset.storage_path).name).exists() for asset in cached_assets):
                    prompt_items = [
                        PromptDiagramItem(
                            id=asset.diagram_id,
                            description=(
                                asset.ocr_caption
                                or f"Figure extracted from PDF {(asset.source_pdf_index or 0) + 1}, page {asset.page_number}"
                            ),
                        )
                        for asset in cached_assets
                    ]
                    return cached_assets, prompt_items
        except Exception:
            pass

    output_dir.mkdir(parents=True, exist_ok=True)
    per_pdf_limit = _MAX_DIAGRAMS_PER_PDF if len(files) == 1 else max(4, min(10, 24 // len(files)))
    all_assets: list[DiagramAsset] = []
    # Process sequentially so peak C/MuPDF memory stays low on 512Mi containers
    for idx, pdf_bytes in active_items:
        all_assets.extend(
            crop_diagrams_from_pdf(
                pdf_bytes=pdf_bytes,
                pdf_index=idx,
                output_dir=output_dir,
                storage_prefix=storage_prefix,
                max_diagrams=per_pdf_limit,
            )
        )

    try:
        manifest_path.write_text(
            json.dumps({"skip": skip_key, "assets": [a.model_dump(mode="json") for a in all_assets]}),
            encoding="utf-8",
        )
    except Exception:
        pass

    prompt_items = [
        PromptDiagramItem(
            id=asset.diagram_id,
            description=(
                asset.ocr_caption
                or f"Figure extracted from PDF {(asset.source_pdf_index or 0) + 1}, page {asset.page_number}"
            ),
        )
        for asset in all_assets
    ]
    return all_assets, prompt_items

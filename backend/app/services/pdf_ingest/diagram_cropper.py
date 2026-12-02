"""PyMuPDF (`fitz`) native diagram extraction: raster images + clustered vector figures."""

from __future__ import annotations

import re
from pathlib import Path

import fitz

from app.schemas.common import DiagramAsset, DiagramSourceType
from app.schemas.ingestion import PromptDiagramItem

_CAPTION_RE = re.compile(r"^(fig(?:ure)?\.?\s*\d*[\.\d]*|diagram|graph|chart|schematic)\b", re.I)

_MIN_RASTER_DIM_PT = 45.0
_MIN_VECTOR_W_PT = 65.0
_MIN_VECTOR_H_PT = 50.0
_MAX_PAGE_COVERAGE = 0.82
_VECTOR_CLUSTER_GAP_PT = 18.0
_CROP_PADDING_PT = 8.0
_RENDER_MATRIX = fitz.Matrix(2.5, 2.5)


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


def _collect_raster_rects(page: fitz.Page) -> list[fitz.Rect]:
    page_area = _rect_area(page.rect)
    rects: list[fitz.Rect] = []
    seen_xrefs: set[int] = set()

    for img_info in page.get_images(full=True):
        xref = int(img_info[0])
        if xref in seen_xrefs:
            continue
        seen_xrefs.add(xref)
        for rect in page.get_image_rects(xref):
            r = rect & page.rect
            if r.is_empty:
                continue
            if r.width < _MIN_RASTER_DIM_PT or r.height < _MIN_RASTER_DIM_PT:
                continue
            if page_area > 0 and (_rect_area(r) / page_area) > _MAX_PAGE_COVERAGE:
                continue
            rects.append(r)
    return rects


def _collect_vector_clusters(page: fitz.Page) -> list[fitz.Rect]:
    page_rect = page.rect
    page_area = _rect_area(page_rect)
    raw_rects: list[fitz.Rect] = []

    for drawing in page.get_drawings():
        r = drawing.get("rect")
        if r is None:
            continue
        r = fitz.Rect(r) & page_rect
        if r.is_empty:
            continue
        # Ignore full-page frames and thin rules/underlines
        if page_area > 0 and (_rect_area(r) / page_area) > 0.70:
            continue
        if r.width < 4.0 and r.height < 4.0:
            continue
        if (r.width > page_rect.width * 0.85 and r.height < 6.0) or (
            r.height > page_rect.height * 0.85 and r.width < 6.0
        ):
            continue
        raw_rects.append(r)

    if not raw_rects:
        return []

    # Iteratively merge nearby vector primitives into cohesive figure bounding boxes
    clusters = list(raw_rects)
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


def _find_nearby_caption(page: fitz.Page, bbox: fitz.Rect) -> str | None:
    """Look for a nearby figure caption directly below or above the diagram bbox."""
    best_caption: str | None = None
    best_score = float("inf")

    for block in page.get_text("blocks"):
        if len(block) < 5:
            continue
        bx0, by0, bx1, by1, text = block[0], block[1], block[2], block[3], str(block[4]).strip()
        if not text or len(text) > 220:
            continue
        clean = " ".join(text.split())
        # Must horizontally align at least partially with the figure
        if bx1 < bbox.x0 - 40 or bx0 > bbox.x1 + 40:
            continue

        below_dist = by0 - bbox.y1
        above_dist = bbox.y0 - by1
        dist = None
        if 0 <= below_dist <= 55:
            dist = below_dist
        elif 0 <= above_dist <= 40:
            dist = above_dist + 10.0  # Prefer captions directly below

        if dist is None:
            continue

        is_fig_label = bool(_CAPTION_RE.match(clean))
        score = dist - (35.0 if is_fig_label else 0.0)
        if score < best_score:
            best_score = score
            best_caption = clean

    return best_caption


def crop_diagrams_from_pdf(
    pdf_bytes: bytes,
    pdf_index: int,
    output_dir: Path,
    storage_prefix: str = "extracted-diagrams",
) -> list[DiagramAsset]:
    """Extract high-DPI PNG crops of raster & vector diagrams from a PDF."""
    output_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    assets: list[DiagramAsset] = []
    fig_counter = 0

    try:
        for page_idx in range(doc.page_count):
            page = doc.load_page(page_idx)
            raster_rects = _collect_raster_rects(page)
            vector_rects = _collect_vector_clusters(page)
            figure_rects = _deduplicate_rects(raster_rects, vector_rects)

            for rect in figure_rects:
                clip = fitz.Rect(
                    rect.x0 - _CROP_PADDING_PT,
                    rect.y0 - _CROP_PADDING_PT,
                    rect.x1 + _CROP_PADDING_PT,
                    rect.y1 + _CROP_PADDING_PT,
                ) & page.rect
                if clip.is_empty:
                    continue

                pix = page.get_pixmap(matrix=_RENDER_MATRIX, clip=clip, alpha=False)
                if pix.width < 80 or pix.height < 80:
                    continue

                diagram_id = f"diag_{pdf_index}_{fig_counter}"
                fig_counter += 1
                filename = f"{diagram_id}.png"
                local_path = output_dir / filename
                pix.save(str(local_path))

                caption = _find_nearby_caption(page, rect)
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
                        width_px=pix.width,
                        height_px=pix.height,
                        ocr_caption=caption,
                    )
                )
        return assets
    finally:
        doc.close()


def crop_diagrams_from_pdfs(
    files: list[tuple[str, bytes]],
    output_dir: Path,
    storage_prefix: str = "extracted-diagrams",
) -> tuple[list[DiagramAsset], list[PromptDiagramItem]]:
    """Extract diagrams across 1-N PDFs and build `<available_pdf_diagrams>` prompt items."""
    all_assets: list[DiagramAsset] = []
    for pdf_index, (_filename, pdf_bytes) in enumerate(files):
        all_assets.extend(
            crop_diagrams_from_pdf(
                pdf_bytes=pdf_bytes,
                pdf_index=pdf_index,
                output_dir=output_dir,
                storage_prefix=storage_prefix,
            )
        )

    prompt_items = [
        PromptDiagramItem(
            id=asset.diagram_id,
            description=(
                asset.ocr_caption
                or f"Figure extracted from PDF { (asset.source_pdf_index or 0) + 1 }, page {asset.page_number}"
            ),
        )
        for asset in all_assets
    ]
    return all_assets, prompt_items

"""Post-LLM Diagram Photo Resolver (`diagram_resolver.py`).

Resolves every `DiagramReference` across generated documents:
1. If `pdf_diagram_id` matches an asset in `ingestion_manifest`, keeps and attaches it.
2. If `pdf_diagram_id` is missing/invalid OR `web_search_query` is set, invokes
   `web_image_fetcher.py` to download, validate, and store the actual PNG image.
3. If web search fails or returns no clean image, gracefully nulls/drops the reference
   so PDF and PPTX renderers never break or print raw diagram IDs.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.schemas.cbse_paper import CbseQuestionPaperDocument
from app.schemas.cheatsheet import CheatSheetDocument
from app.schemas.college_notes import CollegeNotesDocument
from app.schemas.common import DiagramAsset, DiagramReference
from app.schemas.envelope import DocumentUnion
from app.schemas.notes import SchoolNotesDocument
from app.services.pdf_ingest.web_image_fetcher import fetch_web_diagram


@dataclass
class DiagramResolutionResult:
    document: DocumentUnion
    diagrams: list[DiagramAsset]


async def _resolve_single_ref(
    ref: DiagramReference | None,
    pdf_manifest: dict[str, DiagramAsset],
    web_cache: dict[str, DiagramAsset | None],
    resolved_assets: dict[str, DiagramAsset],
    web_output_dir: Path,
) -> DiagramReference | None:
    if ref is None:
        return None

    # 1. Valid PDF crop hit
    if ref.pdf_diagram_id and ref.pdf_diagram_id in pdf_manifest:
        asset = pdf_manifest[ref.pdf_diagram_id]
        resolved_assets[asset.diagram_id] = asset
        return ref

    # 2. Web image fallback (explicit web_search_query or invalid/hallucinated pdf_diagram_id)
    query = (ref.web_search_query or ref.caption or "").strip()
    if not query:
        return None

    cache_key = query.lower()
    if cache_key not in web_cache:
        web_cache[cache_key] = await fetch_web_diagram(
            query=query,
            output_dir=web_output_dir,
        )

    web_asset = web_cache[cache_key]
    if web_asset is None:
        return None

    resolved_assets[web_asset.diagram_id] = web_asset
    return DiagramReference(
        pdf_diagram_id=None,
        web_search_query=query,
        caption=ref.caption,
    )


async def _resolve_ref_list(
    refs: list[DiagramReference],
    pdf_manifest: dict[str, DiagramAsset],
    web_cache: dict[str, DiagramAsset | None],
    resolved_assets: dict[str, DiagramAsset],
    web_output_dir: Path,
) -> list[DiagramReference]:
    cleaned: list[DiagramReference] = []
    for ref in refs:
        resolved = await _resolve_single_ref(
            ref=ref,
            pdf_manifest=pdf_manifest,
            web_cache=web_cache,
            resolved_assets=resolved_assets,
            web_output_dir=web_output_dir,
        )
        if resolved is not None:
            cleaned.append(resolved)
    return cleaned


async def resolve_diagrams(
    document: DocumentUnion,
    ingestion_manifest: list[DiagramAsset],
    web_output_dir: Path,
) -> DiagramResolutionResult:
    """Traverse a validated document and resolve all diagram references to real PNG assets."""
    pdf_manifest: dict[str, DiagramAsset] = {a.diagram_id: a for a in ingestion_manifest}
    web_cache: dict[str, DiagramAsset | None] = {}
    resolved_assets: dict[str, DiagramAsset] = {}

    doc = document.model_copy(deep=True)

    if isinstance(doc, SchoolNotesDocument):
        for topic in doc.topics:
            for subtopic in topic.subtopics:
                subtopic.diagrams = await _resolve_ref_list(
                    subtopic.diagrams,
                    pdf_manifest,
                    web_cache,
                    resolved_assets,
                    web_output_dir,
                )

    elif isinstance(doc, CollegeNotesDocument):
        for topic in doc.topics:
            topic.diagram = await _resolve_single_ref(
                topic.diagram,
                pdf_manifest,
                web_cache,
                resolved_assets,
                web_output_dir,
            )
            for slide in topic.ppt_slides:
                slide.diagram = await _resolve_single_ref(
                    slide.diagram,
                    pdf_manifest,
                    web_cache,
                    resolved_assets,
                    web_output_dir,
                )

    elif isinstance(doc, CheatSheetDocument):
        doc.mini_diagrams = await _resolve_ref_list(
            doc.mini_diagrams,
            pdf_manifest,
            web_cache,
            resolved_assets,
            web_output_dir,
        )
        # Ensure deep cheat sheets include visual diagrams from the uploaded PDFs whenever available.
        if len(doc.mini_diagrams) < 3 and ingestion_manifest:
            already_used = set(resolved_assets.keys())
            candidates = sorted(
                (a for a in ingestion_manifest if a.diagram_id not in already_used),
                key=lambda a: (a.page_number or 1, -(a.width_px * a.height_px)),
            )
            needed = min(4 - len(doc.mini_diagrams), len(candidates))
            if needed > 0:
                if len(candidates) <= needed:
                    chosen = candidates
                else:
                    # Pick evenly spaced diagrams across early, middle, and late pages.
                    step = (len(candidates) - 1) / max(1, needed - 1)
                    idxs = sorted({round(i * step) for i in range(needed)})
                    chosen = [candidates[i] for i in idxs]
                for asset in chosen:
                    resolved_assets[asset.diagram_id] = asset
                    doc.mini_diagrams.append(
                        DiagramReference(
                            pdf_diagram_id=asset.diagram_id,
                            web_search_query=None,
                            caption=(
                                asset.ocr_caption
                                or f"Key textbook diagram (Page {asset.page_number or 1})"
                            )[:240],
                        )
                    )

    elif isinstance(doc, CbseQuestionPaperDocument):
        # CBSE papers carry textual `diagram_description`; keep manifest empty unless extended
        pass

    return DiagramResolutionResult(
        document=doc,
        diagrams=list(resolved_assets.values()),
    )

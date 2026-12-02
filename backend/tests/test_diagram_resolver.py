from __future__ import annotations

from pathlib import Path

import pytest

from app.schemas.college_notes import CollegeNotesDocument
from app.schemas.common import DiagramAsset, DiagramSourceType
from app.services.pdf_ingest import diagram_resolver
from tests.test_schemas_and_prompts import _build_valid_college_notes


@pytest.mark.asyncio
async def test_diagram_resolver_pdf_hit_web_fallback_and_graceful_null(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    raw_doc = _build_valid_college_notes()
    # Topic diagram uses web_search_query; slide 1 diagram uses pdf_diagram_id="diag_0_0"
    doc = CollegeNotesDocument.model_validate(raw_doc)

    pdf_asset = DiagramAsset(
        diagram_id="diag_0_0",
        source_type=DiagramSourceType.PDF_CROP,
        source_pdf_index=0,
        page_number=1,
        bbox=[10.0, 20.0, 200.0, 150.0],
        storage_path="extracted-diagrams/diag_0_0.png",
        width_px=475,
        height_px=325,
        ocr_caption="Series RLC loop",
    )

    async def fake_fetch_web_diagram(query: str, output_dir: Path, **kwargs):
        if "rlc" in query.lower():
            return DiagramAsset(
                diagram_id="web_abc123",
                source_type=DiagramSourceType.WEB_SEARCH,
                storage_path=str(output_dir / "web_abc123.png"),
                width_px=640,
                height_px=480,
                search_query=query,
                source_url="https://example.org/rlc.png",
            )
        return None

    monkeypatch.setattr(diagram_resolver, "fetch_web_diagram", fake_fetch_web_diagram)

    result = await diagram_resolver.resolve_diagrams(
        document=doc,
        ingestion_manifest=[pdf_asset],
        web_output_dir=tmp_path / "web",
    )
    resolved_ids = {d.diagram_id for d in result.diagrams}
    assert resolved_ids == {"diag_0_0", "web_abc123"}

    # Now test graceful nulling when an invalid pdf_diagram_id yields no web image
    bad_doc = doc.model_copy(deep=True)
    bad_doc.topics[0].diagram.pdf_diagram_id = "diag_missing_99"
    bad_doc.topics[0].diagram.web_search_query = None
    bad_doc.topics[0].diagram.caption = "Nonexistent impossible diagram"

    result_missing = await diagram_resolver.resolve_diagrams(
        document=bad_doc,
        ingestion_manifest=[pdf_asset],
        web_output_dir=tmp_path / "web",
    )
    assert result_missing.document.topics[0].diagram is None
    assert [d.diagram_id for d in result_missing.diagrams] == ["diag_0_0"]

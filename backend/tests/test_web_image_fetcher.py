from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from app.schemas.common import DiagramReference, DiagramSourceType
from app.services.pdf_ingest.web_image_fetcher import fetch_web_diagram, resolve_diagram_reference


@pytest.mark.asyncio
async def test_fetch_web_diagram_live_stem_query(tmp_path: Path):
    asset = await fetch_web_diagram(
        query="concave mirror ray diagram",
        output_dir=tmp_path / "web_diagrams",
    )
    assert asset is not None, "Expected web_image_fetcher to download a valid diagram image"
    assert asset.source_type == DiagramSourceType.WEB_SEARCH
    assert asset.width_px >= 180
    assert asset.height_px >= 120

    saved_file = tmp_path / "web_diagrams" / f"{asset.diagram_id}.png"
    assert saved_file.exists()
    with Image.open(saved_file) as img:
        assert img.format == "PNG"

    ref = DiagramReference(
        pdf_diagram_id=None,
        web_search_query="concave mirror ray diagram",
        caption="Concave mirror image formation",
    )
    resolved = await resolve_diagram_reference(
        ref=ref,
        pdf_assets_by_id={},
        web_output_dir=tmp_path / "web_diagrams",
    )
    assert resolved is not None
    assert resolved.diagram_id == asset.diagram_id

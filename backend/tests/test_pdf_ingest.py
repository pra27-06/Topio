from __future__ import annotations

import io
from pathlib import Path

import fitz
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.services.pdf_ingest.diagram_cropper import crop_diagrams_from_pdfs
from app.services.pdf_ingest.extractor import extract_multiple_pdfs


def _make_sample_pdf_with_vector_and_raster() -> bytes:
    doc = fitz.open()

    # Page 1: Heading + body text + vector diagram + caption
    p1 = doc.new_page(width=595, height=842)
    p1.insert_text((50, 60), "Chapter 10: Light - Reflection and Refraction", fontsize=18)
    p1.insert_text(
        (50, 95),
        "A concave mirror has a reflecting surface curved inwards. The principal focus lies in front of it.",
        fontsize=11,
    )
    shape = p1.new_shape()
    shape.draw_rect(fitz.Rect(80, 140, 320, 290))
    shape.draw_line(fitz.Point(90, 215), fitz.Point(310, 215))
    shape.draw_circle(fitz.Point(200, 215), 40)
    shape.finish(color=(0, 0, 0), width=1.5)
    shape.commit()
    p1.insert_text((85, 310), "Fig. 10.1 Concave mirror ray diagram", fontsize=10)

    # Page 2: Embedded raster image + caption
    p2 = doc.new_page(width=595, height=842)
    p2.insert_text((50, 60), "Refraction Through a Glass Slab", fontsize=16)

    img = Image.new("RGB", (240, 160), color=(240, 248, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    p2.insert_image(fitz.Rect(100, 120, 340, 280), stream=buf.getvalue())
    p2.insert_text((100, 298), "Figure 10.2 Refraction through rectangular glass slab", fontsize=10)

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_extractor_and_diagram_cropper(tmp_path: Path):
    pdf_bytes = _make_sample_pdf_with_vector_and_raster()
    files = [("light_chapter.pdf", pdf_bytes)]

    combined_hash, docs, combined_text = extract_multiple_pdfs(files)
    assert len(combined_hash) == 64
    assert len(docs) == 1
    assert docs[0].page_count == 2
    assert "Light - Reflection and Refraction" in docs[0].chapter_title
    assert "concave mirror" in combined_text.lower()

    assets, prompt_items = crop_diagrams_from_pdfs(files, output_dir=tmp_path / "crops")
    assert len(assets) >= 2
    assert len(prompt_items) == len(assets)

    captions = [a.ocr_caption or "" for a in assets]
    assert any("Fig. 10.1" in c for c in captions)
    assert any("Figure 10.2" in c for c in captions)

    for asset in assets:
        crop_file = tmp_path / "crops" / f"{asset.diagram_id}.png"
        assert crop_file.exists()
        assert asset.width_px >= 80
        assert asset.height_px >= 80


def test_ingest_endpoint():
    pdf_bytes = _make_sample_pdf_with_vector_and_raster()
    client = TestClient(app)
    resp = client.post(
        "/v1/pdfs/ingest",
        files=[("files", ("chapter10.pdf", pdf_bytes, "application/pdf"))],
    )
    assert resp.status_code == 200, resp.text
    payload = resp.json()
    assert payload["pdf_count"] == 1
    assert len(payload["diagrams"]) >= 2
    assert len(payload["available_pdf_diagrams"]) == len(payload["diagrams"])
    assert "SOURCE PDF 1" in payload["combined_text_for_prompt"]


def test_diagram_cropper_filters_boojho_paheli_and_repeated_mascots(tmp_path: Path):
    doc = fitz.open()

    # Reusable cartoon icon bytes placed on Page 1 and Page 2 (should be filtered as repeated mascot)
    mascot_img = Image.new("RGB", (140, 140), color=(255, 220, 180))
    mascot_buf = io.BytesIO()
    mascot_img.save(mascot_buf, format="PNG")
    mascot_bytes = mascot_buf.getvalue()

    # Unique cartoon near "Boojho" text (should be filtered by Boojho/Paheli check)
    boojho_img = Image.new("RGB", (140, 140), color=(180, 230, 255))
    boojho_buf = io.BytesIO()
    boojho_img.save(boojho_buf, format="PNG")

    # Genuine educational diagram with Fig caption
    diag_img = Image.new("RGB", (260, 180), color=(225, 245, 230))
    diag_buf = io.BytesIO()
    diag_img.save(diag_buf, format="PNG")

    p1 = doc.new_page(width=595, height=842)
    p1.insert_text((50, 60), "Chapter 5: Life Processes", fontsize=16)
    p1.insert_image(fitz.Rect(420, 100, 560, 240), stream=mascot_bytes)
    p1.insert_image(fitz.Rect(60, 120, 200, 260), stream=boojho_buf.getvalue())
    p1.insert_text((210, 175), "Boojho wants to know how plants breathe.", fontsize=11)
    p1.insert_image(fitz.Rect(120, 340, 380, 520), stream=diag_buf.getvalue())
    p1.insert_text((120, 536), "Fig. 5.1 Cross section of a leaf", fontsize=10)

    p2 = doc.new_page(width=595, height=842)
    p2.insert_text((50, 60), "Nutrition in Humans", fontsize=14)
    p2.insert_image(fitz.Rect(420, 100, 560, 240), stream=mascot_bytes)
    p2.insert_text((210, 175), "Paheli wonders about digestion.", fontsize=11)

    pdf_bytes = doc.tobytes()
    doc.close()

    assets, _ = crop_diagrams_from_pdfs(
        [("life_processes.pdf", pdf_bytes)],
        output_dir=tmp_path / "crops",
    )
    assert len(assets) == 1
    assert "Fig. 5.1" in (assets[0].ocr_caption or "")

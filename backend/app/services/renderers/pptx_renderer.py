"""python-pptx 16:9 Editable Slide Rendering Engine for School & College Notes.

Enforces:
- Zero-overlap geometry (left bullet column + right aspect-ratio diagram column + bottom formula PNG)
- Native PowerPoint tables via `slide.shapes.add_table()`
- School pacing: Title -> Sub-topic slides -> 2-3 Summary slides -> Mixed Practice Questions (2/3/4/5M)
- College pacing: Title -> Syllabus Check-Sheet -> Sub-topic slides (3 per normal, 1-2 per small)
  -> Possible University Exam Questions (5-7M)
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from app.schemas.college_notes import CollegeNotesDocument, ComparisonTable
from app.schemas.common import DiagramAsset, DiagramReference, TableBlock
from app.schemas.envelope import TopioRenderPayload
from app.schemas.notes import SchoolNotesDocument
from app.services.renderers.equation_renderer import render_equation_png
from app.services.themes.registry import ThemeTokens, get_theme

_SLIDE_W = Inches(13.333)
_SLIDE_H = Inches(7.5)


def _rgb(hex_color: str) -> RGBColor:
    cleaned = hex_color.lstrip("#")
    return RGBColor(int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))


def _apply_slide_background(slide, theme: ThemeTokens) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = _rgb(theme.pptx_bg)


def _add_header_bar(slide, title_text: str, subtitle_badge: str, theme: ThemeTokens) -> None:
    badge_box = slide.shapes.add_textbox(Inches(0.6), Inches(0.25), Inches(12.1), Inches(0.32))
    tf_b = badge_box.text_frame
    tf_b.word_wrap = True
    p_b = tf_b.paragraphs[0]
    r_b = p_b.add_run()
    r_b.text = subtitle_badge.upper()
    r_b.font.size = Pt(10)
    r_b.font.bold = True
    r_b.font.color.rgb = _rgb(theme.pptx_secondary)

    title_box = slide.shapes.add_textbox(Inches(0.6), Inches(0.55), Inches(12.1), Inches(0.62))
    tf_t = title_box.text_frame
    tf_t.word_wrap = True
    p_t = tf_t.paragraphs[0]
    r_t = p_t.add_run()
    r_t.text = title_text[:95]
    r_t.font.size = Pt(theme.pptx_title_font_pt)
    r_t.font.bold = True
    r_t.font.color.rgb = _rgb(theme.pptx_text)

    # Subtle accent rule below header
    line = slide.shapes.add_shape(1, Inches(0.6), Inches(1.18), Inches(12.1), Inches(0.03))
    line.fill.solid()
    line.fill.fore_color.rgb = _rgb(theme.pptx_accent)
    line.line.fill.background()


def _add_bullets_box(
    slide,
    bullets: list[str],
    theme: ThemeTokens,
    *,
    left: float,
    top: float,
    width: float,
    height: float,
    font_pt: Optional[int] = None,
) -> None:
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    for idx, text in enumerate(bullets[:6]):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(8)
        run = p.add_run()
        run.text = f"• {text}"
        run.font.size = Pt(font_pt or theme.pptx_body_font_pt)
        run.font.color.rgb = _rgb(theme.pptx_text)


def _add_picture_fitted(
    slide,
    image_path: Path,
    *,
    box_left: float,
    box_top: float,
    box_width: float,
    box_height: float,
    caption: Optional[str] = None,
    theme: Optional[ThemeTokens] = None,
) -> None:
    if not image_path.exists():
        return
    with Image.open(image_path) as img:
        img_w, img_h = img.size
    if img_w <= 0 or img_h <= 0:
        return

    avail_h = box_height - (0.38 if caption else 0.0)
    scale = min(box_width / img_w, avail_h / img_h)
    draw_w = img_w * scale
    draw_h = img_h * scale
    offset_x = box_left + (box_width - draw_w) / 2.0
    offset_y = box_top + (avail_h - draw_h) / 2.0

    slide.shapes.add_picture(
        str(image_path),
        Inches(offset_x),
        Inches(offset_y),
        width=Inches(draw_w),
        height=Inches(draw_h),
    )

    if caption and theme:
        cap_box = slide.shapes.add_textbox(
            Inches(box_left), Inches(box_top + avail_h + 0.05), Inches(box_width), Inches(0.32)
        )
        tf = cap_box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = caption[:110]
        r.font.size = Pt(10)
        r.font.italic = True
        r.font.color.rgb = _rgb(theme.pptx_muted_text)


def _add_native_table(
    slide,
    headers: list[str],
    rows: list[list[str]],
    theme: ThemeTokens,
    *,
    left: float = 0.6,
    top: float = 1.4,
    width: float = 12.1,
    height: float = 4.9,
) -> None:
    if not headers or not rows:
        return
    num_rows = min(len(rows), 8) + 1
    num_cols = len(headers)
    row_h = min(height / num_rows, 0.72)

    table_shape = slide.shapes.add_table(
        num_rows, num_cols, Inches(left), Inches(top), Inches(width), Inches(row_h * num_rows)
    )
    table = table_shape.table

    for col_idx, h in enumerate(headers):
        cell = table.cell(0, col_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = _rgb(theme.pptx_accent)
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = str(h)
        r.font.bold = True
        r.font.size = Pt(12)
        r.font.color.rgb = RGBColor(255, 255, 255)

    for r_idx, row_vals in enumerate(rows[:7], start=1):
        for col_idx in range(num_cols):
            cell = table.cell(r_idx, col_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = _rgb(theme.pptx_card_bg)
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = str(row_vals[col_idx]) if col_idx < len(row_vals) else ""
            r.font.size = Pt(11)
            r.font.color.rgb = _rgb(theme.pptx_text)


def _resolve_diagram_file(
    ref: DiagramReference | None,
    diagrams: list[DiagramAsset],
    diagram_file_map: dict[str, Path] | None,
) -> Path | None:
    if ref is None:
        return None
    asset: DiagramAsset | None = None
    for d in diagrams:
        if ref.pdf_diagram_id and d.diagram_id == ref.pdf_diagram_id:
            asset = d
            break
        if ref.web_search_query and d.search_query and d.search_query.strip().lower() == ref.web_search_query.strip().lower():
            asset = d
            break
    if asset is None:
        return None
    if diagram_file_map and asset.diagram_id in diagram_file_map:
        p = diagram_file_map[asset.diagram_id]
        if p.exists():
            return p
    p = Path(asset.storage_path)
    return p if p.exists() else None


def _add_title_slide(
    prs: Presentation,
    title: str,
    subtitle: str,
    payload: TopioRenderPayload,
    theme: ThemeTokens,
    logo_file_path: Path | None,
) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _apply_slide_background(slide, theme)

    if payload.branding.enabled and logo_file_path and logo_file_path.exists():
        _add_picture_fitted(
            slide, logo_file_path, box_left=0.7, box_top=0.5, box_width=2.0, box_height=1.0
        )

    if payload.branding.enabled and payload.branding.institute_name:
        inst_box = slide.shapes.add_textbox(Inches(0.7), Inches(1.7), Inches(11.8), Inches(0.45))
        p = inst_box.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = payload.branding.institute_name
        r.font.size = Pt(16)
        r.font.bold = True
        r.font.color.rgb = _rgb(theme.pptx_secondary)

    t_box = slide.shapes.add_textbox(Inches(0.7), Inches(2.4), Inches(11.8), Inches(1.8))
    tf = t_box.text_frame
    tf.word_wrap = True
    p_t = tf.paragraphs[0]
    r_t = p_t.add_run()
    r_t.text = title
    r_t.font.size = Pt(36)
    r_t.font.bold = True
    r_t.font.color.rgb = _rgb(theme.pptx_text)

    s_box = slide.shapes.add_textbox(Inches(0.7), Inches(4.4), Inches(11.8), Inches(1.0))
    tf_s = s_box.text_frame
    tf_s.word_wrap = True
    p_s = tf_s.paragraphs[0]
    r_s = p_s.add_run()
    r_s.text = subtitle
    r_s.font.size = Pt(18)
    r_s.font.color.rgb = _rgb(theme.pptx_accent)


def _render_school_deck(
    prs: Presentation,
    doc: SchoolNotesDocument,
    payload: TopioRenderPayload,
    theme: ThemeTokens,
    eq_dir: Path,
    diagram_file_map: dict[str, Path] | None,
    logo_file_path: Path | None,
) -> None:
    _add_title_slide(
        prs,
        doc.chapter_title,
        f"CBSE Class {doc.class_level} · {doc.subject} · {doc.language.value}",
        payload,
        theme,
        logo_file_path,
    )

    for topic in doc.topics:
        for sub in topic.subtopics:
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            _apply_slide_background(slide, theme)
            _add_header_bar(slide, sub.slide_hint_title or sub.subtopic_title, topic.topic_title, theme)

            diag_path = None
            diag_caption = None
            if sub.diagrams:
                diag_path = _resolve_diagram_file(sub.diagrams[0], payload.diagrams, diagram_file_map)
                diag_caption = sub.diagrams[0].caption

            bullets = [sub.beginner_explanation[:160]] + sub.core_concepts[:4]
            if sub.subtopic_questions:
                q0 = sub.subtopic_questions[0]
                bullets.append(f"Check Q ({q0.marks}M): {q0.question_text[:110]}")

            has_formula = bool(sub.formulas)
            bullet_h = 4.2 if has_formula else 5.5
            bullet_w = 7.4 if diag_path else 12.1

            _add_bullets_box(slide, bullets, theme, left=0.6, top=1.35, width=bullet_w, height=bullet_h)

            if diag_path:
                _add_picture_fitted(
                    slide,
                    diag_path,
                    box_left=8.25,
                    box_top=1.35,
                    box_width=4.5,
                    box_height=bullet_h,
                    caption=diag_caption,
                    theme=theme,
                )

            if has_formula:
                eq_png = render_equation_png(
                    sub.formulas[0].latex,
                    eq_dir,
                    text_color=theme.pptx_text,
                )
                if eq_png:
                    _add_picture_fitted(
                        slide, eq_png, box_left=0.6, box_top=5.7, box_width=7.4, box_height=1.25
                    )

            if sub.tables:
                tbl: TableBlock = sub.tables[0]
                t_slide = prs.slides.add_slide(prs.slide_layouts[6])
                _apply_slide_background(t_slide, theme)
                _add_header_bar(t_slide, tbl.caption, sub.subtopic_title, theme)
                _add_native_table(t_slide, tbl.headers, tbl.rows, theme)

    # Mandatory 2-3 Summary Slides
    for idx, sum_slide in enumerate(doc.summary_slides, start=1):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        _apply_slide_background(slide, theme)
        _add_header_bar(slide, sum_slide.slide_title, f"Chapter Summary ({idx}/{len(doc.summary_slides)})", theme)
        _add_bullets_box(
            slide,
            sum_slide.bullet_points,
            theme,
            left=0.6,
            top=1.4,
            width=12.1,
            height=4.0 if sum_slide.must_remember_formula_latex else 5.5,
        )
        if sum_slide.must_remember_formula_latex:
            eq_png = render_equation_png(
                sum_slide.must_remember_formula_latex, eq_dir, text_color=theme.pptx_text
            )
            if eq_png:
                _add_picture_fitted(
                    slide, eq_png, box_left=0.6, box_top=5.65, box_width=12.1, box_height=1.3
                )

    # Mixed Practice Questions Slides (2, 3, 4, 5 Marks)
    q_bullets = [
        f"Q{pq.q_no} [{pq.marks}M]: {pq.question_text}"
        for pq in doc.mixed_practice_questions[:6]
    ]
    if q_bullets:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        _apply_slide_background(slide, theme)
        _add_header_bar(slide, "Mixed Practice Questions (2, 3, 4 & 5 Marks)", "Exam Practice", theme)
        _add_bullets_box(slide, q_bullets, theme, left=0.6, top=1.4, width=12.1, height=5.5, font_pt=14)


def _render_college_deck(
    prs: Presentation,
    doc: CollegeNotesDocument,
    payload: TopioRenderPayload,
    theme: ThemeTokens,
    eq_dir: Path,
    diagram_file_map: dict[str, Path] | None,
    logo_file_path: Path | None,
) -> None:
    _add_title_slide(
        prs,
        doc.module_metadata.unit_title,
        f"College / B.Tech · {doc.module_metadata.subject_domain} · {doc.module_metadata.language_mode}",
        payload,
        theme,
        logo_file_path,
    )

    # Syllabus Check-Sheet Slide
    chk_slide = prs.slides.add_slide(prs.slide_layouts[6])
    _apply_slide_background(chk_slide, theme)
    _add_header_bar(chk_slide, "Syllabus Check-Sheet (Topic Tracker)", doc.module_metadata.subject_domain, theme)
    _add_native_table(
        chk_slide,
        ["ID", "Topic", "Sub-Topic", "Scope", "Priority"],
        [
            [item.item_id, item.topic_name, item.subtopic_name, item.scope_size, item.exam_priority]
            for item in doc.syllabus_check_sheet
        ],
        theme,
    )

    # Paced Sub-topic Slides (3 for normal, 1-2 for small)
    for topic in doc.topics:
        tables_by_id: dict[str, ComparisonTable] = {t.table_id: t for t in topic.comparison_tables}
        for s_spec in topic.ppt_slides:
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            _apply_slide_background(slide, theme)
            _add_header_bar(
                slide,
                s_spec.slide_title,
                f"{topic.topic_id}: {topic.topic_title} ({s_spec.slide_layout})",
                theme,
            )

            if s_spec.table_id_ref and s_spec.table_id_ref in tables_by_id:
                tbl = tables_by_id[s_spec.table_id_ref]
                _add_native_table(
                    slide,
                    tbl.column_headers,
                    [[r.parameter, *r.values] for r in tbl.rows],
                    theme,
                )
                continue

            diag_ref = s_spec.diagram or topic.diagram
            diag_path = _resolve_diagram_file(diag_ref, payload.diagrams, diagram_file_map)
            diag_caption = diag_ref.caption if diag_ref else None

            has_eq = bool(s_spec.featured_equation_latex)
            bullet_h = 4.15 if has_eq else 5.5
            bullet_w = 7.4 if diag_path else 12.1

            _add_bullets_box(
                slide, s_spec.bullets, theme, left=0.6, top=1.35, width=bullet_w, height=bullet_h
            )

            if diag_path:
                _add_picture_fitted(
                    slide,
                    diag_path,
                    box_left=8.25,
                    box_top=1.35,
                    box_width=4.5,
                    box_height=bullet_h,
                    caption=diag_caption,
                    theme=theme,
                )

            if has_eq and s_spec.featured_equation_latex:
                eq_png = render_equation_png(
                    s_spec.featured_equation_latex, eq_dir, text_color=theme.pptx_text
                )
                if eq_png:
                    _add_picture_fitted(
                        slide, eq_png, box_left=0.6, box_top=5.65, box_width=7.4, box_height=1.3
                    )

    # Possible University Exam Questions (5-7 marks) Slide
    exam_bullets = [
        f"Q{uq.question_number} [{uq.marks}M · {uq.expected_length_pages}]: {uq.question_text_latex}"
        for uq in doc.possible_university_exam_questions[:6]
    ]
    if exam_bullets:
        ex_slide = prs.slides.add_slide(prs.slide_layouts[6])
        _apply_slide_background(ex_slide, theme)
        _add_header_bar(ex_slide, "Possible University Exam Questions (5–7 Marks)", "Exam Prep", theme)
        _add_bullets_box(ex_slide, exam_bullets, theme, left=0.6, top=1.4, width=12.1, height=5.5, font_pt=14)


def render_pptx(
    payload: TopioRenderPayload,
    output_dir: Path,
    *,
    diagram_file_map: dict[str, Path] | None = None,
    logo_file_path: Path | None = None,
) -> Path:
    """Render SchoolNotesDocument or CollegeNotesDocument into a 16:9 editable .pptx deck."""
    doc = payload.document
    if not isinstance(doc, (SchoolNotesDocument, CollegeNotesDocument)):
        raise ValueError("PPTX export is supported only for School Notes and College Notes.")

    output_dir.mkdir(parents=True, exist_ok=True)
    eq_dir = output_dir / "eq_cache"
    theme = get_theme(payload.theme)

    prs = Presentation()
    prs.slide_width = _SLIDE_W
    prs.slide_height = _SLIDE_H

    if isinstance(doc, SchoolNotesDocument):
        _render_school_deck(prs, doc, payload, theme, eq_dir, diagram_file_map, logo_file_path)
    else:
        _render_college_deck(prs, doc, payload, theme, eq_dir, diagram_file_map, logo_file_path)

    out_path = output_dir / "presentation.pptx"
    prs.save(str(out_path))
    return out_path

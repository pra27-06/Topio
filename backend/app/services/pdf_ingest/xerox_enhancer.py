"""Xerox PDF Enhancement Engine: Scanned/Photo-PDF detection, shadow removal, deskew & compression.

Turns photographed, shadowed, tilted, or broken-OCR exam papers (like WhatsApp
scans of university question papers) into crisp, lightweight `#FFFFFF` paper PDFs
plus before/after page previews for interactive comparison and Vision OCR.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import gc
import hashlib
import io
import json
import logging
import math
from pathlib import Path
import re
import tempfile
from typing import Any

import fitz
import numpy as np
from PIL import Image, ImageFilter, ImageOps

try:
    import cv2  # type: ignore
except Exception:  # pragma: no cover - Pillow/NumPy fallback remains active
    cv2 = None

logger = logging.getLogger(__name__)

_XEROX_CACHE_ROOT = Path(tempfile.gettempdir()) / "topio_xerox"
_WHITESPACE_RE = re.compile(r"\s+")
_VALID_WORD_RE = re.compile(r"[A-Za-z0-9]{2,}")


@dataclass(frozen=True)
class PageScanAssessment:
    page_number: int
    needs_xerox: bool
    image_coverage_ratio: float
    text_char_count: int
    noise_ratio: float
    reasons: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class PdfScanReport:
    needs_xerox: bool
    reason: str
    scanned_page_numbers: list[int]
    pages: list[PageScanAssessment]


@dataclass
class XeroxEnhancementResult:
    xerox_id: str
    filename: str
    page_count: int
    raw_size_kb: int
    xerox_size_kb: int
    needs_xerox: bool
    detection_reason: str
    xerox_pdf_path: Path
    xerox_pdf_bytes: bytes
    before_preview_paths: list[Path]
    after_preview_paths: list[Path]
    cleaned_page_images: list[tuple[int, bytes]]  # (1-based page, PNG/JPEG bytes for Vision)


def _measure_text_noise_ratio(raw_text: str) -> float:
    """Detect corrupted hidden OCR text layers (replacement chars, weird symbols, single-char confetti)."""
    compact = _WHITESPACE_RE.sub("", raw_text or "")
    if not compact:
        return 0.0
    total = len(compact)
    bad_chars = 0
    for ch in compact:
        code = ord(ch)
        if ch == "\ufffd" or code < 32 or (127 <= code <= 159):
            bad_chars += 1
        elif not (ch.isalnum() or ch in ".,;:!?()-+*/=^[]{}<>%&$@#_'\"|/\\~"):
            bad_chars += 1
    words = raw_text.split()
    valid_words = sum(1 for w in words if _VALID_WORD_RE.search(w))
    single_confetti = max(0.0, 1.0 - (valid_words / max(1, len(words)))) if len(words) >= 8 else 0.0
    return min(1.0, (bad_chars / total) + (single_confetti * 0.45))


def analyze_pdf_scan_quality(pdf_bytes: bytes) -> PdfScanReport:
    """Check each PDF page for large embedded photos (>50% area), low text ratio, or garbled OCR."""
    assessments: list[PageScanAssessment] = []
    flagged_pages: list[int] = []

    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        for idx in range(doc.page_count):
            page = doc.load_page(idx)
            page_num = idx + 1
            rect = page.rect
            page_area = max(1.0, float(rect.width * rect.height))

            # Sum non-overlapping/bounded embedded image area vs page area
            covered_area = 0.0
            try:
                for info in page.get_image_info(xrefs=False):
                    bbox = info.get("bbox")
                    if bbox and len(bbox) == 4:
                        w = max(0.0, min(rect.x1, float(bbox[2])) - max(rect.x0, float(bbox[0])))
                        h = max(0.0, min(rect.y1, float(bbox[3])) - max(rect.y0, float(bbox[1])))
                        covered_area += w * h
            except Exception:
                imgs = page.get_images(full=False)
                if imgs:
                    covered_area = page_area * 0.75

            img_ratio = min(1.0, covered_area / page_area)
            raw_text = page.get_text("text") or ""
            compact_len = len(_WHITESPACE_RE.sub("", raw_text))
            noise_ratio = _measure_text_noise_ratio(raw_text)

            reasons: list[str] = []
            if compact_len < 30:
                reasons.append("empty/sparse text layer")
            if img_ratio >= 0.50 and compact_len < 1200:
                reasons.append(f"photo scan covers {int(img_ratio * 100)}% of page")
            if noise_ratio >= 0.22 and compact_len > 0:
                reasons.append(f"garbled OCR noise ({int(noise_ratio * 100)}%)")

            is_scanned = bool(reasons)
            if is_scanned:
                flagged_pages.append(page_num)
            assessments.append(
                PageScanAssessment(
                    page_number=page_num,
                    needs_xerox=is_scanned,
                    image_coverage_ratio=round(img_ratio, 3),
                    text_char_count=compact_len,
                    noise_ratio=round(noise_ratio, 3),
                    reasons=reasons,
                )
            )

    summary_reason = ""
    if flagged_pages:
        first_reasons = next((a.reasons for a in assessments if a.reasons), [])
        summary_reason = (
            f"Detected {len(flagged_pages)}/{len(assessments)} scanned/photo page(s)"
            + (f" ({'; '.join(first_reasons)})" if first_reasons else "")
        )
    else:
        summary_reason = "Clean digital PDF text layer detected"

    return PdfScanReport(
        needs_xerox=bool(flagged_pages),
        reason=summary_reason,
        scanned_page_numbers=flagged_pages,
        pages=assessments,
    )


def _estimate_skew_angle_cv2(gray: np.ndarray) -> float:
    """Estimate small camera tilt angle in degrees (clamped to [-8, 8]) using foreground coordinates."""
    if cv2 is None:
        return 0.0
    h, w = gray.shape[:2]
    # Downsample for speed & robustness
    scale = min(1.0, 900.0 / max(h, w))
    small = cv2.resize(gray, (max(1, int(w * scale)), max(1, int(h * scale)))) if scale < 1.0 else gray
    # Focus on central 84% region to avoid black scanner borders skewing angle
    sh, sw = small.shape[:2]
    roi = small[int(sh * 0.08) : int(sh * 0.92), int(sw * 0.08) : int(sw * 0.92)]
    blur = cv2.GaussianBlur(roi, (3, 3), 0)
    _, thresh = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # Connect horizontal text words into text-line blobs so minAreaRect tracks text baselines!
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (22, 3))
    morph = cv2.dilate(thresh, kernel, iterations=1)
    contours, _ = cv2.findContours(morph, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    angles: list[float] = []
    for cnt in contours:
        x, y, cw, ch = cv2.boundingRect(cnt)
        if cw < 45 or ch < 5 or cw < ch * 2.2:
            continue
        rect = cv2.minAreaRect(cnt)
        ang = rect[2]
        if ang < -45.0:
            ang += 90.0
        elif ang > 45.0:
            ang -= 90.0
        if abs(ang) <= 8.0:
            angles.append(float(ang))
    if len(angles) < 3:
        return 0.0
    med = float(np.median(angles))
    return med if 0.25 <= abs(med) <= 8.0 else 0.0


def _deskew_image_cv2(gray: np.ndarray) -> np.ndarray:
    if cv2 is None:
        return gray
    angle = _estimate_skew_angle_cv2(gray)
    if abs(angle) < 0.25:
        return gray
    h, w = gray.shape[:2]
    center = (w / 2.0, h / 2.0)
    mat = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(
        gray,
        mat,
        (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=255,
    )


def enhance_page_to_xerox_image(img: Image.Image) -> Image.Image:
    """Clean shadows, deskew, boost local contrast, sharpen ink, and whiten paper to #FFFFFF."""
    rgb = img.convert("RGB")
    if max(rgb.size) > 1550:
        rgb = rgb.copy()
        rgb.thumbnail((1550, 2100), Image.Resampling.BILINEAR)
    if cv2 is None:
        # Pure Pillow + NumPy fallback
        gray_pil = ImageOps.grayscale(rgb)
        arr = np.asarray(gray_pil, dtype=np.float32)
        bg_pil = gray_pil.filter(ImageFilter.GaussianBlur(radius=22))
        bg = np.maximum(np.asarray(bg_pil, dtype=np.float32), 24.0)
        norm = np.clip((arr / bg) * 255.0, 0, 255).astype(np.uint8)
        # Soft-whiten paper above 208 and deepen ink below 170
        norm = np.where(norm >= 210, 255, np.clip((norm.astype(np.float32) - 45.0) * 1.24, 10, 255)).astype(np.uint8)
        return Image.fromarray(norm, mode="L").filter(ImageFilter.SHARPEN)

    arr_rgb = np.asarray(rgb)
    # Luminance-preserving grayscale (slightly weights green/blue to reject yellow paper tint cleanly)
    gray = cv2.cvtColor(arr_rgb, cv2.COLOR_RGB2GRAY)

    # 1. Auto-deskew tilted mobile photos
    gray = _deskew_image_cv2(gray)

    # 2. Fast illumination & phone shadow removal at 0.5x resolution (~8x faster, identical smooth envelope)
    h, w = gray.shape[:2]
    half_w, half_h = max(16, w // 2), max(16, h // 2)
    gray_half = cv2.resize(gray, (half_w, half_h), interpolation=cv2.INTER_AREA)
    ksize = max(17, (min(half_h, half_w) // 18) | 1)
    bg_blur_half = cv2.GaussianBlur(gray_half, (ksize, ksize), 0)
    dilated_half = cv2.dilate(gray_half, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    bg_half = np.maximum(bg_blur_half, dilated_half)
    bg = cv2.resize(bg_half, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32)
    bg = np.maximum(bg, 20.0)

    # Division normalizes shadowed gray/yellow regions directly to clean white paper
    norm = np.clip((gray.astype(np.float32) / bg) * 255.0, 0.0, 255.0).astype(np.uint8)

    # 3. Mild local CLAHE + paper-whitening curve (suppresses faint pencil marks while keeping thin diagram lines!)
    clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
    boosted = clahe.apply(norm)

    # Compute adaptive mask to separate true printed ink/diagrams from faint creases & pencil smudges
    adap = cv2.adaptiveThreshold(
        norm,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        11,
    )
    # Blend crisp adaptive binary structure with soft grayscale so B-trees, text anti-aliasing & curves stay crisp
    blended = cv2.addWeighted(boosted, 0.55, adap, 0.45, 0)

    # Snap near-white background (> 214) cleanly to #FFFFFF and darken printed ink toward #111827
    lut = np.arange(256, dtype=np.float32)
    lut = np.where(lut >= 214, 255.0, np.clip((lut - 32.0) * 1.22, 12.0, 245.0))
    crisp = lut[blended].astype(np.uint8)

    # Unsharp mask for crisp printed typography & graph edge labels
    blur_sharp = cv2.GaussianBlur(crisp, (0, 0), 1.0)
    sharpened = cv2.addWeighted(crisp, 1.35, blur_sharp, -0.35, 0)

    # Tiny border cleanup: remove dark edge strips within 0.6% of photo frame
    bw = max(2, int(min(h, w) * 0.006))
    sharpened[:bw, :] = 255
    sharpened[-bw:, :] = 255
    sharpened[:, :bw] = 255
    sharpened[:, -bw:] = 255

    out_img = Image.fromarray(sharpened, mode="L")
    del arr_rgb, gray, gray_half, bg_blur_half, dilated_half, bg_half, bg, norm, boosted, adap, blended, lut, crisp, blur_sharp, sharpened
    return out_img


def _encode_jpeg_under_target(img: Image.Image, target_kb: int = 85, start_quality: int = 74) -> bytes:
    q = start_quality
    best = b""
    while q >= 42:
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=q, optimize=True, progressive=True)
        data = buf.getvalue()
        best = data
        if len(data) <= target_kb * 1024:
            return data
        q -= 8
    return best


def enhance_pdf_to_xerox(
    pdf_bytes: bytes,
    filename: str = "question_paper.pdf",
    *,
    dpi: int = 165,
    max_pages: int = 8,
    force: bool = True,
) -> XeroxEnhancementResult:
    """Clean & deskew every page of an uploaded PDF into a lightweight crisp Xerox PDF + previews."""
    pdf_hash = hashlib.sha256(pdf_bytes).hexdigest()
    xerox_id = pdf_hash[:20]
    work_dir = _XEROX_CACHE_ROOT / xerox_id
    work_dir.mkdir(parents=True, exist_ok=True)
    meta_path = work_dir / "meta.json"
    xerox_pdf_path = work_dir / f"{xerox_id}_xerox.pdf"

    # Fast SHA-256 disk-cache hit so repeat uploads skip rendering & OpenCV completely
    if meta_path.exists() and xerox_pdf_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            cached_count = int(meta.get("page_count") or 0)
            b_paths = [work_dir / f"before_p{i + 1}.jpg" for i in range(cached_count)]
            a_paths = [work_dir / f"after_p{i + 1}.jpg" for i in range(cached_count)]
            v_paths = [work_dir / f"vision_p{i + 1}.jpg" for i in range(cached_count)]
            if (
                cached_count > 0
                and meta.get("force") == bool(force)
                and all(p.exists() for p in b_paths + a_paths + v_paths)
            ):
                return XeroxEnhancementResult(
                    xerox_id=xerox_id,
                    filename=filename,
                    page_count=cached_count,
                    raw_size_kb=int(meta["raw_size_kb"]),
                    xerox_size_kb=int(meta["xerox_size_kb"]),
                    needs_xerox=bool(meta["needs_xerox"]),
                    detection_reason=str(meta["detection_reason"]),
                    xerox_pdf_path=xerox_pdf_path,
                    xerox_pdf_bytes=xerox_pdf_path.read_bytes(),
                    before_preview_paths=b_paths,
                    after_preview_paths=a_paths,
                    cleaned_page_images=[(i + 1, vp.read_bytes()) for i, vp in enumerate(v_paths)],
                )
        except Exception:
            pass

    scan_report = analyze_pdf_scan_quality(pdf_bytes)
    raw_size_kb = max(1, math.ceil(len(pdf_bytes) / 1024))

    before_paths: list[Path] = []
    after_paths: list[Path] = []
    cleaned_vision_pages: list[tuple[int, bytes]] = []

    out_doc = fitz.open()
    try:
        with fitz.open(stream=pdf_bytes, filetype="pdf") as src_doc:
            # Keep memory safely bounded inside Render 512MB container for multi-page PDFs
            effective_dpi = min(dpi, 140) if src_doc.page_count > 4 else dpi
            scale = max(120, min(220, effective_dpi)) / 72.0
            matrix = fitz.Matrix(scale, scale)

            total_pages = min(src_doc.page_count, max_pages)
            for idx in range(total_pages):
                page_num = idx + 1
                page = src_doc.load_page(idx)

                pix = page.get_pixmap(matrix=matrix, alpha=False)
                raw_pil = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                del pix

                # Save compact UI before-preview (max width 900px)
                before_path = work_dir / f"before_p{page_num}.jpg"
                if not before_path.exists():
                    prev_before = raw_pil.copy()
                    prev_before.thumbnail((900, 1300), Image.Resampling.BILINEAR)
                    before_path.write_bytes(_encode_jpeg_under_target(prev_before, target_kb=95, start_quality=76))
                    del prev_before
                before_paths.append(before_path)

                # Run Xerox enhancement on scanned pages (or all pages when force=True)
                should_clean = force or (page_num in scan_report.scanned_page_numbers)
                if should_clean:
                    xerox_pil = enhance_page_to_xerox_image(raw_pil)
                else:
                    xerox_pil = ImageOps.grayscale(raw_pil)
                del raw_pil

                # Save UI after-preview (same aspect/dims as before_preview so slider aligns 1:1!)
                after_path = work_dir / f"after_p{page_num}.jpg"
                prev_after = xerox_pil.copy()
                prev_after.thumbnail((900, 1300), Image.Resampling.BILINEAR)
                after_jpg = _encode_jpeg_under_target(prev_after, target_kb=72, start_quality=72)
                after_path.write_bytes(after_jpg)
                after_paths.append(after_path)
                del prev_after

                # Vision OCR compact JPEG bytes (1250px max side keeps math & tree edges sharp at ~85KB/page)
                vision_img = xerox_pil.copy()
                vision_img.thumbnail((1250, 1800), Image.Resampling.BILINEAR)
                v_buf = io.BytesIO()
                vision_img.save(v_buf, format="JPEG", quality=82, optimize=True)
                v_bytes = v_buf.getvalue()
                (work_dir / f"vision_p{page_num}.jpg").write_bytes(v_bytes)
                cleaned_vision_pages.append((page_num, v_bytes))
                del vision_img, v_buf

                # Insert crisp compressed grayscale JPEG page into lightweight Xerox PDF (~40-85 KB/page)
                pdf_page_img = xerox_pil.copy()
                pdf_page_img.thumbnail((1400, 2000), Image.Resampling.BILINEAR)
                page_jpg_bytes = _encode_jpeg_under_target(pdf_page_img, target_kb=78, start_quality=72)
                del pdf_page_img, xerox_pil

                pw = page.rect.width or 595.0
                ph = page.rect.height or 842.0
                new_page = out_doc.new_page(width=pw, height=ph)
                new_page.insert_image(fitz.Rect(0, 0, pw, ph), stream=page_jpg_bytes)
                del page_jpg_bytes
                fitz.TOOLS.store_shrink(100)
                gc.collect()

        xerox_bytes = out_doc.tobytes(garbage=4, deflate=True)
    finally:
        out_doc.close()
        fitz.TOOLS.store_shrink(100)
        gc.collect()

    xerox_pdf_path.write_bytes(xerox_bytes)
    xerox_size_kb = max(1, math.ceil(len(xerox_bytes) / 1024))
    try:
        meta_path.write_text(
            json.dumps(
                {
                    "page_count": len(before_paths),
                    "raw_size_kb": raw_size_kb,
                    "xerox_size_kb": xerox_size_kb,
                    "needs_xerox": scan_report.needs_xerox,
                    "detection_reason": scan_report.reason,
                    "force": bool(force),
                }
            ),
            encoding="utf-8",
        )
    except Exception:
        pass

    return XeroxEnhancementResult(
        xerox_id=xerox_id,
        filename=filename,
        page_count=len(before_paths),
        raw_size_kb=raw_size_kb,
        xerox_size_kb=xerox_size_kb,
        needs_xerox=scan_report.needs_xerox,
        detection_reason=scan_report.reason,
        xerox_pdf_path=xerox_pdf_path,
        xerox_pdf_bytes=xerox_bytes,
        before_preview_paths=before_paths,
        after_preview_paths=after_paths,
        cleaned_page_images=cleaned_vision_pages,
    )


def get_xerox_artifact_path(xerox_id: str, kind: str, page: int = 1) -> Path | None:
    """Resolve stored Xerox PDF or before/after preview thumbnail safely."""
    safe_id = re.sub(r"[^a-f0-9]", "", (xerox_id or "").lower())
    if not safe_id:
        return None
    work_dir = _XEROX_CACHE_ROOT / safe_id
    if not work_dir.exists():
        return None
    if kind == "pdf":
        p = work_dir / f"{safe_id}_xerox.pdf"
        return p if p.exists() else None
    pno = max(1, page)
    if kind == "before":
        p = work_dir / f"before_p{pno}.jpg"
        return p if p.exists() else None
    if kind == "after":
        p = work_dir / f"after_p{pno}.jpg"
        return p if p.exists() else None
    return None

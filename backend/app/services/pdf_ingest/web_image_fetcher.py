"""Web Image Search Fallback Service (`web_image_fetcher.py`).

Pipeline:
1. PyMuPDF (`diagram_cropper.py`) extracts figures from uploaded PDFs first.
2. When the LLM emits a DiagramReference with `web_search_query` (and `pdf_diagram_id=None`),
   this module fetches a clean educational diagram from Serper (optional), DuckDuckGo Images,
   or Wikimedia Commons, validates it via Pillow, converts it to PNG, and stores it locally
   (or uploads to Supabase Storage) as a `DiagramAsset` so PDF & PPTX embed the real image.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

import httpx
from PIL import Image

from app.core.config import get_settings
from app.schemas.common import DiagramAsset, DiagramReference, DiagramSourceType

_BLOCKED_DOMAINS = (
    "shutterstock.com",
    "istockphoto.com",
    "alamy.com",
    "123rf.com",
    "dreamstime.com",
    "depositphotos.com",
    "gettyimages.com",
    "vecteezy.com",
    "pinterest.",
)

_BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

_VQD_RE = re.compile(r'vqd=["\']?([0-9-]+)["\']?')
_MIN_IMAGE_W = 180
_MIN_IMAGE_H = 120


def _is_blocked_url(url: str) -> bool:
    lower = url.lower()
    if lower.endswith(".svg") or ".svg?" in lower:
        return True
    return any(domain in lower for domain in _BLOCKED_DOMAINS)


async def _search_serper_images(client: httpx.AsyncClient, query: str, api_key: str) -> list[str]:
    resp = await client.post(
        "https://google.serper.dev/images",
        headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
        json={"q": f"{query} educational diagram", "num": 8},
    )
    resp.raise_for_status()
    data = resp.json()
    return [item["imageUrl"] for item in data.get("images", []) if item.get("imageUrl")]


async def _search_duckduckgo_images(client: httpx.AsyncClient, query: str) -> list[str]:
    q_encoded = quote_plus(f"{query} diagram")
    home = await client.get(
        f"https://duckduckgo.com/?q={q_encoded}&iax=images&ia=images",
        headers=_BROWSER_HEADERS,
    )
    home.raise_for_status()
    match = _VQD_RE.search(home.text)
    if not match:
        return []
    vqd = match.group(1)

    res = await client.get(
        "https://duckduckgo.com/i.js",
        params={"l": "us-en", "o": "json", "q": f"{query} diagram", "vqd": vqd, "f": ",,,", "p": "1"},
        headers={**_BROWSER_HEADERS, "Referer": "https://duckduckgo.com/"},
    )
    res.raise_for_status()
    payload: dict[str, Any] = json.loads(res.text)
    return [row["image"] for row in payload.get("results", []) if row.get("image")]


async def _search_wikimedia_commons(client: httpx.AsyncClient, query: str) -> list[str]:
    resp = await client.get(
        "https://commons.wikimedia.org/w/api.php",
        params={
            "action": "query",
            "generator": "search",
            "gsrnamespace": 6,
            "gsrsearch": query,
            "gsrlimit": 8,
            "prop": "imageinfo",
            "iiprop": "url|mime|size",
            "iiurlwidth": 1000,
            "format": "json",
        },
        headers={"User-Agent": "TopioEdTech/0.1 (https://topio.in; contact@topio.in)"},
    )
    resp.raise_for_status()
    pages = resp.json().get("query", {}).get("pages", {})
    urls: list[str] = []
    for page in pages.values():
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        mime = str(info.get("mime", "")).lower()
        if mime in ("image/png", "image/jpeg", "image/webp") and info.get("url"):
            urls.append(info["url"])
        elif info.get("thumburl"):
            # Wikimedia serves rasterized PNG thumbnails for SVG schematics
            urls.append(info["thumburl"])
    return urls


def _validate_and_convert_png(raw_bytes: bytes) -> tuple[bytes, int, int] | None:
    if len(raw_bytes) < 1024:
        return None
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.verify()
        with Image.open(io.BytesIO(raw_bytes)) as img:
            w, h = img.size
            if w < _MIN_IMAGE_W or h < _MIN_IMAGE_H:
                return None
            # Composite transparent diagrams over clean white for print-safe PDFs
            if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
                rgba = img.convert("RGBA")
                bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                converted = Image.alpha_composite(bg, rgba).convert("RGB")
            else:
                converted = img.convert("RGB")
            buf = io.BytesIO()
            converted.save(buf, format="PNG", optimize=True)
            return buf.getvalue(), w, h
    except Exception:
        return None


async def fetch_web_diagram(
    query: str,
    output_dir: Path,
    diagram_id: str | None = None,
    storage_prefix: str = "extracted-diagrams/web",
) -> DiagramAsset | None:
    """Search, download, validate, and save an educational diagram PNG for `query`."""
    clean_query = query.strip()
    if not clean_query:
        return None

    output_dir.mkdir(parents=True, exist_ok=True)
    query_hash = hashlib.sha256(clean_query.lower().encode("utf-8")).hexdigest()[:12]
    resolved_id = diagram_id or f"web_{query_hash}"
    target_path = output_dir / f"{resolved_id}.png"

    # Fast local disk cache hit
    if target_path.exists():
        with Image.open(target_path) as cached_img:
            w, h = cached_img.size
        return DiagramAsset(
            diagram_id=resolved_id,
            source_type=DiagramSourceType.WEB_SEARCH,
            storage_path=f"{storage_prefix}/{resolved_id}.png",
            width_px=w,
            height_px=h,
            search_query=clean_query,
        )

    settings = get_settings()
    candidate_urls: list[str] = []

    async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client:
        if settings.serper_api_key:
            try:
                candidate_urls.extend(
                    await _search_serper_images(client, clean_query, settings.serper_api_key)
                )
            except Exception:
                pass

        if not candidate_urls:
            try:
                candidate_urls.extend(await _search_duckduckgo_images(client, clean_query))
            except Exception:
                pass

        # Always append Wikimedia Commons candidates as reliable educational fallback
        try:
            candidate_urls.extend(await _search_wikimedia_commons(client, clean_query))
        except Exception:
            pass

        seen: set[str] = set()
        for url in candidate_urls:
            if not url or url in seen or _is_blocked_url(url):
                continue
            seen.add(url)
            try:
                img_resp = await client.get(url, headers=_BROWSER_HEADERS)
                if img_resp.status_code != 200:
                    continue
                ctype = img_resp.headers.get("content-type", "").lower()
                if ctype and "image" not in ctype and "octet-stream" not in ctype:
                    continue
                validated = _validate_and_convert_png(img_resp.content)
                if validated is None:
                    continue
                png_bytes, width, height = validated
                target_path.write_bytes(png_bytes)
                return DiagramAsset(
                    diagram_id=resolved_id,
                    source_type=DiagramSourceType.WEB_SEARCH,
                    storage_path=f"{storage_prefix}/{resolved_id}.png",
                    width_px=width,
                    height_px=height,
                    search_query=clean_query,
                    source_url=url,
                )
            except Exception:
                continue

    return None


async def resolve_diagram_reference(
    ref: DiagramReference,
    pdf_assets_by_id: dict[str, DiagramAsset],
    web_output_dir: Path,
) -> DiagramAsset | None:
    """Resolve either a PDF crop ID or a `web_search_query` into a concrete DiagramAsset."""
    if ref.pdf_diagram_id:
        return pdf_assets_by_id.get(ref.pdf_diagram_id)
    if ref.web_search_query:
        return await fetch_web_diagram(query=ref.web_search_query, output_dir=web_output_dir)
    return None

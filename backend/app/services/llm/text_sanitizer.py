"""Deterministic LaTeX delimiter & Roman Hinglish post-processing sanitizers.

1. Wraps bare LaTeX commands leaked outside ``$...$`` or ``$$...$$`` delimiters
   (e.g. ``Given: \\alpha = 1.0``, ``y(0.2) \\approx 1.242``, ``\\Delta x = 1.0``)
   so KaTeX renders them instead of leaking raw backslash macros into PDFs.
2. Transliterates stray Devanagari Unicode characters (``\\u0900-\\u097F``) into
   readable Roman script whenever ``language == "Hinglish"``.
"""

from __future__ import annotations

import re
from typing import Any

_MATH_SPAN_RE = re.compile(
    r"(\$\$[\s\S]+?\$\$|\$[^$\n]+?\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\))"
)

# Bare LaTeX macro tokens (including optional single symbol like `\Delta x = 1.0`, `\alpha = 1.0`, `\approx 1.242`)
_BARE_LATEX_FRAGMENT_RE = re.compile(
    r"(?<![\\A-Za-z])("
    r"(?:\\d?frac\s*\{[^{}]*\}\s*\{[^{}]*\})"
    r"|(?:\\sqrt\s*(?:\[[^\]]+\])?\s*\{[^{}]*\})"
    r"|(?:\\text\s*\{[^{}]*\})"
    r"|(?:\\(?:alpha|beta|gamma|delta|epsilon|varepsilon|theta|lambda|mu|nu|xi|pi|rho|sigma|tau|phi|varphi|psi|omega|"
    r"Gamma|Delta|Theta|Lambda|Sigma|Phi|Psi|Omega|nabla|partial|infty|approx|leq|le|geq|ge|neq|ne|equiv|sim|"
    r"times|cdot|div|pm|mp|propto|implies|iff|rightarrow|leftarrow|to|int|oint|sum|prod)\b"
    r"(?:_(?:\{[^{}]*\}|[A-Za-z0-9])|\^(?:\{[^{}]*\}|[A-Za-z0-9]))*"
    r"(?:\s+[A-Za-z](?:_[A-Za-z0-9])?|\s+-?\d+(?:\.\d+)?)?"
    r"(?:\s*(?:=|!=|<=|>=|<|>|\+|-|\*|/)\s*(?:\\?[A-Za-z0-9_\^{}]+(?:\.[A-Za-z0-9_\^{}]+)*))?)"
    r")"
)

_DEVANAGARI_BLOCK_RE = re.compile(r"[\u0900-\u097F]+")

# Clean ITRANS/Hinglish character mapping for accidental Devanagari words
_CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ng",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh",
    "ष": "sh", "स": "s", "ह": "h",
    "क़": "q", "ख़": "kh", "ग़": "gh", "ज़": "z", "ड़": "r", "ढ़": "rh", "फ़": "f",
}
_VOWELS_INDEP = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo",
    "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
    "अं": "am", "अः": "ah", "ऑ": "o", "ऍ": "e",
}
_MATRAS = {
    "ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo",
    "ृ": "ri", "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    "ं": "n", "ँ": "n", "ः": "h", "्": "", "ॉ": "o", "ॅ": "e",
    "़": "", "।": ".", "॥": ".",
}
_DIGITS_DEV = str.maketrans("०१२३४५६७८९", "0123456789")


def transliterate_devanagari(text: str) -> str:
    """Convert any Devanagari Unicode runs in Roman Hinglish prose to Latin letters."""
    if not text or not _DEVANAGARI_BLOCK_RE.search(text):
        return text

    text = text.translate(_DIGITS_DEV)

    def _conv_word(match: re.Match[str]) -> str:
        word = match.group(0)
        out: list[str] = []
        i = 0
        n = len(word)
        while i < n:
            ch = word[i]
            # Check nukta combinations first
            if i + 1 < n and word[i + 1] == "़" and word[i : i + 2] in _CONSONANTS:
                base = _CONSONANTS[word[i : i + 2]]
                i += 2
                if i < n and word[i] in _MATRAS:
                    out.append(base + _MATRAS[word[i]])
                    i += 1
                else:
                    out.append(base + ("a" if i < n else ""))
                continue

            if ch in _CONSONANTS:
                base = _CONSONANTS[ch]
                i += 1
                if i < n and word[i] in _MATRAS:
                    matra = word[i]
                    i += 1
                    out.append(base + _MATRAS[matra])
                    # Anusvara after matra? already handled on next iteration if present
                else:
                    # Intrinsic 'a' unless final consonant of multi-char word
                    out.append(base + ("a" if i < n or not out else ""))
            elif ch in _VOWELS_INDEP:
                out.append(_VOWELS_INDEP[ch])
                i += 1
            elif ch in _MATRAS:
                out.append(_MATRAS[ch])
                i += 1
            else:
                i += 1
        result = "".join(out)
        return result or ""

    return _DEVANAGARI_BLOCK_RE.sub(_conv_word, text)


def wrap_bare_latex(text: str) -> str:
    """Wrap bare LaTeX commands outside `$...$` delimiters into inline `$...$`."""
    if not text or "\\" not in text:
        return text

    parts = _MATH_SPAN_RE.split(text)
    if len(parts) == 1:
        # No existing math spans; avoid mutating C++ escape sequences inside code blocks if caller didn't guard
        return _BARE_LATEX_FRAGMENT_RE.sub(lambda m: f"${m.group(1).strip()}$", text)

    rebuilt: list[str] = []
    for idx, part in enumerate(parts):
        if not part:
            continue
        if idx % 2 == 1:
            rebuilt.append(part)
        else:
            rebuilt.append(
                _BARE_LATEX_FRAGMENT_RE.sub(lambda m: f"${m.group(1).strip()}$", part)
            )
    return "".join(rebuilt)


def _walk_and_sanitize(
    obj: Any,
    *,
    strip_devanagari: bool,
    wrap_latex: bool,
    skip_fields: frozenset[str] = frozenset({"code", "expression", "slope_field_dy_dx", "pdf_diagram_id"}),
    current_field: str = "",
) -> Any:
    if isinstance(obj, str):
        if current_field in skip_fields:
            return obj
        res = transliterate_devanagari(obj) if strip_devanagari else obj
        if wrap_latex:
            res = wrap_bare_latex(res)
        return res
    if isinstance(obj, list):
        return [
            _walk_and_sanitize(
                item,
                strip_devanagari=strip_devanagari,
                wrap_latex=wrap_latex,
                skip_fields=skip_fields,
                current_field=current_field,
            )
            for item in obj
        ]
    if isinstance(obj, dict):
        return {
            k: _walk_and_sanitize(
                v,
                strip_devanagari=strip_devanagari,
                wrap_latex=wrap_latex,
                skip_fields=skip_fields,
                current_field=k,
            )
            for k, v in obj.items()
        }
    if hasattr(obj, "__dict__") and hasattr(type(obj), "model_fields"):
        for field_name in type(obj).model_fields:
            if field_name in skip_fields:
                continue
            val = getattr(obj, field_name)
            cleaned = _walk_and_sanitize(
                val,
                strip_devanagari=strip_devanagari,
                wrap_latex=wrap_latex,
                skip_fields=skip_fields,
                current_field=field_name,
            )
            if cleaned is not val:
                setattr(obj, field_name, cleaned)
        return obj
    return obj


def sanitize_document_text(doc: Any, *, language_mode: str = "") -> Any:
    """Sanitize bare LaTeX delimiters across any Pydantic output document (and Hinglish Devanagari leaks)."""
    is_hinglish = "hinglish" in (language_mode or "").lower()
    if not is_hinglish and hasattr(doc, "module_metadata"):
        is_hinglish = "hinglish" in (getattr(doc.module_metadata, "language_mode", "") or "").lower()
    elif not is_hinglish and hasattr(doc, "language"):
        is_hinglish = "hinglish" in (getattr(doc, "language", "") or "").lower()

    return _walk_and_sanitize(
        doc,
        strip_devanagari=is_hinglish,
        wrap_latex=True,
    )

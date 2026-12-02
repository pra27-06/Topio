"""Class-Adaptive Design Engine (3 Hardcoded Themes: classes_6_8, classes_9_12, college).

Each theme provides dual token sets:
1. PDF Print-Safe Tokens: Strictly #FFFFFF white background, high-contrast dark text,
   and subtle accent borders so coaching teachers can print cleanly in black & white.
2. PPTX Screen Tokens: Screen-optimized class-adaptive palettes.
"""

from __future__ import annotations

from app.schemas.common import ClassBand, StrictBaseModel


class ThemeTokens(StrictBaseModel):
    class_band: ClassBand
    label: str

    # PDF Print-Safe Tokens (Always pure #FFFFFF page background)
    pdf_bg: str = "#FFFFFF"
    pdf_text: str
    pdf_muted_text: str
    pdf_accent: str
    pdf_accent_soft: str
    pdf_border: str
    pdf_callout_bg: str
    pdf_font_size_pt: float
    pdf_heading_scale: float

    # PPTX Screen Tokens
    pptx_bg: str
    pptx_card_bg: str
    pptx_text: str
    pptx_muted_text: str
    pptx_accent: str
    pptx_secondary: str
    pptx_border: str
    pptx_title_font_pt: int
    pptx_body_font_pt: int
    pptx_is_dark: bool = False


THEME_REGISTRY: dict[ClassBand, ThemeTokens] = {
    ClassBand.CLASSES_6_8: ThemeTokens(
        class_band=ClassBand.CLASSES_6_8,
        label="Foundation (Classes 6-8)",
        # Print-safe white PDF
        pdf_bg="#FFFFFF",
        pdf_text="#111827",
        pdf_muted_text="#4B5563",
        pdf_accent="#1D4ED8",
        pdf_accent_soft="#EFF6FF",
        pdf_border="#CBD5E1",
        pdf_callout_bg="#F8FAFC",
        pdf_font_size_pt=11.5,
        pdf_heading_scale=1.12,
        # Vibrant screen PPTX
        pptx_bg="#FFFDF7",
        pptx_card_bg="#FFFFFF",
        pptx_text="#1E293B",
        pptx_muted_text="#475569",
        pptx_accent="#EA580C",
        pptx_secondary="#0D9488",
        pptx_border="#FED7AA",
        pptx_title_font_pt=26,
        pptx_body_font_pt=16,
        pptx_is_dark=False,
    ),
    ClassBand.CLASSES_9_12: ThemeTokens(
        class_band=ClassBand.CLASSES_9_12,
        label="Board Mastery (Classes 9-12)",
        # Print-safe white PDF
        pdf_bg="#FFFFFF",
        pdf_text="#0F172A",
        pdf_muted_text="#475569",
        pdf_accent="#1E3A8A",
        pdf_accent_soft="#F1F5F9",
        pdf_border="#94A3B8",
        pdf_callout_bg="#F8FAFC",
        pdf_font_size_pt=10.5,
        pdf_heading_scale=1.05,
        # Structured formula-highlighted PPTX
        pptx_bg="#F8FAFC",
        pptx_card_bg="#FFFFFF",
        pptx_text="#0F172A",
        pptx_muted_text="#475569",
        pptx_accent="#1D4ED8",
        pptx_secondary="#0F766E",
        pptx_border="#CBD5E1",
        pptx_title_font_pt=24,
        pptx_body_font_pt=15,
        pptx_is_dark=False,
    ),
    ClassBand.COLLEGE: ThemeTokens(
        class_band=ClassBand.COLLEGE,
        label="Engineering & UG (College)",
        # Print-safe white PDF
        pdf_bg="#FFFFFF",
        pdf_text="#09090B",
        pdf_muted_text="#3F3F46",
        pdf_accent="#27272A",
        pdf_accent_soft="#F4F4F5",
        pdf_border="#D4D4D8",
        pdf_callout_bg="#FAFAFA",
        pdf_font_size_pt=10.0,
        pdf_heading_scale=1.0,
        # Minimal technical engineering PPTX
        pptx_bg="#0F172A",
        pptx_card_bg="#1E293B",
        pptx_text="#F8FAFC",
        pptx_muted_text="#CBD5E1",
        pptx_accent="#38BDF8",
        pptx_secondary="#818CF8",
        pptx_border="#334155",
        pptx_title_font_pt=23,
        pptx_body_font_pt=14,
        pptx_is_dark=True,
    ),
}


def get_theme(class_band: ClassBand) -> ThemeTokens:
    return THEME_REGISTRY[class_band]

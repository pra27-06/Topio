from app.schemas.common import ClassBand, StrictBaseModel


class ThemeTokens(StrictBaseModel):
    class_band: ClassBand
    pdf_bg: str
    pdf_text: str
    pdf_accent: str
    pdf_muted_bg: str
    pptx_bg: str
    pptx_accent: str
    pptx_secondary: str
    base_font_pt: int


THEME_REGISTRY: dict[ClassBand, ThemeTokens] = {
    ClassBand.CLASSES_6_8: ThemeTokens(
        class_band=ClassBand.CLASSES_6_8,
        pdf_bg="#FFFFFF",
        pdf_text="#111827",
        pdf_accent="#2563EB",
        pdf_muted_bg="#F3F4F6",
        pptx_bg="#FFFDF7",
        pptx_accent="#EA580C",
        pptx_secondary="#0D9488",
        base_font_pt=12,
    ),
    ClassBand.CLASSES_9_12: ThemeTokens(
        class_band=ClassBand.CLASSES_9_12,
        pdf_bg="#FFFFFF",
        pdf_text="#0F172A",
        pdf_accent="#1E40AF",
        pdf_muted_bg="#F8FAFC",
        pptx_bg="#F8FAFC",
        pptx_accent="#1D4ED8",
        pptx_secondary="#0F766E",
        base_font_pt=11,
    ),
    ClassBand.COLLEGE: ThemeTokens(
        class_band=ClassBand.COLLEGE,
        pdf_bg="#FFFFFF",
        pdf_text="#09090B",
        pdf_accent="#3F3F46",
        pdf_muted_bg="#F4F4F5",
        pptx_bg="#0F172A",
        pptx_accent="#38BDF8",
        pptx_secondary="#818CF8",
        base_font_pt=10,
    ),
}

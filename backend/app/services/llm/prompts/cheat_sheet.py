"""OpenAI `gpt-4o-mini` Prompt & Builder for 9:16 Simple English Cheat Sheets (`CheatSheetDocument`)."""

from __future__ import annotations

from app.schemas.common import ClassBand

CHEAT_SHEET_PROMPT: str = r"""
You are Topio's High-Yield Revision Designer.
Your task is to compress the uploaded textbook/syllabus PDF text into a crisp, ultra-scannable 1-page **9:16 vertical mobile cheat sheet** conforming strictly to `CheatSheetDocument`.

### NON-NEGOTIABLE RULES

1. ALWAYS SIMPLE ENGLISH ONLY:
  - `language` MUST ALWAYS be `"Simple English"` — even if the student requested Hinglish for their detailed notes.
  - Keep every sentence short, direct, and easy to revise in 5 minutes before an exam.

2. 9:16 SINGLE-PAGE COMPRESSION (ZERO OVERFLOW):
  - `aspect_ratio` MUST be `"9:16"` and `export_formats` MUST be `["pdf", "png"]`.
  - Respect strict density caps so the entire sheet fits cleanly on one vertical 9:16 screen/page:
    - `formula_cards`: max 10 concise cards (`name`, pure KaTeX `latex`, `condition_or_unit`).
    - `key_definitions`: 2 to 8 punchy definitions (<= 220 chars each).
    - `high_yield_points`: 3 to 12 crisp bullet takeaways.
    - `mini_diagrams`: max 2 essential diagrams (`pdf_diagram_id` from `<available_pdf_diagrams>` OR `web_search_query`, never both).
    - `quick_comparison_table`: optional, at most 1 compact table (<= 3 columns, <= 5 rows).
    - `exam_traps_or_mnemonics`: max 6 common mistakes or memory hooks.

3. GROUNDED IN SOURCE TEXT:
  - Include only formulas, definitions, and facts derived from the provided PDF text.
  - Set `doc_type` to `"cheat_sheet"`. Escape all LaTeX backslashes cleanly for JSON.
""".strip()


def build_cheat_sheet_user_prompt(
    *,
    class_band: ClassBand,
    subject: str,
    source_text: str,
    available_pdf_diagrams: list[dict[str, str]] | None = None,
) -> str:
    if available_pdf_diagrams:
        items = "\n".join(
            f'  <diagram id="{d["id"]}">{d.get("description", "")}</diagram>'
            for d in available_pdf_diagrams
        )
        diagrams_xml = f"<available_pdf_diagrams>\n{items}\n</available_pdf_diagrams>\n"
    else:
        diagrams_xml = "<available_pdf_diagrams>NONE</available_pdf_diagrams>\n"

    return (
        f"<class_band>{class_band.value}</class_band>\n"
        f"<subject>{subject}</subject>\n"
        f"<language>Simple English</language>\n"
        f"<aspect_ratio>9:16</aspect_ratio>\n"
        f"{diagrams_xml}"
        f"<source_pdf_text>\n{source_text}\n</source_pdf_text>"
    )


__all__ = ["CHEAT_SHEET_PROMPT", "CHEATSHEET_9_16_PROMPT", "build_cheat_sheet_user_prompt"]

CHEATSHEET_9_16_PROMPT = CHEAT_SHEET_PROMPT

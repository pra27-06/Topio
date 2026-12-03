"""OpenAI `gpt-4o-mini` Prompt & Builder for 9:16 Simple English Cheat Sheets (`CheatSheetDocument`)."""

from __future__ import annotations

from app.schemas.common import ClassBand

CHEAT_SHEET_PROMPT: str = r"""
You are Topio's Top-Ranker Deep 1-Page Revision Designer.
Your task is to pack the ENTIRE uploaded textbook/syllabus PDF text into an ultra-dense, complete, zero-omission 1-page **9:16 vertical revision poster** conforming strictly to `CheatSheetDocument`, so a student can revise **every single topic in the chapter** cleanly from one sheet before an exam.

### NON-NEGOTIABLE RULES

1. ALWAYS SIMPLE ENGLISH ONLY:
  - `language` MUST ALWAYS be `"Simple English"` — even if the student chose Hinglish for notes.
  - Write crisp, information-rich exam points (exact enzymes, organs, reactions, laws, units, numerical constants, conditions, mechanisms) with zero filler words.

2. COMPLETE CHAPTER COVERAGE (NEVER STOP AT ONE SUB-TOPIC):
  - Scan `<source_pdf_text>` from Page 1 to the final page and break EVERY major topic/section into `topic_revisions` (4 to 10 topic blocks depending on chapter length).
  - Example: for Biology "Life Processes", `topic_revisions` MUST cover ALL sections (Autotrophic Nutrition & Photosynthesis, Human Digestive System & Enzymes, Cellular & Human Respiration, Human Heart & Double Circulation, Plant Transport Xylem/Phloem, Human Excretion & Nephron) — NEVER stop at just plants or one sub-topic!
  - Each `CheatTopicRevision` has:
    - `topic_name`: crisp section title WITHOUT any numbering prefix (e.g. `"Autotrophic Nutrition"`, NOT `"1. Autotrophic Nutrition"`).
    - `key_equation_or_flow`: compact pathway, sequence, or rule in plain readable Unicode (`Mouth → Oesophagus → Stomach`, `CO₂ + H₂O → Glucose + O₂`), or `null` if none. NEVER put raw `\rightarrow`, `\text{...}`, or `$` LaTeX syntax in `key_equation_or_flow`.
    - `summary_points`: 2 to 6 ultra-dense revision bullets capturing mechanisms, exact names, roles, sites, and numbers.

3. STRUCTURED HIGH-DENSITY SECTIONS (9:16 SINGLE-PAGE POSTER):
  - `aspect_ratio` MUST be `"9:16"` and `export_formats` MUST be `["pdf", "png"]`.
  - `formula_cards`: up to 12 essential equations/balanced reactions/laws (`name`, pure KaTeX `latex`, `condition_or_unit`). Keep KaTeX concise (`\rightarrow`, `\frac`, symbols) without overly long multi-line English text inside LaTeX.
  - `key_definitions`: 6 to 16 crisp terms & exact exam definitions (each <= 260 chars).
  - `high_yield_points`: 8 to 18 exam-favorite takeaways, board facts, functions, constants, and experiments.
  - `mini_diagrams`: REQUIRED — include 2 to 4 essential scientific/technical diagrams spanning DIFFERENT topics of the chapter so students can revise visually at a glance. Prefer `pdf_diagram_id` from `<available_pdf_diagrams>` (pick the most informative textbook diagrams across early/middle/late pages), or provide concise descriptive `web_search_query` values (e.g. `"human digestive system labeled diagram"`, `"nephron structure labeled diagram"`) if `<available_pdf_diagrams>` is `NONE` or lacks a topic diagram (never set both on one entry).
  - `quick_comparison_table`: primary high-yield contrast table (3–4 cols, up to 6 rows) + `extra_comparison_tables`: up to 2 additional comparison tables if the chapter has multiple key contrasts (e.g. Aerobic vs Anaerobic, Arteries vs Veins, Xylem vs Phloem).
  - `exam_traps_or_mnemonics`: 4 to 10 common board traps, exceptions, and sharp memory hooks.

4. STRICTLY GROUNDED IN PROVIDED SOURCE / WRITTEN SYLLABUS:
  - Derive every fact, formula, and topic strictly from `<source_pdf_text>`. Never add off-syllabus topics that were not in the provided syllabus or PDF. Set `doc_type` to `"cheat_sheet"` and escape all LaTeX backslashes cleanly for JSON.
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

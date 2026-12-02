"""Multi-Model LLM Router (Locked v1 Routing Rules).

- OpenAI (`gpt-4o-mini`):
    * School Notes (Hinglish & English) -> `SchoolNotesDocument`
    * 9:16 Simple English Cheat Sheets  -> `CheatSheetDocument`
- Google Gemini (`gemini-2.5-flash`, `max_output_tokens=16384`):
    * CBSE Blueprint Question Papers  -> `CbseQuestionPaperDocument`
    * College / B.Tech Notes & PPT    -> `CollegeNotesDocument`
"""

from app.schemas.common import LLMModelName, OutputKind


def select_model(output_kind: OutputKind) -> LLMModelName:
    if output_kind in (OutputKind.SCHOOL_NOTES, OutputKind.CHEAT_SHEET):
        return LLMModelName.GPT_4O_MINI
    if output_kind in (OutputKind.CBSE_PAPER, OutputKind.COLLEGE_NOTES):
        return LLMModelName.GEMINI_2_5_FLASH
    raise ValueError(f"Unsupported output_kind: {output_kind}")

from app.services.llm.prompts.cbse_and_college import (
    CBSE_BLUEPRINTS,
    CBSE_PAPER_PROMPT,
    CBSE_PAPER_RESPONSE_SCHEMA,
    COLLEGE_NOTES_PROMPT,
    COLLEGE_NOTES_RESPONSE_SCHEMA,
    build_cbse_user_prompt,
    build_college_user_prompt,
)
from app.services.llm.prompts.cheat_sheet import (
    CHEAT_SHEET_PROMPT,
    build_cheat_sheet_user_prompt,
)
from app.services.llm.prompts.school_notes import (
    SCHOOL_NOTES_PROMPT,
    build_school_notes_user_prompt,
)

__all__ = [
    "CBSE_BLUEPRINTS",
    "CBSE_PAPER_PROMPT",
    "CBSE_PAPER_RESPONSE_SCHEMA",
    "CHEAT_SHEET_PROMPT",
    "COLLEGE_NOTES_PROMPT",
    "COLLEGE_NOTES_RESPONSE_SCHEMA",
    "SCHOOL_NOTES_PROMPT",
    "build_cbse_user_prompt",
    "build_cheat_sheet_user_prompt",
    "build_college_user_prompt",
    "build_school_notes_user_prompt",
]

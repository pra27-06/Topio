"""AI Doubt Solver Chat Endpoint (`POST /v1/chat/ask`) for instant topic & material Q&A."""

from __future__ import annotations

import base64
import logging
import re
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.auth import AuthenticatedUser, get_current_user
from app.schemas.common import GenerationMode, OutputLanguage
from app.services.llm.gemini_client import GeminiLLMClient

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["Doubt Solver"])

_IMAGE_DATA_URL_RE = re.compile(
    r"^data:(image/(?:png|jpeg|jpg|webp));base64,([A-Za-z0-9+/=]+)$"
)
_MAX_CONTEXT_CHARS = 18000
_MAX_IMAGE_BYTES = 6 * 1024 * 1024


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=8000)


class DoubtChatRequest(BaseModel):
    messages: list[ChatTurn] = Field(..., min_length=1, max_length=20)
    language: OutputLanguage = OutputLanguage.HINGLISH
    subject: Optional[str] = Field(default=None, max_length=120)
    mode: Optional[GenerationMode] = None
    study_context: Optional[str] = Field(default=None, max_length=25000)
    image_data_url: Optional[str] = None


class DoubtChatResponse(BaseModel):
    reply_markdown: str
    model_used: str


_DOUBT_CHAT_PROMPT = """
You are Topio's Expert AI Doubt Solver — fast, crystal-clear, warm, and thorough like the best 1-on-1 tutor.

Your goal is to clear any student or teacher's doubt within seconds using well-structured Markdown so they walk away 100% confident for their school/board/college exams:

1. STRUCTURE & CLARITY (CHATGPT-GRADE POLISH):
   - Lead immediately with a sharp **1–2 sentence intuition / direct answer** so the learner gets the core idea right away.
   - Break complex answers into crisp **headings (`###`)**, **bullet points**, **numbered steps**, or **comparison tables**.
   - Define any unfamiliar technical word cleanly in simple terms.

2. LANGUAGE MODE:
   - **`Hinglish`**: Explain warmly in clear WhatsApp-style Hindi-English mix (e.g. `"Dekho, jab hum pointer pass karte hain toh original memory address access hota hai..."`) while keeping technical keywords, code, headings, and formulas in accurate English!
   - **`Formal English`**: Clear, engaging, beginner-friendly academic English.

3. CODING & MATH EXCELLENCE:
   - Whenever coding/programming is involved, provide **clean, complete, runnable fenced code blocks** (e.g. ```cpp or ```python) AND a concise **line-by-line / dry-run explanation** showing exact output!
   - For math, physics, or derivations, write neat LaTeX math wrapped in `$...$` (inline) or `$$...$$` (display) on separate lines, explaining every substitution clearly.

4. UPLOADED STUDY MATERIAL GROUNDING:
   - If `<uploaded_study_material_context>` is provided and the user asks about their chapter, PDF, syllabus, PYQ, or generated notes/questions, anchor your explanation directly to that material first, then clarify further with examples.
   - If their question goes beyond the excerpt or is a general subject doubt, solve it completely from first principles with exam-scoring tips!
""".strip()


def get_doubt_llm_client() -> GeminiLLMClient:
    return GeminiLLMClient()


@router.post("/ask", response_model=DoubtChatResponse, status_code=status.HTTP_200_OK)
async def ask_doubt(
    req: DoubtChatRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    llm_client: GeminiLLMClient = Depends(get_doubt_llm_client),
) -> DoubtChatResponse:
    """Resolve a student or teacher's doubt using active study context and conversation history."""
    image_bytes: bytes | None = None
    image_mime: str | None = None
    if req.image_data_url:
        m = _IMAGE_DATA_URL_RE.match(req.image_data_url.strip())
        if not m:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported image format. Please attach a PNG, JPG, or WEBP image.",
            )
        image_mime = "image/jpeg" if m.group(1) == "image/jpg" else m.group(1)
        try:
            image_bytes = base64.b64decode(m.group(2), validate=True)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid image attachment.",
            ) from exc
        if len(image_bytes) > _MAX_IMAGE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Attached doubt image exceeds 6 MB limit.",
            )

    parts: list[str] = [
        f"<language_mode>{req.language.value}</language_mode>",
        f"<user_role>{user.role}</user_role>",
    ]
    if req.mode:
        parts.append(f"<track_mode>{req.mode.value}</track_mode>")
    if req.subject and req.subject.strip():
        parts.append(f"<subject>{req.subject.strip()}</subject>")
    if req.study_context and req.study_context.strip():
        ctx = req.study_context.strip()
        if len(ctx) > _MAX_CONTEXT_CHARS:
            ctx = ctx[:_MAX_CONTEXT_CHARS] + "\n...[truncated for fast chat response]"
        parts.append(f"<uploaded_study_material_context>\n{ctx}\n</uploaded_study_material_context>")

    recent_turns = req.messages[-12:]
    history_lines = "\n".join(
        f"[{turn.role.upper()}]: {turn.content.strip()}" for turn in recent_turns
    )
    parts.append(f"<conversation>\n{history_lines}\n</conversation>")
    parts.append(
        "Answer the latest [USER] message directly, clearly, and completely in Markdown."
    )

    try:
        reply_md, model_used = await llm_client.answer_doubt_chat(
            system_instruction=_DOUBT_CHAT_PROMPT,
            prompt_text="\n\n".join(parts),
            image_bytes=image_bytes,
            image_mime_type=image_mime,
        )
    except Exception as exc:
        logger.exception("Doubt chat generation failed for user %s", user.user_id)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI Tutor could not respond right now: {exc}",
        ) from exc

    if not reply_md:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI Tutor returned an empty response. Please rephrase your question.",
        )

    return DoubtChatResponse(reply_markdown=reply_md, model_used=model_used)

"""Chat consultation schemas."""

from enum import StrEnum

from pydantic import Field, field_validator

from app.schemas.common import ApiResponse, StrictModel
from app.schemas.intent import IntentLabel

MAX_HISTORY_TURNS = 4


class ChatRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"


class GuardrailAction(StrEnum):
    ALLOWED = "allowed"
    BLOCKED_MEDICAL = "blocked_medical"
    BLOCKED_OUT_OF_CONTEXT = "blocked_out_of_context"
    BLOCKED_INJECTION = "blocked_injection"
    BLOCKED_INVALID_INPUT = "blocked_invalid_input"
    FALLBACK = "fallback"


class ChatTurn(StrictModel):
    role: ChatRole
    content: str = Field(min_length=1, max_length=1000)


class ChatRequest(StrictModel):
    message: str = Field(min_length=1, max_length=500)
    session_id: str | None = Field(default=None, min_length=1, max_length=128)
    conversation_history: list[ChatTurn] = Field(default_factory=list, max_length=20)

    @field_validator("conversation_history")
    @classmethod
    def keep_recent_history(cls, history: list[ChatTurn]) -> list[ChatTurn]:
        """Keep only the most recent turns to bound prompt size."""
        return history[-MAX_HISTORY_TURNS:]


class Citation(StrictModel):
    chunk_id: str = Field(min_length=1, max_length=128)
    source_title: str = Field(min_length=1, max_length=255)
    relevance_score: float = Field(ge=0.0, le=1.0)


class ChatReply(StrictModel):
    reply: str = Field(min_length=1)
    intent: IntentLabel | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    guardrail_action: GuardrailAction = GuardrailAction.ALLOWED
    citations: list[Citation] = Field(default_factory=list)
    suggested_cta: str | None = Field(default=None, max_length=255)


ChatResponse = ApiResponse[ChatReply]

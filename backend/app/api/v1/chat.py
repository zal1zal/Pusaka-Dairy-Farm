"""AI consultation chat API endpoint."""

from functools import lru_cache

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse

from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.common import ErrorCode, ErrorDetail, ErrorResponse
from app.services.ai.llm_client import (
    LLMQuotaExceededError,
    LLMServiceUnavailableError,
    LLMTimeoutError,
)
from app.services.ai.rag_service import RAGService

router = APIRouter(prefix="/api/v1", tags=["AI Chatbot"])


@lru_cache(maxsize=1)
def get_rag_service() -> RAGService:
    """Provide a singleton RAGService instance for the API worker."""
    return RAGService()


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Consult the AI chatbot",
    responses={
        422: {"model": ErrorResponse, "description": "Validation error"},
        429: {"model": ErrorResponse, "description": "LLM quota exceeded"},
        503: {"model": ErrorResponse, "description": "AI service unavailable"},
    },
)
def chat(
    payload: ChatRequest,
    rag_service: RAGService = Depends(get_rag_service),
) -> ChatResponse | JSONResponse:
    """Process a customer question through guardrails, intent routing, and RAG."""
    try:
        return rag_service.answer(payload)
    except LLMQuotaExceededError as exc:
        error_body = ErrorResponse(
            error=ErrorDetail(
                code=ErrorCode.LLM_QUOTA_EXCEEDED,
                message=str(exc),
            )
        )
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content=error_body.model_dump(mode="json"),
        )
    except (LLMTimeoutError, LLMServiceUnavailableError) as exc:
        code = (
            ErrorCode.LLM_TIMEOUT
            if isinstance(exc, LLMTimeoutError)
            else ErrorCode.SERVICE_UNAVAILABLE
        )
        error_body = ErrorResponse(
            error=ErrorDetail(code=code, message=str(exc))
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=error_body.model_dump(mode="json"),
        )


"""AI consultation chat API endpoint."""

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse

from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.common import ErrorCode, ErrorDetail, ErrorResponse
from app.services.ai.llm_client import (
    LLMClient,
    LLMQuotaExceededError,
    LLMServiceUnavailableError,
    LLMTimeoutError,
)
from app.services.ai.rag_service import RAGService
from app.services.ai.website_knowledge import website_documents

router = APIRouter(prefix="/api/v1", tags=["AI Chatbot"])


def get_rag_service(request: Request) -> RAGService:
    """Isolate mutable retrieval indexes and catalog snapshots per request."""
    state = request.app.state
    secret = state.chat_gemini_api_key
    return RAGService(
        llm_client=LLMClient(api_key=secret.get_secret_value() if secret else None),
        documents=lambda intent: website_documents(intent, state.session_factory),
    )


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
        error_body = ErrorResponse(error=ErrorDetail(code=code, message=str(exc)))
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=error_body.model_dump(mode="json"),
        )

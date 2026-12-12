"""AI question-trends summarizer and weekly performance report endpoints."""

from functools import lru_cache

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse

from app.schemas.common import ErrorCode, ErrorDetail, ErrorResponse
from app.schemas.report import (
    QuestionTrendsRequest,
    QuestionTrendsResponse,
    WeeklyReportRequest,
    WeeklyReportResponse,
)
from app.services.ai.llm_client import (
    LLMQuotaExceededError,
    LLMServiceUnavailableError,
    LLMTimeoutError,
)
from app.services.ai.summarizer_service import QuestionTrendsSummarizerService
from app.services.ai.weekly_report_service import WeeklyReportService

router = APIRouter(prefix="/api/v1/reports", tags=["Reports"])


@lru_cache(maxsize=1)
def get_summarizer_service() -> QuestionTrendsSummarizerService:
    """Provide a singleton QuestionTrendsSummarizerService."""
    return QuestionTrendsSummarizerService()


@lru_cache(maxsize=1)
def get_weekly_report_service() -> WeeklyReportService:
    """Provide a singleton WeeklyReportService."""
    return WeeklyReportService()


def _map_llm_error(exc: Exception) -> JSONResponse:
    if isinstance(exc, LLMQuotaExceededError):
        body = ErrorResponse(
            error=ErrorDetail(
                code=ErrorCode.LLM_QUOTA_EXCEEDED,
                message=str(exc),
            )
        )
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content=body.model_dump(mode="json"),
        )
    code = (
        ErrorCode.LLM_TIMEOUT
        if isinstance(exc, LLMTimeoutError)
        else ErrorCode.SERVICE_UNAVAILABLE
    )
    body = ErrorResponse(error=ErrorDetail(code=code, message=str(exc)))
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content=body.model_dump(mode="json"),
    )


@router.post(
    "/question-trends",
    response_model=QuestionTrendsResponse,
    summary="Summarize customer question trends",
    responses={
        422: {"model": ErrorResponse, "description": "Validation error"},
        429: {"model": ErrorResponse, "description": "LLM quota exceeded"},
        503: {"model": ErrorResponse, "description": "Report service unavailable"},
    },
)
def question_trends(
    payload: QuestionTrendsRequest,
    service: QuestionTrendsSummarizerService = Depends(get_summarizer_service),
) -> QuestionTrendsResponse | JSONResponse:
    """Aggregate anonymized chatbot logs and summarize recurring customer topics."""
    try:
        return service.summarize(payload)
    except (LLMQuotaExceededError, LLMTimeoutError, LLMServiceUnavailableError) as exc:
        return _map_llm_error(exc)


@router.post(
    "/weekly-performance",
    response_model=WeeklyReportResponse,
    summary="Generate the weekly performance report",
    responses={
        422: {"model": ErrorResponse, "description": "Validation error"},
        429: {"model": ErrorResponse, "description": "LLM quota exceeded"},
        503: {"model": ErrorResponse, "description": "Report service unavailable"},
    },
)
def weekly_performance(
    payload: WeeklyReportRequest,
    service: WeeklyReportService = Depends(get_weekly_report_service),
) -> WeeklyReportResponse | JSONResponse:
    """Generate a weekly MSME performance summary around locked KPIs."""
    try:
        return service.generate(payload)
    except (LLMQuotaExceededError, LLMTimeoutError, LLMServiceUnavailableError) as exc:
        return _map_llm_error(exc)


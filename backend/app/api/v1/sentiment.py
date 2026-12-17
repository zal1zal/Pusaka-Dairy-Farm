"""Sentiment classification, showcase, and priority alert endpoints."""

from __future__ import annotations

import time
import uuid

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.schemas.common import ErrorCode, ErrorDetail, ErrorResponse, ResponseMeta
from app.schemas.sentiment import (
    PriorityAlertsResponse,
    SentimentBatchRequest,
    SentimentBatchResponse,
    SentimentPredictRequest,
    SentimentPredictResponse,
    SentimentShowcaseResponse,
)
from app.services.ai.sentiment_classifier import (
    MODEL_VERSION,
    list_priority_alerts,
    list_showcase_testimonials,
    predict_sentiment,
)

router = APIRouter(prefix="/api/v1/sentiment", tags=["Sentiment"])


def _service_unavailable_response(request_id: str, exc: Exception) -> JSONResponse:
    error = ErrorResponse(
        error=ErrorDetail(
            code=ErrorCode.SERVICE_UNAVAILABLE,
            message=f"Model sentimen belum tersedia: {exc}",
            request_id=request_id,
        )
    )
    return JSONResponse(status_code=503, content=error.model_dump(mode="json"))


@router.post("/predict", response_model=SentimentPredictResponse)
def predict_single_sentiment(
    payload: SentimentPredictRequest,
) -> SentimentPredictResponse | JSONResponse:
    request_id = f"sent-{uuid.uuid4().hex[:12]}"
    started = time.perf_counter()
    try:
        prediction = predict_sentiment(
            text=payload.text,
            review_id=payload.review_id,
            record_result=True,
        )
    except Exception as exc:
        return _service_unavailable_response(request_id, exc)

    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    return SentimentPredictResponse(
        data=prediction,
        meta=ResponseMeta(
            request_id=request_id,
            latency_ms=elapsed_ms,
            model_version=MODEL_VERSION,
        ),
    )


@router.post("/batch", response_model=SentimentBatchResponse)
def predict_batch_sentiment(
    payload: SentimentBatchRequest,
) -> SentimentBatchResponse | JSONResponse:
    request_id = f"sent-batch-{uuid.uuid4().hex[:12]}"
    started = time.perf_counter()
    try:
        predictions = [
            predict_sentiment(
                text=item.text,
                review_id=item.review_id,
                record_result=True,
            )
            for item in payload.items
        ]
    except Exception as exc:
        return _service_unavailable_response(request_id, exc)

    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    return SentimentBatchResponse(
        data=predictions,
        meta=ResponseMeta(
            request_id=request_id,
            latency_ms=elapsed_ms,
            model_version=MODEL_VERSION,
        ),
    )


@router.get("/showcase", response_model=SentimentShowcaseResponse)
def get_sentiment_showcase(limit: int = 20) -> SentimentShowcaseResponse:
    request_id = f"sent-show-{uuid.uuid4().hex[:12]}"
    started = time.perf_counter()
    items = list_showcase_testimonials(limit=max(1, min(limit, 50)))
    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    return SentimentShowcaseResponse(
        data=items,
        meta=ResponseMeta(
            request_id=request_id,
            latency_ms=elapsed_ms,
            model_version=MODEL_VERSION,
        ),
    )


@router.get("/priority-alerts", response_model=PriorityAlertsResponse)
def get_priority_alerts(limit: int = 20) -> PriorityAlertsResponse:
    request_id = f"sent-alert-{uuid.uuid4().hex[:12]}"
    started = time.perf_counter()
    items = list_priority_alerts(limit=max(1, min(limit, 50)))
    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    return PriorityAlertsResponse(
        data=items,
        meta=ResponseMeta(
            request_id=request_id,
            latency_ms=elapsed_ms,
            model_version=MODEL_VERSION,
        ),
    )


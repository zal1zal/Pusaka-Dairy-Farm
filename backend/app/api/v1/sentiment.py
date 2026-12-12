"""Sentiment prediction endpoints.

The router carries its full path so it can be mounted as-is; whoever wires
the combined app later should include it without an extra prefix. The
showcase and priority-alert GET endpoints read from the database, which
is dashboard territory, so only prediction lives here for now.
"""

import time
import uuid

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.schemas.common import ErrorCode, ErrorDetail, ErrorResponse, ResponseMeta
from app.schemas.sentiment import (
    SentimentBatchRequest,
    SentimentBatchResponse,
    SentimentPredictRequest,
    SentimentPredictResponse,
)
from app.services.ai.sentiment_classifier import (
    MODEL_VERSION,
    predict_sentiment,
    predict_sentiment_batch,
)

router = APIRouter(prefix="/api/v1/sentiment", tags=["sentiment"])


def _unavailable(request_id: str) -> JSONResponse:
    error = ErrorResponse(
        error=ErrorDetail(
            code=ErrorCode.SERVICE_UNAVAILABLE,
            message="Sentiment service is not available right now.",
        ),
        meta=ResponseMeta(request_id=request_id),
    )
    return JSONResponse(status_code=503, content=error.model_dump())


@router.post("/predict", response_model=SentimentPredictResponse)
def predict(request: SentimentPredictRequest):
    request_id = uuid.uuid4().hex
    started = time.perf_counter()
    try:
        prediction = predict_sentiment(request.text, request.review_id)
    except (FileNotFoundError, ValueError):
        return _unavailable(request_id)
    return SentimentPredictResponse(
        data=prediction,
        meta=ResponseMeta(
            request_id=request_id,
            latency_ms=round((time.perf_counter() - started) * 1000, 2),
            model_version=MODEL_VERSION,
        ),
    )


@router.post("/batch", response_model=SentimentBatchResponse)
def predict_batch(request: SentimentBatchRequest):
    request_id = uuid.uuid4().hex
    started = time.perf_counter()
    try:
        predictions = predict_sentiment_batch(
            [(item.text, item.review_id) for item in request.items]
        )
    except (FileNotFoundError, ValueError):
        return _unavailable(request_id)
    return SentimentBatchResponse(
        data=predictions,
        meta=ResponseMeta(
            request_id=request_id,
            latency_ms=round((time.perf_counter() - started) * 1000, 2),
            model_version=MODEL_VERSION,
        ),
    )

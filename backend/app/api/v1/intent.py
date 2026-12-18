"""Intent prediction endpoint.

The router carries its full path so it can be mounted as-is; whoever wires
the combined app later should include it without an extra prefix.
"""

import time
import uuid

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.schemas.common import ErrorCode, ErrorDetail, ErrorResponse, ResponseMeta
from app.schemas.intent import IntentPredictRequest, IntentPredictResponse
from app.services.ai.intent_classifier import MODEL_VERSION, predict_intent

router = APIRouter(prefix="/api/v1/intent", tags=["intent"])


@router.post("/predict", response_model=IntentPredictResponse)
def predict(request: IntentPredictRequest):
    request_id = uuid.uuid4().hex
    started = time.perf_counter()
    try:
        prediction = predict_intent(request.text)
    except (FileNotFoundError, ValueError):
        # Training data missing is a deployment problem, not a bad request,
        # so say so plainly instead of returning a made-up label.
        error = ErrorResponse(
            error=ErrorDetail(
                code=ErrorCode.SERVICE_UNAVAILABLE,
                message="Intent service is not available right now.",
            ),
            meta=ResponseMeta(request_id=request_id),
        )
        return JSONResponse(status_code=503, content=error.model_dump())
    return IntentPredictResponse(
        data=prediction,
        meta=ResponseMeta(
            request_id=request_id,
            latency_ms=round((time.perf_counter() - started) * 1000, 2),
            model_version=MODEL_VERSION,
        ),
    )

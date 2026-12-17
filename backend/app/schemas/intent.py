"""Intent classification schemas."""

from enum import StrEnum

from pydantic import Field, field_validator

from app.schemas.common import ApiResponse, StrictModel


class IntentLabel(StrEnum):
    NUTRITION_EDUCATION = "nutrition_education"
    PRODUCT_PACKAGE_RECOMMENDATION = "product_package_recommendation"
    DOSAGE_AND_SERVING_GUIDE = "dosage_and_serving_guide"
    PURCHASE_AND_ORDER_INFO = "purchase_and_order_info"
    MEDICAL_RESTRICTED = "medical_restricted"
    OUT_OF_CONTEXT = "out_of_context"


class IntentPredictRequest(StrictModel):
    text: str = Field(min_length=2, max_length=500)


class IntentPrediction(StrictModel):
    intent: IntentLabel
    confidence: float = Field(ge=0.0, le=1.0)
    scores: dict[IntentLabel, float] = Field(default_factory=dict)

    @field_validator("scores")
    @classmethod
    def validate_scores(cls, scores: dict[IntentLabel, float]) -> dict[IntentLabel, float]:
        for label, score in scores.items():
            if not 0.0 <= score <= 1.0:
                raise ValueError(f"score for {label} must be between 0 and 1")
        return scores


IntentPredictResponse = ApiResponse[IntentPrediction]

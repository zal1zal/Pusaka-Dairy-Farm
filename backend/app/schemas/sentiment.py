"""Sentiment showcase and priority alert schemas."""

from datetime import datetime
from enum import StrEnum

from pydantic import Field, field_validator

from app.schemas.common import ApiResponse, StrictModel


class SentimentLabel(StrEnum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"


class PriorityLevel(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SentimentPredictRequest(StrictModel):
    text: str = Field(min_length=2, max_length=1000)
    review_id: str | None = Field(default=None, min_length=1, max_length=128)


class SentimentBatchRequest(StrictModel):
    items: list[SentimentPredictRequest] = Field(min_length=1, max_length=100)


class SentimentPrediction(StrictModel):
    review_id: str | None = None
    label: SentimentLabel
    confidence: float = Field(ge=0.0, le=1.0)
    scores: dict[SentimentLabel, float] = Field(default_factory=dict)
    is_showcase_candidate: bool = False
    is_priority_alert: bool = False
    priority_level: PriorityLevel | None = None
    alert_reason: str | None = Field(default=None, max_length=255)

    @field_validator("scores")
    @classmethod
    def validate_scores(
        cls, scores: dict[SentimentLabel, float]
    ) -> dict[SentimentLabel, float]:
        for label, score in scores.items():
            if not 0.0 <= score <= 1.0:
                raise ValueError(f"score for {label} must be between 0 and 1")
        return scores


class Testimonial(StrictModel):
    id: str = Field(min_length=1, max_length=128)
    text: str = Field(min_length=1, max_length=1000)
    label: SentimentLabel
    confidence: float = Field(ge=0.0, le=1.0)
    benefit_topics: list[str] = Field(default_factory=list, max_length=10)
    created_at: datetime | None = None


class PriorityAlert(Testimonial):
    priority_level: PriorityLevel = PriorityLevel.HIGH
    alert_reason: str = Field(min_length=1, max_length=255)


SentimentPredictResponse = ApiResponse[SentimentPrediction]
SentimentBatchResponse = ApiResponse[list[SentimentPrediction]]
SentimentShowcaseResponse = ApiResponse[list[Testimonial]]
PriorityAlertsResponse = ApiResponse[list[PriorityAlert]]

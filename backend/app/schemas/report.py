"""Question trend summarizer and weekly report schemas.

All numbers in these payloads are computed in Python. The LLM only writes
narrative text around locked metrics, never new figures.
"""

from datetime import date, datetime

from pydantic import Field, model_validator

from app.schemas.common import ApiResponse, StrictModel
from app.schemas.intent import IntentLabel


class ReportPeriod(StrictModel):
    start: date
    end: date

    @model_validator(mode="after")
    def validate_range(self) -> "ReportPeriod":
        if self.end < self.start:
            raise ValueError("period end must not be before period start")
        return self


class ChatQuestionLog(StrictModel):
    timestamp: datetime
    message: str = Field(min_length=1, max_length=500)
    predicted_intent: IntentLabel | None = None
    guardrail_blocked: bool = False


class QuestionTrendsRequest(StrictModel):
    period: ReportPeriod
    questions: list[ChatQuestionLog] = Field(default_factory=list, max_length=5000)


class IntentDistributionItem(StrictModel):
    intent: IntentLabel
    count: int = Field(ge=0)
    percentage: float = Field(ge=0.0, le=100.0)


class QuestionTrends(StrictModel):
    period: ReportPeriod
    total_questions: int = Field(ge=0)
    guardrail_blocked_count: int = Field(ge=0)
    intent_distribution: list[IntentDistributionItem] = Field(default_factory=list)
    key_customer_questions_summary: list[str] = Field(default_factory=list)
    marketing_and_faq_recommendations: list[str] = Field(default_factory=list)


class WeeklyMetrics(StrictModel):
    """Aggregated metrics supplied by the dashboard and sales modules.

    Every field is optional: a metric that is not connected yet stays null
    and must be reported as unavailable, never estimated.
    """

    total_visitors: int | None = Field(default=None, ge=0)
    total_chat_sessions: int | None = Field(default=None, ge=0)
    purchase_intent_sessions: int | None = Field(default=None, ge=0)
    buy_clicks: int | None = Field(default=None, ge=0)
    total_orders: int | None = Field(default=None, ge=0)
    total_revenue: float | None = Field(default=None, ge=0)
    new_testimonials: int | None = Field(default=None, ge=0)
    positive_testimonials: int | None = Field(default=None, ge=0)
    neutral_testimonials: int | None = Field(default=None, ge=0)
    negative_testimonials: int | None = Field(default=None, ge=0)
    priority_alerts: int | None = Field(default=None, ge=0)


class WeeklyReportRequest(StrictModel):
    period: ReportPeriod
    current: WeeklyMetrics
    previous: WeeklyMetrics | None = None


class WeeklyReport(StrictModel):
    period: ReportPeriod
    locked_kpis: dict[str, float | int | None] = Field(default_factory=dict)
    executive_summary: str = Field(min_length=1)
    chatbot_and_conversion_evaluation: str = Field(min_length=1)
    sentiment_and_alert_review: str = Field(min_length=1)
    next_week_action_items: list[str] = Field(default_factory=list)


QuestionTrendsResponse = ApiResponse[QuestionTrends]
WeeklyReportResponse = ApiResponse[WeeklyReport]

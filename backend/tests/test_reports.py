"""Tests for AI question-trends summarizer and weekly performance report."""

import json
from datetime import date, datetime, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1 import reports as reports_api
from app.schemas.intent import IntentLabel
from app.schemas.report import (
    ChatQuestionLog,
    QuestionTrendsRequest,
    ReportPeriod,
    WeeklyMetrics,
    WeeklyReportRequest,
)
from app.services.ai.llm_client import LLMGenerationResult
from app.services.ai.summarizer_service import QuestionTrendsSummarizerService
from app.services.ai.weekly_report_service import WeeklyReportService


class _StubJSONLLM:
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def generate(self, system_prompt: str, user_prompt: str) -> LLMGenerationResult:
        return LLMGenerationResult(
            text=json.dumps(self._payload, ensure_ascii=False),
            model_version="stub-report-v1",
        )


def test_question_trends_computes_exact_distribution_with_fallback():
    service = QuestionTrendsSummarizerService(fallback_on_llm_error=True)
    req = QuestionTrendsRequest(
        period=ReportPeriod(start=date(2026, 12, 1), end=date(2026, 12, 7)),
        questions=[
            ChatQuestionLog(
                timestamp=datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc),
                message="Apa manfaat susu kambing untuk tulang?",
                predicted_intent=IntentLabel.NUTRITION_EDUCATION,
            ),
            ChatQuestionLog(
                timestamp=datetime(2026, 12, 3, 11, 0, tzinfo=timezone.utc),
                message="Kandungan nutrisi susu kambing apa saja?",
                predicted_intent=IntentLabel.NUTRITION_EDUCATION,
            ),
            ChatQuestionLog(
                timestamp=datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc),
                message="Paket keluarga ukuran berapa?",
                predicted_intent=IntentLabel.PRODUCT_PACKAGE_RECOMMENDATION,
            ),
            ChatQuestionLog(
                timestamp=datetime(2026, 12, 5, 13, 0, tzinfo=timezone.utc),
                message="Resep soto ayam",
                predicted_intent=IntentLabel.OUT_OF_CONTEXT,
                guardrail_blocked=True,
            ),
        ],
    )

    res = service.summarize(req)
    assert res.data.total_questions == 4
    assert res.data.guardrail_blocked_count == 1
    assert res.data.intent_distribution[0].intent is IntentLabel.NUTRITION_EDUCATION
    assert res.data.intent_distribution[0].count == 2
    assert res.data.intent_distribution[0].percentage == 50.0
    assert res.meta.fallback_used is True
    assert len(res.data.key_customer_questions_summary) >= 1
    assert len(res.data.marketing_and_faq_recommendations) >= 1


def test_question_trends_handles_empty_logs():
    service = QuestionTrendsSummarizerService()
    req = QuestionTrendsRequest(
        period=ReportPeriod(start=date(2026, 12, 1), end=date(2026, 12, 7)),
        questions=[],
    )
    res = service.summarize(req)
    assert res.data.total_questions == 0
    assert res.data.guardrail_blocked_count == 0
    assert res.data.intent_distribution == []
    assert res.meta.fallback_used is False


def test_weekly_report_locks_kpis_and_preserves_null_metrics():
    service = WeeklyReportService(fallback_on_llm_error=True)
    req = WeeklyReportRequest(
        period=ReportPeriod(start=date(2026, 12, 1), end=date(2026, 12, 7)),
        current=WeeklyMetrics(
            total_visitors=200,
            total_chat_sessions=50,
            purchase_intent_sessions=20,
            buy_clicks=10,
            total_revenue=None,
            negative_testimonials=2,
            priority_alerts=2,
        ),
    )

    res = service.generate(req)
    assert res.data.locked_kpis["total_visitors"] == 200
    assert res.data.locked_kpis["buy_ctr_percent"] == 5.0
    assert res.data.locked_kpis["purchase_intent_rate_percent"] == 40.0
    assert res.data.locked_kpis["total_revenue"] is None
    assert "belum tersedia" in res.data.executive_summary.lower()
    assert res.meta.fallback_used is True


def test_reports_fastapi_endpoints_with_stub_llm():
    summarizer = QuestionTrendsSummarizerService(
        llm_client=_StubJSONLLM(
            {
                "key_customer_questions_summary": [
                    "Pelanggan paling sering menanyakan manfaat nutrisi susu kambing."
                ],
                "marketing_and_faq_recommendations": [
                    "Tambahkan ringkasan manfaat nutrisi di bagian atas Landing Page."
                ],
            }
        )
    )
    weekly = WeeklyReportService(
        llm_client=_StubJSONLLM(
            {
                "executive_summary": "Tercatat 100 sesi chatbot minggu ini.",
                "chatbot_and_conversion_evaluation": "Niat beli muncul pada 40 sesi.",
                "sentiment_and_alert_review": "Terdapat 3 priority alert untuk ditindaklanjuti.",
                "next_week_action_items": ["Hubungi pelanggan pada daftar priority alert."],
            }
        )
    )

    app = FastAPI()
    app.include_router(reports_api.router)
    app.dependency_overrides[reports_api.get_summarizer_service] = lambda: summarizer
    app.dependency_overrides[reports_api.get_weekly_report_service] = lambda: weekly
    client = TestClient(app)

    trends_res = client.post(
        "/api/v1/reports/question-trends",
        json={
            "period": {"start": "2026-12-01", "end": "2026-12-07"},
            "questions": [
                {
                    "timestamp": "2026-12-02T10:00:00Z",
                    "message": "Apa manfaat susu kambing?",
                    "predicted_intent": "nutrition_education",
                    "guardrail_blocked": False,
                }
            ],
        },
    )
    assert trends_res.status_code == 200
    assert trends_res.json()["meta"]["fallback_used"] is False
    assert trends_res.json()["data"]["total_questions"] == 1

    weekly_res = client.post(
        "/api/v1/reports/weekly-performance",
        json={
            "period": {"start": "2026-12-01", "end": "2026-12-07"},
            "current": {
                "total_chat_sessions": 100,
                "purchase_intent_sessions": 40,
                "priority_alerts": 3,
                "total_revenue": None,
            },
        },
    )
    assert weekly_res.status_code == 200
    assert weekly_res.json()["meta"]["fallback_used"] is False
    assert weekly_res.json()["data"]["locked_kpis"]["total_revenue"] is None


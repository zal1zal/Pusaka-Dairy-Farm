"""Structured prompt templates for the weekly MSME performance report."""

import json

from app.schemas.report import ReportPeriod

WEEKLY_REPORT_PROMPT_VERSION = "weekly-report-v1"

WEEKLY_REPORT_SYSTEM_PROMPT = """\
You are a business performance analyst for Pusaka Dairy Farm (a goat milk MSME).
Write a clear, concise weekly performance report in Indonesian based ONLY on
the locked KPIs provided.

Rules:
1. Never invent, estimate, or alter any metric value.
2. If a KPI value is null, explicitly note that the metric is not yet available.
3. Keep recommendations practical for an MSME selling via Meta Ads, Shopee, and Tokopedia.
4. Respond ONLY with valid JSON matching this exact structure:
{
  "executive_summary": "...",
  "chatbot_and_conversion_evaluation": "...",
  "sentiment_and_alert_review": "...",
  "next_week_action_items": ["...", "..."]
}
"""


def build_weekly_report_prompt(
    period: ReportPeriod,
    locked_kpis: dict[str, float | int | None],
    previous_kpis: dict[str, float | int | None] | None = None,
) -> tuple[str, str]:
    """Build (system_prompt, user_prompt) around locked weekly KPIs."""
    payload = {
        "period": {"start": period.start.isoformat(), "end": period.end.isoformat()},
        "current_locked_kpis": locked_kpis,
        "previous_period_kpis": previous_kpis,
    }
    user_prompt = (
        "Susun laporan performa mingguan Pusaka Dairy Farm dalam Bahasa Indonesia "
        "berdasarkan KPI terkunci berikut (jangan mengarang angka untuk field null).\n\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )
    return WEEKLY_REPORT_SYSTEM_PROMPT, user_prompt


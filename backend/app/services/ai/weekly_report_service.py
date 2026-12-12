"""AI Generator service for the weekly MSME performance report."""

import json
import re
import time
from uuid import uuid4

from app.prompts.weekly_report_prompt import build_weekly_report_prompt
from app.schemas.common import ResponseMeta
from app.schemas.report import (
    WeeklyMetrics,
    WeeklyReport,
    WeeklyReportRequest,
    WeeklyReportResponse,
)
from app.services.ai.llm_client import LLMClient, LLMClientError


def _extract_json_object(text: str) -> dict | None:
    cleaned = text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    candidate = fence_match.group(1) if fence_match else cleaned
    try:
        parsed = json.loads(candidate)
        return parsed if isinstance(parsed, dict) else None
    except ValueError:
        return None


def _compute_locked_kpis(metrics: WeeklyMetrics) -> dict[str, float | int | None]:
    """Copy exact supplied metrics and compute deterministic ratios when available."""
    kpis: dict[str, float | int | None] = metrics.model_dump()

    if metrics.total_visitors and metrics.buy_clicks is not None:
        kpis["buy_ctr_percent"] = round(
            (metrics.buy_clicks / metrics.total_visitors) * 100, 2
        )
    else:
        kpis["buy_ctr_percent"] = None

    if metrics.total_chat_sessions and metrics.purchase_intent_sessions is not None:
        kpis["purchase_intent_rate_percent"] = round(
            (metrics.purchase_intent_sessions / metrics.total_chat_sessions) * 100, 2
        )
    else:
        kpis["purchase_intent_rate_percent"] = None

    return kpis


def _build_deterministic_report(
    kpis: dict[str, float | int | None],
) -> tuple[str, str, str, list[str]]:
    visitors = kpis.get("total_visitors")
    chats = kpis.get("total_chat_sessions")
    buy_clicks = kpis.get("buy_clicks")
    orders = kpis.get("total_orders")
    revenue = kpis.get("total_revenue")
    purchase_sessions = kpis.get("purchase_intent_sessions")
    ctr = kpis.get("buy_ctr_percent")
    neg = kpis.get("negative_testimonials")
    alerts = kpis.get("priority_alerts")

    summary_parts: list[str] = []
    if visitors is not None:
        summary_parts.append(f"Total pengunjung mencapai {visitors}")
    if chats is not None:
        summary_parts.append(f"sesi chatbot sebanyak {chats}")
    if buy_clicks is not None:
        summary_parts.append(f"klik tombol Beli sebanyak {buy_clicks}")
    if orders is not None:
        summary_parts.append(f"total pesanan tercatat {orders}")
    if revenue is not None:
        summary_parts.append(f"pendapatan Rp {revenue:,.0f}")
    else:
        summary_parts.append("data pendapatan mingguan belum tersedia")

    executive_summary = (
        "Ringkasan performa minggu ini: " + ", ".join(summary_parts) + "."
    )

    conv_parts: list[str] = []
    if chats is not None and purchase_sessions is not None:
        conv_parts.append(
            f"Dari {chats} sesi chatbot, terdapat {purchase_sessions} sesi dengan niat pembelian"
        )
    else:
        conv_parts.append("Data rasio niat pembelian dari chatbot belum lengkap")
    if ctr is not None:
        conv_parts.append(f"CTR klik Beli terhadap pengunjung sebesar {ctr}%")
    chatbot_eval = ". ".join(conv_parts) + "."

    if alerts is not None or neg is not None:
        sentiment_review = (
            f"Tercatat {alerts if alerts is not None else 0} priority alert dan "
            f"{neg if neg is not None else 0} ulasan negatif yang perlu ditinjau pemilik UMKM."
        )
    else:
        sentiment_review = "Data sentimen ulasan dan priority alert belum tersedia pada periode ini."

    actions: list[str] = []
    if alerts and alerts > 0:
        actions.append(
            f"Tindak lanjuti segera {alerts} ulasan negatif pada daftar Priority Alert."
        )
    if buy_clicks is not None and visitors and ctr is not None and ctr < 5.0:
        actions.append(
            "Optimalkan ajakan CTA tombol Beli Shopee/Tokopedia di Landing Page dan respons chatbot."
        )
    if revenue is None:
        actions.append(
            "Unggah file export CSV/Excel penjualan terbaru dari Shopee/Tokopedia untuk melengkapi analitik pendapatan."
        )
    if not actions:
        actions.append(
            "Pertahankan performa edukasi produk dan perbarui FAQ chatbot sesuai tren pertanyaan terbaru."
        )

    return executive_summary, chatbot_eval, sentiment_review, actions


class WeeklyReportService:
    """Locks weekly KPIs in Python and generates narrative reports via LLM or fallback."""

    def __init__(
        self,
        llm_client: LLMClient | None = None,
        fallback_on_llm_error: bool = True,
    ) -> None:
        self.llm_client = llm_client or LLMClient()
        self.fallback_on_llm_error = fallback_on_llm_error

    def generate(
        self,
        request: WeeklyReportRequest,
        request_id: str | None = None,
    ) -> WeeklyReportResponse:
        """Build a weekly performance report without fabricating missing metrics."""
        started = time.perf_counter()
        req_id = request_id or f"weekly-{uuid4().hex[:12]}"

        locked_kpis = _compute_locked_kpis(request.current)
        previous_kpis = (
            _compute_locked_kpis(request.previous)
            if request.previous is not None
            else None
        )

        system_prompt, user_prompt = build_weekly_report_prompt(
            period=request.period,
            locked_kpis=locked_kpis,
            previous_kpis=previous_kpis,
        )

        fallback_used = False
        model_version = "deterministic-fallback"

        try:
            llm_result = self.llm_client.generate(system_prompt, user_prompt)
            parsed = _extract_json_object(llm_result.text)
            if (
                parsed
                and isinstance(parsed.get("executive_summary"), str)
                and isinstance(parsed.get("chatbot_and_conversion_evaluation"), str)
                and isinstance(parsed.get("sentiment_and_alert_review"), str)
                and isinstance(parsed.get("next_week_action_items"), list)
                and parsed["executive_summary"].strip()
                and parsed["chatbot_and_conversion_evaluation"].strip()
                and parsed["sentiment_and_alert_review"].strip()
            ):
                executive_summary = parsed["executive_summary"].strip()
                chatbot_eval = parsed["chatbot_and_conversion_evaluation"].strip()
                sentiment_review = parsed["sentiment_and_alert_review"].strip()
                action_items = [
                    str(item).strip()
                    for item in parsed["next_week_action_items"]
                    if str(item).strip()
                ]
                model_version = llm_result.model_version
            else:
                (
                    executive_summary,
                    chatbot_eval,
                    sentiment_review,
                    action_items,
                ) = _build_deterministic_report(locked_kpis)
                fallback_used = True
        except LLMClientError:
            if not self.fallback_on_llm_error:
                raise
            (
                executive_summary,
                chatbot_eval,
                sentiment_review,
                action_items,
            ) = _build_deterministic_report(locked_kpis)
            fallback_used = True

        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        return WeeklyReportResponse(
            data=WeeklyReport(
                period=request.period,
                locked_kpis=locked_kpis,
                executive_summary=executive_summary,
                chatbot_and_conversion_evaluation=chatbot_eval,
                sentiment_and_alert_review=sentiment_review,
                next_week_action_items=action_items,
            ),
            meta=ResponseMeta(
                request_id=req_id,
                latency_ms=elapsed_ms,
                fallback_used=fallback_used,
                model_version=model_version,
            ),
        )


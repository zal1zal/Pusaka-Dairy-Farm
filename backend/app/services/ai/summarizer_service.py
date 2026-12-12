"""AI Summarizer service for anonymized customer chatbot question trends."""

from collections import Counter
import json
import re
import time
from uuid import uuid4

from app.prompts.summarizer_prompt import build_question_trends_prompt
from app.schemas.common import ResponseMeta
from app.schemas.intent import IntentLabel
from app.schemas.report import (
    IntentDistributionItem,
    QuestionTrends,
    QuestionTrendsRequest,
    QuestionTrendsResponse,
)
from app.services.ai.llm_client import LLMClient, LLMClientError

_INTENT_LABELS_ID: dict[IntentLabel, str] = {
    IntentLabel.NUTRITION_EDUCATION: "edukasi nutrisi & manfaat susu kambing",
    IntentLabel.PRODUCT_PACKAGE_RECOMMENDATION: "rekomendasi varian & paket produk",
    IntentLabel.DOSAGE_AND_SERVING_GUIDE: "takaran konsumsi, pencairan, & penyimpanan",
    IntentLabel.PURCHASE_AND_ORDER_INFO: "cara pemesanan & harga di marketplace",
    IntentLabel.MEDICAL_RESTRICTED: "pertanyaan medis (diblokir guardrails)",
    IntentLabel.OUT_OF_CONTEXT: "pertanyaan di luar konteks usaha",
}

_INTENT_RECOMMENDATIONS: dict[IntentLabel, str] = {
    IntentLabel.NUTRITION_EDUCATION: (
        "Tonjolkan infografis manfaat nutrisi non-medis di bagian atas Landing Page dan materi iklan Meta Ads."
    ),
    IntentLabel.PRODUCT_PACKAGE_RECOMMENDATION: (
        "Perjelas perbandingan ukuran 250 ml, 500 ml, dan Paket Hemat Mingguan di halaman Katalog."
    ),
    IntentLabel.DOSAGE_AND_SERVING_GUIDE: (
        "Tambahkan panduan visual 3 langkah cara mencairkan dan menyimpan susu beku di halaman Edukasi & FAQ."
    ),
    IntentLabel.PURCHASE_AND_ORDER_INFO: (
        "Permudah akses tombol Beli Shopee/Tokopedia dan jelaskan opsi pengiriman Instant/Same Day di katalog."
    ),
    IntentLabel.MEDICAL_RESTRICTED: (
        "Pertegas disclaimer bahwa susu kambing adalah pangan bernutrisi (bukan obat) di iklan dan Landing Page."
    ),
    IntentLabel.OUT_OF_CONTEXT: (
        "Pertahankan pesan penolakan sopan chatbot dan tampilkan tombol pertanyaan cepat (Quick Prompts) lebih jelas."
    ),
}


def _extract_json_object(text: str) -> dict | None:
    cleaned = text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    candidate = fence_match.group(1) if fence_match else cleaned
    try:
        parsed = json.loads(candidate)
        return parsed if isinstance(parsed, dict) else None
    except ValueError:
        return None


def _build_deterministic_summary(
    total_questions: int,
    guardrail_blocked_count: int,
    distribution: list[IntentDistributionItem],
) -> tuple[list[str], list[str]]:
    if total_questions == 0:
        return (
            ["Belum ada pertanyaan pelanggan yang tercatat pada periode ini."],
            ["Pantau kembali setelah trafik iklan Meta Ads dan sesi chatbot mulai masuk."],
        )

    summaries: list[str] = [
        f"Tercatat {total_questions} pertanyaan pelanggan pada periode ini "
        f"({guardrail_blocked_count} di antaranya diblokir otomatis oleh guardrails)."
    ]
    recommendations: list[str] = []

    for item in distribution[:3]:
        label_id = _INTENT_LABELS_ID.get(item.intent, item.intent.value)
        summaries.append(
            f"Topik {label_id} muncul sebanyak {item.count} kali ({item.percentage}%)."
        )
        rec = _INTENT_RECOMMENDATIONS.get(item.intent)
        if rec and rec not in recommendations:
            recommendations.append(rec)

    if not recommendations:
        recommendations.append(
            "Perbarui halaman FAQ secara berkala sesuai pertanyaan yang paling sering ditanyakan pelanggan."
        )
    return summaries, recommendations


class QuestionTrendsSummarizerService:
    """Computes locked question-trend metrics and generates narrative summaries."""

    def __init__(
        self,
        llm_client: LLMClient | None = None,
        fallback_on_llm_error: bool = True,
    ) -> None:
        self.llm_client = llm_client or LLMClient()
        self.fallback_on_llm_error = fallback_on_llm_error

    def summarize(
        self,
        request: QuestionTrendsRequest,
        request_id: str | None = None,
    ) -> QuestionTrendsResponse:
        """Aggregate anonymized chat logs and summarize recurring topics."""
        started = time.perf_counter()
        req_id = request_id or f"trends-{uuid4().hex[:12]}"

        total = len(request.questions)
        blocked_count = sum(1 for item in request.questions if item.guardrail_blocked)

        intent_counts: Counter[IntentLabel] = Counter(
            item.predicted_intent
            for item in request.questions
            if item.predicted_intent is not None
        )
        labeled_total = sum(intent_counts.values())
        distribution = [
            IntentDistributionItem(
                intent=intent,
                count=count,
                percentage=round((count / labeled_total) * 100, 2)
                if labeled_total > 0
                else 0.0,
            )
            for intent, count in intent_counts.most_common()
        ]

        if total == 0:
            summaries, recommendations = _build_deterministic_summary(
                total, blocked_count, distribution
            )
            elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
            return QuestionTrendsResponse(
                data=QuestionTrends(
                    period=request.period,
                    total_questions=0,
                    guardrail_blocked_count=0,
                    intent_distribution=[],
                    key_customer_questions_summary=summaries,
                    marketing_and_faq_recommendations=recommendations,
                ),
                meta=ResponseMeta(
                    request_id=req_id,
                    latency_ms=elapsed_ms,
                    fallback_used=False,
                    model_version="deterministic-empty",
                ),
            )

        sample_messages = [
            item.message for item in request.questions if not item.guardrail_blocked
        ]
        system_prompt, user_prompt = build_question_trends_prompt(
            period=request.period,
            total_questions=total,
            guardrail_blocked_count=blocked_count,
            intent_distribution=distribution,
            sample_messages=sample_messages,
        )

        fallback_used = False
        model_version = "deterministic-fallback"
        summaries: list[str]
        recommendations: list[str]

        try:
            llm_result = self.llm_client.generate(system_prompt, user_prompt)
            parsed = _extract_json_object(llm_result.text)
            if (
                parsed
                and isinstance(parsed.get("key_customer_questions_summary"), list)
                and isinstance(parsed.get("marketing_and_faq_recommendations"), list)
                and parsed["key_customer_questions_summary"]
                and parsed["marketing_and_faq_recommendations"]
            ):
                summaries = [
                    str(line).strip()
                    for line in parsed["key_customer_questions_summary"]
                    if str(line).strip()
                ]
                recommendations = [
                    str(line).strip()
                    for line in parsed["marketing_and_faq_recommendations"]
                    if str(line).strip()
                ]
                model_version = llm_result.model_version
            else:
                summaries, recommendations = _build_deterministic_summary(
                    total, blocked_count, distribution
                )
                fallback_used = True
        except LLMClientError:
            if not self.fallback_on_llm_error:
                raise
            summaries, recommendations = _build_deterministic_summary(
                total, blocked_count, distribution
            )
            fallback_used = True

        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        return QuestionTrendsResponse(
            data=QuestionTrends(
                period=request.period,
                total_questions=total,
                guardrail_blocked_count=blocked_count,
                intent_distribution=distribution,
                key_customer_questions_summary=summaries,
                marketing_and_faq_recommendations=recommendations,
            ),
            meta=ResponseMeta(
                request_id=req_id,
                latency_ms=elapsed_ms,
                fallback_used=fallback_used,
                model_version=model_version,
            ),
        )


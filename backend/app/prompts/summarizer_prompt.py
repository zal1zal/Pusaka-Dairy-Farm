"""Structured prompt templates for customer question trend summarization."""

import json

from app.schemas.report import IntentDistributionItem, ReportPeriod

SUMMARIZER_PROMPT_VERSION = "summarizer-v1"

SUMMARIZER_SYSTEM_PROMPT = """\
You are an analytics assistant for Pusaka Dairy Farm (a goat milk MSME).
Your task is to summarize anonymized customer chatbot questions into concise,
actionable Indonesian bullet points for the business owner.

Rules:
1. Never invent numbers, percentages, or topics that are not in the provided data.
2. Keep all summaries strictly anonymized (no personal names, phone numbers, or addresses).
3. Never include medical diagnosis or cure claims.
4. Respond ONLY with valid JSON matching this exact structure:
{
  "key_customer_questions_summary": ["...", "..."],
  "marketing_and_faq_recommendations": ["...", "..."]
}
"""


def build_question_trends_prompt(
    period: ReportPeriod,
    total_questions: int,
    guardrail_blocked_count: int,
    intent_distribution: list[IntentDistributionItem],
    sample_messages: list[str],
) -> tuple[str, str]:
    """Build (system_prompt, user_prompt) around locked question-trend metrics."""
    locked_summary = {
        "period": {"start": period.start.isoformat(), "end": period.end.isoformat()},
        "total_questions": total_questions,
        "guardrail_blocked_count": guardrail_blocked_count,
        "intent_distribution": [
            {
                "intent": item.intent.value,
                "count": item.count,
                "percentage": item.percentage,
            }
            for item in intent_distribution
        ],
        "sample_anonymized_questions": sample_messages[:30],
    }

    user_prompt = (
        "Ringkas tren pertanyaan pelanggan berikut dalam Bahasa Indonesia yang jelas "
        "untuk pemilik UMKM Pusaka Dairy Farm (2-4 poin ringkasan dan 2-4 rekomendasi FAQ/marketing).\n\n"
        f"Data terkunci (JANGAN ubah angka):\n{json.dumps(locked_summary, ensure_ascii=False, indent=2)}"
    )
    return SUMMARIZER_SYSTEM_PROMPT, user_prompt


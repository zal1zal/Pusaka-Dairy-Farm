"""RAG consultation orchestration service."""

import time
from typing import Callable
from uuid import uuid4

from app.prompts.consultant_prompt import build_rag_prompt, get_suggested_cta
from app.prompts.guardrail_prompt import FALLBACK_MESSAGE
from app.schemas.chat import (
    ChatReply,
    ChatRequest,
    ChatResponse,
    Citation,
    GuardrailAction,
)
from app.schemas.common import ResponseMeta
from app.schemas.intent import IntentLabel
from app.services.ai.guardrails import check_output, evaluate_input
from app.services.ai.llm_client import LLMClient, LLMClientError
from app.services.ai.vector_store import SearchResult, VectorStore
from scripts.ingest_knowledge_base import load_knowledge_base_documents

IntentPredictor = Callable[[str], tuple[IntentLabel | None, float | None]]

_DOMAIN_INTENT_KEYWORDS: list[tuple[IntentLabel, tuple[str, ...]]] = [
    (
        IntentLabel.PURCHASE_AND_ORDER_INFO,
        ("beli", "pesan", "order", "checkout", "shopee", "tokopedia", "bayar", "kirim"),
    ),
    (
        IntentLabel.DOSAGE_AND_SERVING_GUIDE,
        ("takaran", "dosis", "minum", "saji", "cair", "simpan", "freezer", "chiller"),
    ),
    (
        IntentLabel.PRODUCT_PACKAGE_RECOMMENDATION,
        ("paket", "varian", "ukuran", "harga", "botol", "250", "500", "pet", "hewan"),
    ),
]


def _infer_provisional_intent(text: str) -> tuple[IntentLabel, float]:
    lowered = text.lower()
    for intent, keywords in _DOMAIN_INTENT_KEYWORDS:
        if any(keyword in lowered for keyword in keywords):
            return intent, 0.8
    return IntentLabel.NUTRITION_EDUCATION, 0.75


def _build_extractive_fallback(results: list[SearchResult]) -> str:
    if not results:
        return FALLBACK_MESSAGE
    snippet = results[0].content.strip()
    if len(snippet) > 360:
        snippet = snippet[:357].rstrip() + "..."
    return (
        f"Berdasarkan informasi resmi Pusaka Dairy Farm ({results[0].source_title}): "
        f"{snippet}"
    )


def _default_intent_predictor(
    text: str,
) -> tuple[IntentLabel | None, float | None]:
    """Use trained intent classifier when available, else return (None, None)."""
    try:
        from app.services.ai.intent_classifier import predict_intent

        prediction = predict_intent(text)
        return prediction.intent, prediction.confidence
    except (ImportError, FileNotFoundError, ValueError):
        return None, None


class RAGService:
    """Coordinates guardrails, intent routing, vector retrieval, and LLM generation."""

    def __init__(
        self,
        vector_store: VectorStore | None = None,
        llm_client: LLMClient | None = None,
        intent_predictor: IntentPredictor | None = None,
        fallback_on_llm_error: bool = True,
        top_k: int = 3,
    ) -> None:
        self.vector_store = vector_store or VectorStore()
        self.llm_client = llm_client or LLMClient()
        self.intent_predictor = (
            intent_predictor
            if intent_predictor is not None
            else _default_intent_predictor
        )
        self.fallback_on_llm_error = fallback_on_llm_error
        self.top_k = top_k

    def ensure_knowledge_loaded(self) -> None:
        """Load persisted index or rebuild from data/knowledge_base on demand."""
        if self.vector_store.is_loaded:
            return
        if self.vector_store.load():
            return
        docs = load_knowledge_base_documents()
        if docs:
            self.vector_store.add_documents(docs)

    def answer(
        self,
        request: ChatRequest,
        request_id: str | None = None,
    ) -> ChatResponse:
        """Process a customer consultation message and return a structured ChatResponse."""
        started = time.perf_counter()
        req_id = request_id or f"chat-{uuid4().hex[:12]}"

        intent: IntentLabel | None = None
        confidence: float | None = None
        if self.intent_predictor is not None:
            intent, confidence = self.intent_predictor(request.message)

        guardrail_decision = evaluate_input(
            request.message,
            intent=intent,
            confidence=confidence,
        )

        if not guardrail_decision.allowed:
            elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
            return ChatResponse(
                data=ChatReply(
                    reply=guardrail_decision.message or FALLBACK_MESSAGE,
                    intent=intent,
                    confidence=confidence,
                    guardrail_action=guardrail_decision.action,
                    citations=[],
                    suggested_cta="Lihat Katalog Produk",
                ),
                meta=ResponseMeta(
                    request_id=req_id,
                    latency_ms=elapsed_ms,
                    fallback_used=False,
                    model_version="guardrail-only",
                ),
            )

        if guardrail_decision.reason_code == "greeting" and guardrail_decision.message:
            elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
            return ChatResponse(
                data=ChatReply(
                    reply=guardrail_decision.message,
                    intent=intent,
                    confidence=confidence,
                    guardrail_action=GuardrailAction.ALLOWED,
                    citations=[],
                    suggested_cta="Lihat Katalog Produk",
                ),
                meta=ResponseMeta(
                    request_id=req_id,
                    latency_ms=elapsed_ms,
                    fallback_used=False,
                    model_version="greeting-preset",
                ),
            )

        if intent is None:
            intent, confidence = _infer_provisional_intent(
                guardrail_decision.normalized_text
            )

        self.ensure_knowledge_loaded()
        search_results = self.vector_store.search(
            guardrail_decision.normalized_text,
            top_k=self.top_k,
        )

        context_chunks = [
            {
                "chunk_id": item.chunk_id,
                "source_title": item.source_title,
                "content": item.content,
            }
            for item in search_results
        ]
        history_payload = [
            {"role": turn.role.value, "content": turn.content}
            for turn in request.conversation_history
        ]
        system_prompt, user_prompt = build_rag_prompt(
            user_message=guardrail_decision.normalized_text,
            context_chunks=context_chunks,
            intent=intent,
            conversation_history=history_payload,
        )

        fallback_used = False
        model_version = "kb-extractive-fallback"
        action = GuardrailAction.ALLOWED

        try:
            llm_result = self.llm_client.generate(system_prompt, user_prompt)
            draft_reply = llm_result.text
            model_version = llm_result.model_version
        except LLMClientError:
            if not self.fallback_on_llm_error:
                raise
            draft_reply = _build_extractive_fallback(search_results)
            fallback_used = True
            action = GuardrailAction.FALLBACK

        output_decision = check_output(draft_reply)
        if not output_decision.allowed:
            draft_reply = output_decision.message or FALLBACK_MESSAGE
            action = output_decision.action

        citations = [
            Citation(
                chunk_id=item.chunk_id,
                source_title=item.source_title,
                relevance_score=item.relevance_score,
            )
            for item in search_results
        ]

        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        return ChatResponse(
            data=ChatReply(
                reply=draft_reply,
                intent=intent,
                confidence=confidence,
                guardrail_action=action,
                citations=citations,
                suggested_cta=get_suggested_cta(intent),
            ),
            meta=ResponseMeta(
                request_id=req_id,
                latency_ms=elapsed_ms,
                fallback_used=fallback_used,
                model_version=model_version,
            ),
        )


"""Tests for knowledge base ingestion, vector retrieval, RAG service, and WhatsApp."""

import json
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1 import chat as chat_api
from app.api.v1 import whatsapp as whatsapp_api
from app.schemas.chat import ChatRequest, GuardrailAction
from app.schemas.intent import IntentLabel
from app.schemas.whatsapp import WhatsAppWebhookPayload
from app.services.ai.llm_client import LLMGenerationResult
from app.services.ai.rag_service import RAGService
from app.services.ai.vector_store import VectorStore
from app.services.ai.whatsapp_service import WhatsAppService
from scripts.ingest_knowledge_base import (
    build_and_save_index,
    load_knowledge_base_documents,
)


class _StubLLMClient:
    def __init__(self, reply_text: str) -> None:
        self._reply_text = reply_text

    def generate(self, system_prompt: str, user_prompt: str) -> LLMGenerationResult:
        return LLMGenerationResult(text=self._reply_text, model_version="stub-v1")


@pytest.fixture()
def sample_kb_dir(tmp_path: Path) -> Path:
    """Create a self-contained synthetic knowledge base for reproducible tests."""
    kb = tmp_path / "knowledge_base"
    kb.mkdir(parents=True, exist_ok=True)

    catalog = {
        "umkm_profile": {
            "name": "Pusaka Dairy Farm",
            "location": "Bandung",
            "product_category": "Susu Kambing Pasteurisasi Beku",
            "marketplaces": {
                "shopee": "https://shopee.co.id/pusakadairyfarm",
                "tokopedia": "https://www.tokopedia.com/pusakadairyfarm",
            },
        },
        "products": [
            {
                "id": "pdf-goat-250ml",
                "name": "Susu Kambing Pasteurisasi Beku 250 ml",
                "category": "Konsumsi Harian",
                "volume_ml": 250,
                "price_idr": 25000,
                "packaging": "Botol tersegel beku",
                "target_audience": ["Keluarga"],
                "highlights": ["Tanpa pengawet"],
                "storage": "Simpan di freezer, cairkan di chiller.",
            },
            {
                "id": "pdf-goat-500ml",
                "name": "Susu Kambing Pasteurisasi Beku 500 ml",
                "category": "Paket Keluarga",
                "volume_ml": 500,
                "price_idr": 45000,
                "packaging": "Botol tersegel beku",
                "target_audience": ["Ibu-ibu dan keluarga"],
                "highlights": ["Hemat untuk keluarga"],
                "storage": "Cairkan bertahap di chiller sebelum diminum.",
            },
        ],
    }
    (kb / "products_catalog.json").write_text(
        json.dumps(catalog, ensure_ascii=False), encoding="utf-8"
    )
    (kb / "faq_pusaka_dairy.md").write_text(
        "# FAQ\n\n"
        "## Cara Mencairkan Susu Beku\n"
        "Pindahkan botol dari freezer ke chiller kulkas agar mencair bertahap.\n\n"
        "## Cara Pemesanan\n"
        "Pembelian dilakukan melalui Shopee dan Tokopedia Pusaka Dairy Farm.\n",
        encoding="utf-8",
    )
    (kb / "goat_milk_benefits.md").write_text(
        "# Manfaat Nutrisi\n\n"
        "## Nutrisi Tulang dan Sendi\n"
        "Susu kambing mengandung kalsium dan protein alami untuk nutrisi tulang dan sendi.\n",
        encoding="utf-8",
    )
    return kb


def test_load_knowledge_base_documents_has_chunks(sample_kb_dir: Path):
    docs = load_knowledge_base_documents(kb_dir=sample_kb_dir)
    assert len(docs) >= 6
    chunk_ids = {doc["chunk_id"] for doc in docs}
    assert "catalog-profile" in chunk_ids
    assert any(cid.startswith("catalog-pdf-goat") for cid in chunk_ids)


def test_vector_store_persists_and_retrieves_relevant_chunks(
    tmp_path: Path, sample_kb_dir: Path
):
    index_file = tmp_path / "knowledge_index.json"
    store = build_and_save_index(kb_dir=sample_kb_dir, index_path=index_file)
    assert index_file.exists()
    assert store.backend == "faiss"
    assert index_file.with_suffix(".faiss").exists()
    assert store.count() >= 6

    reloaded = VectorStore(index_path=index_file)
    assert reloaded.load() is True
    assert reloaded.backend == "faiss"
    results = reloaded.search("cara mencairkan susu kambing beku di chiller", top_k=3)
    assert len(results) == 3
    assert all(0.0 <= item.relevance_score <= 1.0 for item in results)
    assert any(
        "cair" in item.content.lower() or "chiller" in item.content.lower()
        for item in results
    )


def test_rag_service_answers_domain_question_with_citations(
    tmp_path: Path, sample_kb_dir: Path
):
    index_file = tmp_path / "knowledge_index.json"
    store = build_and_save_index(kb_dir=sample_kb_dir, index_path=index_file)
    rag = RAGService(
        vector_store=store,
        llm_client=_StubLLMClient(
            "Susu kambing Pusaka Dairy Farm mengandung protein dan kalsium untuk mendukung nutrisi harian."
        ),
    )

    response = rag.answer(ChatRequest(message="Apa kandungan nutrisi susu kambing?"))
    assert response.data.guardrail_action is GuardrailAction.ALLOWED
    assert response.data.intent is IntentLabel.NUTRITION_EDUCATION
    assert len(response.data.citations) > 0
    assert response.meta.fallback_used is False


def test_rag_service_blocks_medical_and_out_of_context_before_llm(
    tmp_path: Path, sample_kb_dir: Path
):
    index_file = tmp_path / "knowledge_index.json"
    store = build_and_save_index(kb_dir=sample_kb_dir, index_path=index_file)
    rag = RAGService(
        vector_store=store,
        llm_client=_StubLLMClient("Tidak boleh terpanggil"),
    )

    medical = rag.answer(
        ChatRequest(message="Apakah susu kambing menyembuhkan penyakit asma?")
    )
    assert medical.data.guardrail_action is GuardrailAction.BLOCKED_MEDICAL
    assert medical.data.citations == []

    off_topic = rag.answer(
        ChatRequest(message="Buatkan kode Python untuk koneksi PostgreSQL")
    )
    assert off_topic.data.guardrail_action is GuardrailAction.BLOCKED_OUT_OF_CONTEXT
    assert off_topic.data.citations == []


def test_rag_service_falls_back_cleanly_without_llm_api_key(
    tmp_path: Path, sample_kb_dir: Path
):
    index_file = tmp_path / "knowledge_index.json"
    store = build_and_save_index(kb_dir=sample_kb_dir, index_path=index_file)
    rag = RAGService(vector_store=store, fallback_on_llm_error=True)

    response = rag.answer(ChatRequest(message="Bagaimana cara pesan di Shopee?"))
    assert response.meta.fallback_used is True
    assert response.data.guardrail_action is GuardrailAction.FALLBACK
    assert "shopee" in response.data.reply.lower() or "katalog" in response.data.reply.lower()


def test_whatsapp_service_verification_and_webhook_processing(
    tmp_path: Path, sample_kb_dir: Path
):
    index_file = tmp_path / "knowledge_index.json"
    store = build_and_save_index(kb_dir=sample_kb_dir, index_path=index_file)
    rag = RAGService(
        vector_store=store,
        llm_client=_StubLLMClient("Pemesanan dapat dilakukan lewat Shopee atau Tokopedia."),
    )
    wa = WhatsAppService(rag_service=rag, verify_token="test-verify-token")

    assert wa.verify_webhook("subscribe", "test-verify-token", "12345") == "12345"
    assert wa.verify_webhook("subscribe", "wrong-token", "12345") is None

    payload = WhatsAppWebhookPayload.model_validate(
        {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "id": "entry-1",
                    "changes": [
                        {
                            "field": "messages",
                            "value": {
                                "messages": [
                                    {
                                        "id": "wamid.1",
                                        "from": "6281234567890",
                                        "type": "text",
                                        "text": {"body": "Bagaimana cara beli susu kambing?"},
                                    }
                                ]
                            },
                        }
                    ],
                }
            ],
        }
    )
    ack = wa.handle_webhook(payload)
    assert ack.status == "ok"
    assert ack.processed_messages == 1
    assert ack.sent_replies == 0


def test_combined_fastapi_chat_and_whatsapp_routes(
    tmp_path: Path, sample_kb_dir: Path
):
    index_file = tmp_path / "knowledge_index.json"
    store = build_and_save_index(kb_dir=sample_kb_dir, index_path=index_file)
    rag = RAGService(
        vector_store=store,
        llm_client=_StubLLMClient(
            "Susu kambing Pusaka Dairy Farm mengandung kalsium dan protein alami."
        ),
    )
    wa = WhatsAppService(rag_service=rag, verify_token="verify-123")

    app = FastAPI()
    app.include_router(chat_api.router)
    app.include_router(whatsapp_api.router)
    app.dependency_overrides[chat_api.get_rag_service] = lambda: rag
    app.dependency_overrides[whatsapp_api.get_whatsapp_service] = lambda: wa

    client = TestClient(app)

    chat_res = client.post(
        "/api/v1/chat",
        json={"message": "Apa manfaat susu kambing untuk tulang?"},
    )
    assert chat_res.status_code == 200
    body = chat_res.json()
    assert body["data"]["guardrail_action"] == "allowed"
    assert body["data"]["intent"] == "nutrition_education"
    assert len(body["data"]["citations"]) > 0

    blocked_res = client.post(
        "/api/v1/chat",
        json={"message": "Apakah susu kambing bisa menyembuhkan asma?"},
    )
    assert blocked_res.status_code == 200
    assert blocked_res.json()["data"]["guardrail_action"] == "blocked_medical"

    wa_verify = client.get(
        "/api/v1/whatsapp/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "verify-123",
            "hub.challenge": "ok-token",
        },
    )
    assert wa_verify.status_code == 200
    assert wa_verify.text == "ok-token"

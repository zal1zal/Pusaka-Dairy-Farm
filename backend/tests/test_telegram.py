"""Unit and API tests for Telegram Bot integration."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1 import telegram as telegram_api
from app.schemas.chat import ChatReply, ChatResponse
from app.schemas.common import ResponseMeta
from app.schemas.telegram import TelegramUpdate
from app.services.ai.telegram_service import TelegramService


class _StubRAG:
    def answer(self, request):
        return ChatResponse(
            data=ChatReply(
                reply=f"Balasan RAG untuk: {request.message}",
                suggested_cta="Beli di Shopee / Tokopedia",
            ),
            meta=ResponseMeta(request_id="req-tg-1", model_version="stub-rag"),
        )


def test_telegram_service_handles_start_and_domain_message():
    sent_calls: list[tuple[int, str]] = []
    service = TelegramService(rag_service=_StubRAG(), bot_token="fake-token")
    service.send_text_message = lambda chat_id, text, include_shopee_button=False: (sent_calls.append((chat_id, text)) or True)  # type: ignore[method-assign]

    start_update = TelegramUpdate.model_validate(
        {"update_id": 1, "message": {"message_id": 10, "chat": {"id": 12345}, "text": "/start"}}
    )
    ack_start = service.handle_update(start_update)
    assert ack_start.status == "ok"
    assert ack_start.processed_messages == 1
    assert ack_start.sent_replies == 1
    assert "Pusaka Dairy Farm" in (ack_start.reply_preview or "")

    msg_update = TelegramUpdate.model_validate(
        {
            "update_id": 2,
            "message": {
                "message_id": 11,
                "chat": {"id": 12345},
                "text": "Cara mencairkan susu kambing beku?",
            },
        }
    )
    ack_msg = service.handle_update(msg_update)
    assert ack_msg.processed_messages == 1
    assert ack_msg.sent_replies == 1
    assert "Balasan RAG untuk:" in (ack_msg.reply_preview or "")
    assert len(sent_calls) == 2


def test_telegram_webhook_endpoint_and_secret_verification():
    app = FastAPI()
    stub_service = TelegramService(
        rag_service=_StubRAG(),
        bot_token="",
        webhook_secret="rahasia-123",
    )
    app.dependency_overrides[telegram_api.get_telegram_service] = lambda: stub_service
    app.include_router(telegram_api.router)
    client = TestClient(app)

    payload = {
        "update_id": 99,
        "message": {"message_id": 1, "chat": {"id": 777}, "text": "Info paket pemula"},
    }

    # Wrong secret -> 403
    res_forbidden = client.post(
        "/api/v1/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "salah"},
        json=payload,
    )
    assert res_forbidden.status_code == 403

    # Correct secret -> 200
    res_ok = client.post(
        "/api/v1/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "rahasia-123"},
        json=payload,
    )
    assert res_ok.status_code == 200
    body = res_ok.json()
    assert body["status"] == "ok"
    assert body["processed_messages"] == 1
    assert "Balasan RAG untuk: Info paket pemula" in body["reply_preview"]

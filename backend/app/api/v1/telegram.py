"""Telegram Bot webhook endpoint."""

from functools import lru_cache

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.schemas.telegram import TelegramUpdate, TelegramWebhookAck
from app.services.ai.telegram_service import TelegramService

router = APIRouter(prefix="/api/v1/telegram", tags=["Telegram Integration"])


@lru_cache(maxsize=1)
def get_telegram_service() -> TelegramService:
    """Provide a singleton TelegramService instance."""
    return TelegramService()


@router.post(
    "/webhook",
    response_model=TelegramWebhookAck,
    summary="Handle incoming Telegram Bot updates",
)
def receive_telegram_webhook(
    update: TelegramUpdate,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
    service: TelegramService = Depends(get_telegram_service),
) -> TelegramWebhookAck:
    """Route incoming Telegram messages through the RAG chatbot pipeline."""
    if not service.verify_secret(x_telegram_bot_api_secret_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid Telegram webhook secret token.",
        )
    return service.handle_update(update)

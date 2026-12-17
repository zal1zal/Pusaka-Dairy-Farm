"""Pydantic schemas for Telegram Bot webhook integration."""

from pydantic import BaseModel, Field

from app.schemas.common import StrictModel


class TelegramChat(BaseModel):
    id: int


class TelegramUser(BaseModel):
    id: int
    first_name: str | None = None
    username: str | None = None


class TelegramMessage(BaseModel):
    message_id: int
    chat: TelegramChat
    from_: TelegramUser | None = Field(default=None, alias="from")
    text: str | None = None


class TelegramUpdate(BaseModel):
    update_id: int
    message: TelegramMessage | None = None


class TelegramWebhookAck(StrictModel):
    status: str
    processed_messages: int = Field(ge=0)
    sent_replies: int = Field(ge=0)
    reply_preview: str | None = None

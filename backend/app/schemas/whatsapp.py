"""Pydantic schemas for WhatsApp Cloud API test webhook integration."""

from pydantic import BaseModel, Field

from app.schemas.common import StrictModel


class WhatsAppTextBody(BaseModel):
    body: str = Field(min_length=1, max_length=1000)


class WhatsAppIncomingMessage(BaseModel):
    id: str | None = None
    from_: str = Field(alias="from")
    type: str
    text: WhatsAppTextBody | None = None


class WhatsAppWebhookValue(BaseModel):
    messages: list[WhatsAppIncomingMessage] = Field(default_factory=list)


class WhatsAppWebhookChange(BaseModel):
    field: str = ""
    value: WhatsAppWebhookValue = Field(default_factory=WhatsAppWebhookValue)


class WhatsAppWebhookEntry(BaseModel):
    id: str = ""
    changes: list[WhatsAppWebhookChange] = Field(default_factory=list)


class WhatsAppWebhookPayload(BaseModel):
    object: str = "whatsapp_business_account"
    entry: list[WhatsAppWebhookEntry] = Field(default_factory=list)


class WhatsAppWebhookAck(StrictModel):
    status: str
    processed_messages: int = Field(ge=0)
    sent_replies: int = Field(ge=0)


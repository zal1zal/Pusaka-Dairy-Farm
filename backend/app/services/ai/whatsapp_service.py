"""WhatsApp Cloud API test-number integration service.

Webchat remains the primary channel; this service only handles test-number
webhook verification and routes incoming text messages through RAGService.
"""

import os

import httpx

from app.schemas.chat import ChatRequest
from app.schemas.whatsapp import WhatsAppWebhookAck, WhatsAppWebhookPayload
from app.services.ai.rag_service import RAGService


class WhatsAppService:
    """Handles WhatsApp Cloud API webhook verification and test-number replies."""

    def __init__(
        self,
        rag_service: RAGService | None = None,
        verify_token: str | None = None,
        access_token: str | None = None,
        phone_number_id: str | None = None,
        timeout_seconds: float = 10.0,
    ) -> None:
        self.rag_service = rag_service or RAGService()
        self.verify_token = (
            verify_token or os.getenv("WHATSAPP_VERIFY_TOKEN") or ""
        ).strip()
        self.access_token = (
            access_token or os.getenv("WHATSAPP_ACCESS_TOKEN") or ""
        ).strip()
        self.phone_number_id = (
            phone_number_id or os.getenv("WHATSAPP_PHONE_NUMBER_ID") or ""
        ).strip()
        self.timeout_seconds = timeout_seconds

    @property
    def is_send_configured(self) -> bool:
        return bool(self.access_token and self.phone_number_id)

    def verify_webhook(self, mode: str, token: str, challenge: str) -> str | None:
        """Return challenge when hub.mode and hub.verify_token match."""
        if not self.verify_token:
            return None
        if mode == "subscribe" and token == self.verify_token:
            return challenge
        return None

    def send_text_message(self, to_phone: str, body: str) -> bool:
        """Send a reply via Meta Graph API when test credentials are configured."""
        if not self.is_send_configured:
            return False

        url = (
            f"https://graph.facebook.com/v21.0/{self.phone_number_id}/messages"
        )
        headers = {"Authorization": f"Bearer {self.access_token}"}
        payload = {
            "messaging_product": "whatsapp",
            "to": to_phone,
            "type": "text",
            "text": {"body": body[:4096]},
        }
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(url, headers=headers, json=payload)
                return response.is_success
        except httpx.HTTPError:
            return False

    def handle_webhook(self, payload: WhatsAppWebhookPayload) -> WhatsAppWebhookAck:
        """Extract incoming text messages, answer via RAG, and reply if configured."""
        processed = 0
        sent = 0

        for entry in payload.entry:
            for change in entry.changes:
                for message in change.value.messages:
                    if message.type != "text" or message.text is None:
                        continue
                    processed += 1
                    chat_response = self.rag_service.answer(
                        ChatRequest(
                            message=message.text.body,
                            session_id=f"wa-{message.from_}",
                        )
                    )
                    if self.send_text_message(
                        to_phone=message.from_,
                        body=chat_response.data.reply,
                    ):
                        sent += 1

        return WhatsAppWebhookAck(
            status="ok",
            processed_messages=processed,
            sent_replies=sent,
        )


"""WhatsApp Cloud API test-number webhook endpoints."""

from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.schemas.whatsapp import WhatsAppWebhookAck, WhatsAppWebhookPayload
from app.services.ai.whatsapp_service import WhatsAppService

router = APIRouter(prefix="/api/v1/whatsapp", tags=["WhatsApp Test Integration"])


@lru_cache(maxsize=1)
def get_whatsapp_service() -> WhatsAppService:
    """Provide a singleton WhatsAppService instance."""
    return WhatsAppService()


@router.get(
    "/webhook",
    summary="Verify WhatsApp Cloud API webhook",
)
def verify_whatsapp_webhook(
    hub_mode: str = Query(default="", alias="hub.mode"),
    hub_verify_token: str = Query(default="", alias="hub.verify_token"),
    hub_challenge: str = Query(default="", alias="hub.challenge"),
    service: WhatsAppService = Depends(get_whatsapp_service),
) -> Response:
    """Respond with hub.challenge when the Meta verification token matches."""
    challenge = service.verify_webhook(
        mode=hub_mode,
        token=hub_verify_token,
        challenge=hub_challenge,
    )
    if challenge is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid WhatsApp webhook verification token.",
        )
    return Response(content=challenge, media_type="text/plain")


@router.post(
    "/webhook",
    response_model=WhatsAppWebhookAck,
    summary="Handle incoming WhatsApp test-number messages",
)
def receive_whatsapp_webhook(
    payload: WhatsAppWebhookPayload,
    service: WhatsAppService = Depends(get_whatsapp_service),
) -> WhatsAppWebhookAck:
    """Route incoming WhatsApp test messages through the RAG chatbot pipeline."""
    return service.handle_webhook(payload)


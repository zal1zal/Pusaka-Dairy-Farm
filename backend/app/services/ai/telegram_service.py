"""Telegram Bot integration service for Pusaka Dairy Farm AI Chatbot.

Routes incoming Telegram text messages through the shared RAGService
(Guardrails -> Intent Classifier -> FAISS Vector Store -> Gemini 2.5 Flash)
with rich Telegram HTML formatting, bullet points, quick commands, and an
inline "Order di Shopee Resmi" button.
"""

from __future__ import annotations

import html
import os
import re

import httpx

from app.prompts.consultant_prompt import (
    PRODUCT_5PCS_URL,
    PRODUCT_50PCS_URL,
    PRODUCT_200ML_URL,
    SHOPEE_STORE_URL,
)
from app.schemas.chat import ChatRequest, ChatRole, ChatTurn
from app.schemas.intent import IntentLabel
from app.schemas.telegram import TelegramUpdate, TelegramWebhookAck
from app.services.ai.rag_service import RAGService

_START_WELCOME = (
    "🥛 **Selamat datang di Pusaka Dairy Farm!**\n\n"
    "Saya Asisten Virtual yang siap membantu Kakak seputar susu kambing pasteurisasi beku:\n"
    "• **Manfaat Nutrisi** — info gizi & ramah pencernaan\n"
    "• **Cara Mencairkan & Simpan** — panduan agar nutrisi tetap terjaga\n"
    "• **Pilihan Paket & Harga** — rekomendasi sesuai kebutuhan\n"
    "• **Cara Order Resmi** — langsung via Shopee\n\n"
    "📌 **Menu Cepat:**\n"
    "• /paket — Lihat rekomendasi paket\n"
    "• /cara_cair — Panduan mencairkan susu beku\n"
    "• /order — Link & cara order di Shopee\n\n"
    "Silakan ketik pertanyaan Kakak langsung di sini ya! 😊"
)

_ORDER_GUIDE = (
    "🛒 **Cara Order Resmi Pusaka Dairy Farm (Shopee)**\n\n"
    "1. Buka toko resmi kami di **Shopee**:\n"
    f"   {SHOPEE_STORE_URL}\n"
    "2. Pilih varian/paket susu kambing pasteurisasi beku yang diinginkan.\n"
    "3. Pilih pengiriman **Instant / Same Day** agar kondisi susu tetap beku optimal saat tiba.\n"
    "4. Selesaikan pembayaran langsung di aplikasi Shopee.\n\n"
    "Klik tombol di bawah untuk langsung menuju toko Shopee kami 👇"
)

_COMMAND_TO_QUERY: dict[str, str] = {
    "/paket": "Paket dan varian susu kambing apa saja yang tersedia beserta rekomendasinya?",
    "/cara_cair": "Bagaimana cara mencairkan dan menyimpan susu kambing beku yang benar?",
}


def format_for_telegram_html(text: str) -> str:
    """Convert lightweight Markdown (**bold**, *italic*, bullets) to safe Telegram HTML."""
    escaped = html.escape(text)
    # Convert **bold** -> <b>bold</b>
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)
    # Convert *italic* -> <i>italic</i> (avoid breaking standalone asterisks)
    escaped = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<i>\1</i>", escaped)
    # Normalize leading "- " markdown list items to clean bullet "• "
    escaped = re.sub(r"(?m)^\s*-\s+", "• ", escaped)
    return escaped[:4096]


def _shopee_inline_keyboard() -> dict:
    return {
        "inline_keyboard": [
            [{"text": "🥛 Satuan 200 ml (Tanpa Gula)", "url": PRODUCT_200ML_URL}],
            [{"text": "📦 Paket Coba Nikmat (5 pcs)", "url": PRODUCT_5PCS_URL}],
            [{"text": "🔥 Paket Promo Dahsyat (50 pcs)", "url": PRODUCT_50PCS_URL}],
            [{"text": "🛒 Kunjungi Toko Shopee Resmi", "url": SHOPEE_STORE_URL}],
        ]
    }


class TelegramService:
    """Handles Telegram Bot updates and sends rich formatted replies via Bot API."""

    def __init__(
        self,
        rag_service: RAGService | None = None,
        bot_token: str | None = None,
        webhook_secret: str | None = None,
        timeout_seconds: float = 10.0,
    ) -> None:
        self.rag_service = rag_service or RAGService()
        self.bot_token = (bot_token or os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
        self.webhook_secret = (
            webhook_secret or os.getenv("TELEGRAM_WEBHOOK_SECRET") or ""
        ).strip()
        self.timeout_seconds = timeout_seconds
        self._chat_histories: dict[int, list[ChatTurn]] = {}

    @property
    def is_configured(self) -> bool:
        return bool(self.bot_token)

    def verify_secret(self, header_secret: str | None) -> bool:
        """Verify optional X-Telegram-Bot-Api-Secret-Token header."""
        if not self.webhook_secret:
            return True
        return (header_secret or "").strip() == self.webhook_secret

    def send_text_message(
        self,
        chat_id: int,
        text: str,
        include_shopee_button: bool = False,
    ) -> bool:
        """Send an HTML-formatted reply via Telegram Bot API."""
        if not self.is_configured:
            return False

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload: dict = {
            "chat_id": chat_id,
            "text": format_for_telegram_html(text),
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        if include_shopee_button:
            payload["reply_markup"] = _shopee_inline_keyboard()

        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(url, json=payload)
                return response.is_success
        except httpx.HTTPError:
                if response.is_success:
                    return True
                # Fallback to plain text if Telegram rejects HTML entities/tags
                fallback_payload: dict = {
                    "chat_id": chat_id,
                    "text": text[:4096],
                    "disable_web_page_preview": True,
                }
                if include_shopee_button:
                    fallback_payload["reply_markup"] = _shopee_inline_keyboard()
                retry = client.post(url, json=fallback_payload)
                if not retry.is_success:
                    print(f"[TELEGRAM ERROR] {retry.status_code}: {retry.text}", flush=True)
                return retry.is_success
        except httpx.HTTPError as exc:
            print(f"[TELEGRAM HTTP ERROR] {exc}", flush=True)
            return False

    def handle_update(self, update: TelegramUpdate) -> TelegramWebhookAck:
        """Process one incoming Telegram update through RAGService."""
        message = update.message
        if message is None or not (message.text or "").strip():
            return TelegramWebhookAck(
                status="ignored",
                processed_messages=0,
                sent_replies=0,
                reply_preview=None,
            )

        incoming_text = message.text.strip()
        lowered = incoming_text.lower()
        cmd = lowered.split()[0]

        show_shopee_button = False
        chat_id = message.chat.id
        if cmd == "/start":
            self._chat_histories.pop(chat_id, None)
            reply_text = _START_WELCOME
            show_shopee_button = True
        elif cmd == "/order":
            reply_text = _ORDER_GUIDE
            show_shopee_button = True
        else:
            query_text = _COMMAND_TO_QUERY.get(cmd, incoming_text)
            history = list(self._chat_histories.get(chat_id, []))
            chat_response = self.rag_service.answer(
                ChatRequest(
                    message=query_text[:500],
                    session_id=f"tg-{chat_id}",
                    conversation_history=history,
                )
            )
            reply_text = chat_response.data.reply
            updated_history = [
                *history,
                ChatTurn(role=ChatRole.USER, content=query_text[:1000]),
                ChatTurn(role=ChatRole.ASSISTANT, content=reply_text[:1000]),
            ][-6:]
            self._chat_histories[chat_id] = updated_history
            show_shopee_button = (
                chat_response.data.intent
                in {
                    IntentLabel.PURCHASE_AND_ORDER_INFO,
                    IntentLabel.PRODUCT_PACKAGE_RECOMMENDATION,
                }
                or "shopee" in reply_text.lower()
            )

        sent = (
            1
            if self.send_text_message(
                message.chat.id,
                reply_text,
                include_shopee_button=show_shopee_button,
            )
            else 0
        )
        return TelegramWebhookAck(
            status="ok",
            processed_messages=1,
            sent_replies=sent,
            reply_preview=reply_text[:280],
        )

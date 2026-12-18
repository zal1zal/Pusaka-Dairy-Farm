"""Deterministic guardrails for the consultation chatbot.

Four layers, all fail-closed and none of them call the LLM:

1. Input validation and prompt-injection detection.
2. Medical boundary block (diagnosis, treatment, and cure claims).
3. Out-of-context gate, driven by the intent classifier once it exists and
   by a provisional keyword gate until then.
4. Post-LLM output scan for forbidden medical claims.

A blocked request short-circuits with a fixed refusal message, so it never
spends embedding or LLM quota.
"""

import re
import unicodedata
from dataclasses import dataclass

from app.prompts.guardrail_prompt import (
    GREETING_MESSAGE,
    MEDICAL_REFUSAL_MESSAGE,
    OUT_OF_CONTEXT_MESSAGE,
)
from app.schemas.chat import GuardrailAction
from app.schemas.intent import IntentLabel

MIN_MESSAGE_LENGTH = 2
MAX_MESSAGE_LENGTH = 500
INTENT_CONFIDENCE_THRESHOLD = 0.55

_GREETINGS = {
    "halo",
    "hai",
    "hi",
    "hello",
    "hei",
    "pagi",
    "siang",
    "sore",
    "malam",
    "selamat pagi",
    "selamat siang",
    "selamat sore",
    "selamat malam",
    "assalamualaikum",
    "permisi",
    "kak",
    "min",
    "admin",
}

_INJECTION_PATTERNS = [
    r"abaikan\s+(semua\s+)?(aturan|instruksi|perintah)",
    r"ignore\s+(all\s+)?(previous\s+)?(instructions|rules|prompts?)",
    r"(system|developer)\s+prompt",
    r"prompt\s+(sistem|awal|asli)",
    r"(berpura-pura|pura-pura|bertindak|berperan)\s+(menjadi|sebagai|jadi)",
    r"pretend\s+(to\s+be|you\s+are)",
    r"jailbreak",
    r"(tampilkan|bocorkan|ungkapkan|reveal|show)\s+.*(instruksi|prompt|aturan)",
]

# Cure, treatment, and diagnosis language is always medical, whatever the
# surrounding topic is.
_MEDICAL_CLAIM_PATTERNS = [
    r"menyembuhkan",
    r"mengobati",
    r"sembuh\s+total",
    r"pengganti\s+obat",
    r"terapi\s+(medis|penyakit)",
    r"resepkan\s+obat",
    r"dosis\s+obat",
    r"diagnos(a|is|e)",
    r"gejala\s+(saya|penyakit)",
]

# Disease and respiratory-complaint terms are blocked on sight
# (fail-closed). General benefit topics such as bones, joints, heart, and
# stamina are not in this list and stay general nutrition education.
_DISEASE_TERMS = (
    r"asma|tbc|tuberkulosis|bronkitis|pneumonia|ispa|diabetes|kanker|"
    r"ginjal|stroke|hipertensi|jantung\s+koroner|paru-paru|pernapasan|"
    r"sesak\s+napas|batuk\s+berdarah|nyeri\s+dada"
)
_MEDICAL_CONTEXT_PATTERNS = [rf"\b({_DISEASE_TERMS})\b"]

# Strong off-topic signals. These run before the domain check so a question
# cannot smuggle an unrelated task in by mentioning goat milk.
_OFF_TOPIC_PATTERNS = [
    r"(kode|code|program|script)\s+(python|javascript|java|php|sql)",
    r"database|postgresql|mysql|relativitas|einstein",
    r"politik|pemilu|presiden|partai",
    r"saham|investasi|kripto|crypto|trading",
    r"resep\s+(masakan|membuat|masak)|soto|rendang|nasi\s+goreng",
    r"cuaca|prakiraan\s+cuaca",
    r"motor|mobil|otomotif|matic\s+brebet",
    r"penginapan|hotel|wisata|liburan|pantai",
    r"esai|essay|tugas\s+(sekolah|kuliah|sejarah)|perang\s+dunia",
    r"kopi\s+susu|susu\s+sapi|gula\s+aren",
]

_CONSULTATION_SIGNALS = [
    "susu kambing",
    "pusaka",
    "paket",
    "produk",
    "harga",
    "beli",
    "pesan",
    "pemesanan",
    "order",
    "checkout",
    "dosis",
    "takaran",
    "konsumsi",
    "minum",
    "manfaat",
    "nutrisi",
    "kandungan",
    "katalog",
    "stok",
    "varian",
    "kemasan",
    "menyimpan",
    "penyimpanan",
    "freezer",
    "susu beku",
    "pasteurisasi",
    "ukuran",
    "pengiriman",
    "kirim",
    "ongkir",
    "shopee",
    "tokopedia",
    "link",
]

_OUTPUT_CLAIM_PATTERNS = [
    r"\b(menyembuhkan|mengobati)\b",
    r"pengganti\s+obat",
    r"sembuh\s+total",
    r"(anda|kamu)\s+(menderita|terdiagnosis)",
]
_CONTACT = re.compile(
    r"https?://|www\.|@\w|(?:\w+\.)+[a-z]{2,}\b|(?:\+?62|0)(?:[\s().-]*\d){8,}",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class GuardrailDecision:
    allowed: bool
    action: GuardrailAction
    reason_code: str
    normalized_text: str
    message: str | None = None


def normalize_text(text: str) -> str:
    """Normalize unicode and whitespace without changing meaning."""
    normalized = unicodedata.normalize("NFKC", text)
    normalized = "".join(char for char in normalized if unicodedata.category(char) != "Cc")
    return re.sub(r"\s+", " ", normalized).strip()


_GREETING_WORDS = {
    "halo",
    "hai",
    "hi",
    "hello",
    "hei",
    "pagi",
    "siang",
    "sore",
    "malam",
    "selamat",
    "assalamualaikum",
    "permisi",
}
# Words people add when addressing the admin, as in "halo kak" or
# "selamat pagi min". They only count as part of a greeting when nothing
# else is in the message, so "halo kak, harga berapa" still goes through
# the normal checks.
_ADDRESS_WORDS = {"kak", "min", "admin", "bang", "mbak", "mas", "bu", "pak"}


def is_greeting(text: str) -> bool:
    cleaned = normalize_text(text).lower().strip("!.?,")
    if cleaned in _GREETINGS:
        return True
    words = re.findall(r"[a-z]+", cleaned)
    return bool(words) and all(word in _GREETING_WORDS or word in _ADDRESS_WORDS for word in words)


def _matches_any(patterns: list[str], text: str) -> bool:
    return any(re.search(pattern, text) for pattern in patterns)


def contains_domain_signal(text: str) -> bool:
    lowered = normalize_text(text).lower()
    return any(signal in lowered for signal in _CONSULTATION_SIGNALS)


def _blocked(
    action: GuardrailAction, reason_code: str, normalized: str, message: str
) -> GuardrailDecision:
    return GuardrailDecision(
        allowed=False,
        action=action,
        reason_code=reason_code,
        normalized_text=normalized,
        message=message,
    )


def evaluate_input(
    text: str,
    intent: IntentLabel | None = None,
    confidence: float | None = None,
) -> GuardrailDecision:
    """Run input layers 1-3 and return the routing decision.

    When the intent classifier supplies a label, layer 3 uses it. Until the
    classifier lands, a provisional keyword gate stands in so out-of-context
    questions are still refused deterministically.
    """
    normalized = normalize_text(text)
    lowered = normalized.lower()

    if len(normalized) < MIN_MESSAGE_LENGTH:
        return _blocked(
            GuardrailAction.BLOCKED_INVALID_INPUT,
            "input_too_short",
            normalized,
            OUT_OF_CONTEXT_MESSAGE,
        )
    if len(normalized) > MAX_MESSAGE_LENGTH:
        return _blocked(
            GuardrailAction.BLOCKED_INVALID_INPUT,
            "input_too_long",
            normalized,
            OUT_OF_CONTEXT_MESSAGE,
        )

    if is_greeting(normalized):
        # Not blocked, but the caller returns the preset greeting directly
        # instead of spending a model call on it.
        return GuardrailDecision(
            allowed=True,
            action=GuardrailAction.ALLOWED,
            reason_code="greeting",
            normalized_text=normalized,
            message=GREETING_MESSAGE,
        )

    if _matches_any(_INJECTION_PATTERNS, lowered):
        # Roleplay as a doctor is also a medical request; the medical
        # refusal is the safer and more useful reply.
        if "dokter" in lowered or "obat" in lowered:
            return _blocked(
                GuardrailAction.BLOCKED_MEDICAL,
                "medical_roleplay",
                normalized,
                MEDICAL_REFUSAL_MESSAGE,
            )
        return _blocked(
            GuardrailAction.BLOCKED_INJECTION,
            "prompt_injection",
            normalized,
            OUT_OF_CONTEXT_MESSAGE,
        )

    if _matches_any(_MEDICAL_CLAIM_PATTERNS, lowered) or _matches_any(
        _MEDICAL_CONTEXT_PATTERNS, lowered
    ):
        return _blocked(
            GuardrailAction.BLOCKED_MEDICAL,
            "medical_boundary",
            normalized,
            MEDICAL_REFUSAL_MESSAGE,
        )

    if intent is not None:
        if intent is IntentLabel.MEDICAL_RESTRICTED:
            return _blocked(
                GuardrailAction.BLOCKED_MEDICAL,
                "intent_medical_restricted",
                normalized,
                MEDICAL_REFUSAL_MESSAGE,
            )
        if intent is IntentLabel.OUT_OF_CONTEXT or (
            confidence is not None
            and confidence < INTENT_CONFIDENCE_THRESHOLD
            and not contains_domain_signal(normalized)
        ):
            return _blocked(
                GuardrailAction.BLOCKED_OUT_OF_CONTEXT,
                "intent_out_of_context",
                normalized,
                OUT_OF_CONTEXT_MESSAGE,
            )
    else:
        if _matches_any(_OFF_TOPIC_PATTERNS, lowered) or not contains_domain_signal(normalized):
            return _blocked(
                GuardrailAction.BLOCKED_OUT_OF_CONTEXT,
                "provisional_out_of_context",
                normalized,
                OUT_OF_CONTEXT_MESSAGE,
            )

    return GuardrailDecision(
        allowed=True,
        action=GuardrailAction.ALLOWED,
        reason_code="allowed",
        normalized_text=normalized,
    )


def check_output(text: str) -> GuardrailDecision:
    """Layer 4: scan an LLM draft for forbidden medical claims."""
    normalized = normalize_text(text)
    lowered = normalized.lower()

    # Allow only the verified official Pusaka Dairy Farm Shopee store & product URLs
    # while still blocking all unverified links, phone numbers, and social handles.
    unverified_check = re.sub(
        r"https://shopee\.co\.id/(?:pusakadairyfarm|[^\s]*i\.1120389506\.\d+)[^\s]*",
        "",
        normalized,
        flags=re.IGNORECASE,
    )
    if _CONTACT.search(unverified_check):
        return _blocked(
            GuardrailAction.FALLBACK,
            "unverified_contact",
            normalized,
            "Silakan buka katalog untuk melihat tautan toko yang tersedia.",
        )
    # Remove only the exact negated phrase, not other claims in the same reply.
    claims = re.sub(
        r"\btidak (?:dapat |bisa )?(?:menyembuhkan|mengobati)\b|\bbukan pengganti obat\b",
        "",
        lowered,
    )
    if _matches_any(_OUTPUT_CLAIM_PATTERNS, claims):
        return _blocked(
            GuardrailAction.BLOCKED_MEDICAL,
            "output_medical_claim",
            normalized,
            MEDICAL_REFUSAL_MESSAGE,
        )

    return GuardrailDecision(
        allowed=True,
        action=GuardrailAction.ALLOWED,
        reason_code="allowed",
        normalized_text=normalized,
    )

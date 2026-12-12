"""RAG consultation orchestration service."""

import difflib
import re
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
from app.services.ai.guardrails import (
    _OFF_TOPIC_PATTERNS,
    _matches_any,
    check_output,
    evaluate_input,
)
from app.services.ai.llm_client import LLMClient, LLMClientError
from app.services.ai.vector_store import SearchResult, VectorStore
from scripts.ingest_knowledge_base import load_knowledge_base_documents

IntentPredictor = Callable[[str], tuple[IntentLabel | None, float | None]]

_DOMAIN_INTENT_KEYWORDS: list[tuple[IntentLabel, tuple[str, ...]]] = [
    (
        IntentLabel.PURCHASE_AND_ORDER_INFO,
        (
            "beli",
            "pesan",
            "order",
            "checkout",
            "shopee",
            "tokopedia",
            "bayar",
            "kirim",
            "link",
            "toko",
        ),
    ),
    (
        IntentLabel.DOSAGE_AND_SERVING_GUIDE,
        (
            "takaran",
            "dosis",
            "minum",
            "saji",
            "cair",
            "mencairkan",
            "simpan",
            "menyimpan",
            "freezer",
            "chiller",
        ),
    ),
    (
        IntentLabel.PRODUCT_PACKAGE_RECOMMENDATION,
        ("paket", "varian", "ukuran", "harga", "botol", "250", "500", "200", "pcs", "pet", "hewan"),
    ),
    (
        IntentLabel.NUTRITION_EDUCATION,
        (
            "nutrisi",
            "gizi",
            "manfaat",
            "kandungan",
            "kalsium",
            "fosfor",
            "magnesium",
            "kalium",
            "selenium",
            "zinc",
            "protein",
            "vitamin",
            "prebiotik",
            "oligosakarida",
            "kasein",
            "laktosa",
            "mct",
            "globula",
            "pencernaan",
            "lambung",
            "tulang",
            "sendi",
            "stamina",
            "imun",
            "prengus",
        ),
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


_SLANG_TYPO_MAP: dict[str, str] = {
    "gmn": "gimana",
    "gmna": "gimana",
    "gimna": "gimana",
    "bgmn": "bagaimana",
    "cr": "cara",
    "cra": "cara",
    "brp": "berapa",
    "brpa": "berapa",
    "hrg": "harga",
    "hrga": "harga",
    "hrgny": "harga",
    "hrgnya": "harga",
    "hargany": "harga",
    "dmn": "dimana",
    "dmna": "dimana",
    "bwt": "buat",
    "yg": "yang",
    "utk": "untuk",
    "ga": "tidak",
    "gak": "tidak",
    "gk": "tidak",
    "ngga": "tidak",
    "nggak": "tidak",
    "tp": "tapi",
    "sm": "sama",
    "dlm": "dalam",
    "bgt": "banget",
    "bkn": "bukan",
    "jd": "jadi",
    "klo": "kalau",
    "klu": "kalau",
    "jg": "juga",
    "blh": "boleh",
    "bs": "bisa",
    "bsa": "bisa",
    "skrg": "sekarang",
    "sdh": "sudah",
    "udh": "sudah",
    "blm": "belum",
    "ordr": "order",
    "orderny": "order",
    "ordernya": "order",
    "irder": "order",
    "irderny": "order",
    "irdernya": "order",
    "bli": "beli",
    "bliny": "beli",
    "blinya": "beli",
    "beliny": "beli",
    "belinya": "beli",
    "psn": "pesan",
    "psen": "pesan",
    "pesen": "pesan",
    "pesanny": "pesan",
    "pesannya": "pesan",
    "chkout": "checkout",
    "cekout": "checkout",
    "co": "checkout",
    "shope": "shopee",
    "shopi": "shopee",
    "shpee": "shopee",
    "sopi": "shopee",
    "lnk": "link",
    "ling": "link",
    "linkny": "link",
    "linknya": "link",
    "nyairin": "mencairkan",
    "nyairinny": "mencairkan",
    "nyairinnya": "mencairkan",
    "cairin": "mencairkan",
    "ncairin": "mencairkan",
    "nyimpen": "menyimpan",
    "simpen": "simpan",
    "mnfaat": "manfaat",
    "mnfaatny": "manfaat",
    "mnfaatnya": "manfaat",
    "manfat": "manfaat",
    "pkt": "paket",
    "pket": "paket",
    "paketny": "paket",
    "paketnya": "paket",
    "btl": "botol",
    "ssu": "susu",
    "kmbing": "kambing",
    "kmbng": "kambing",
    "prngus": "prengus",
    "lmbng": "lambung",
    "krm": "kirim",
    "ongkr": "ongkir",
}

_FUZZY_DOMAIN_VOCAB = (
    "order",
    "shopee",
    "paket",
    "harga",
    "pesan",
    "checkout",
    "kambing",
    "prengus",
    "mencairkan",
    "manfaat",
    "nutrisi",
    "freezer",
    "chiller",
    "katalog",
)


def normalize_indonesian_chat(text: str) -> str:
    """Normalize Indonesian chat abbreviations and 1-char domain typos cleanly."""
    tokens = re.findall(r"[A-Za-z0-9]+|[^A-Za-z0-9]+", text)
    normalized_parts: list[str] = []
    for token in tokens:
        if not token.isalnum():
            normalized_parts.append(token)
            continue
        low = token.lower()
        if low in _SLANG_TYPO_MAP:
            normalized_parts.append(_SLANG_TYPO_MAP[low])
            continue
        # Strip colloquial possessive suffixes "-ny" / "-nya" on known stems
        if len(low) >= 5 and (low.endswith("nya") or low.endswith("ny")):
            stem = low[:-3] if low.endswith("nya") else low[:-2]
            if stem in _SLANG_TYPO_MAP:
                normalized_parts.append(_SLANG_TYPO_MAP[stem])
                continue
            if stem in _FUZZY_DOMAIN_VOCAB:
                normalized_parts.append(stem)
                continue
        # Fuzzy match 1-character typos for domain terms (len >= 5 to avoid false positives)
        if len(low) >= 5 and low not in _FUZZY_DOMAIN_VOCAB:
            matches = difflib.get_close_matches(low, _FUZZY_DOMAIN_VOCAB, n=1, cutoff=0.8)
            if matches:
                normalized_parts.append(matches[0])
                continue
        normalized_parts.append(token)
    return "".join(normalized_parts)


_EXPLICIT_ORDER_SIGNALS = (
    "link order",
    "link beli",
    "link shopee",
    "link toko",
    "cara order",
    "cara beli",
    "cara pesan",
    "ordernya",
    "belinya",
    "pesannya",
    "mau order",
    "mau beli",
    "mau pesan",
    "checkout",
    "shopee",
    "order",
)


def _has_whole_word(text: str, phrase: str) -> bool:
    return bool(re.search(rf"\b{re.escape(phrase)}\b", text))


def _is_contextual_followup(
    query: str, history: list[dict[str, str]]
) -> bool:
    """Return True if a short follow-up references terms from the previous turn."""
    if not history:
        return False
    lowered = query.lower()
    if _matches_any(_OFF_TOPIC_PATTERNS, lowered):
        return False
    last_assistant = next(
        (
            turn.get("content", "").lower()
            for turn in reversed(history)
            if turn.get("role") == "assistant"
        ),
        "",
    )
    if not last_assistant:
        return False
    stopwords = {
        "yang", "untuk", "dari", "pada", "dengan", "atau", "juga", "bisa",
        "akan", "tidak", "dalam", "adalah", "sebagai", "lebih", "sangat",
        "kalau", "gimana", "bagaimana", "apakah", "berapa", "kenapa",
        "mana", "saja", "buat", "sama", "kakak", "halo", "terima", "kasih",
    }
    query_terms = {
        tok for tok in re.findall(r"[a-z0-9]{4,}", lowered) if tok not in stopwords
    }
    assistant_terms = {
        tok
        for tok in re.findall(r"[a-z0-9]{4,}", last_assistant)
        if tok not in stopwords
    }
    return bool(query_terms & assistant_terms)


def _default_intent_predictor(
    text: str,
) -> tuple[IntentLabel | None, float | None]:
    """Use trained intent classifier when available, else return (None, None)."""
    try:
        from app.services.ai.intent_classifier import predict_intent

        cleaned = normalize_indonesian_chat(text)
        prediction = predict_intent(cleaned)
        lowered = cleaned.lower()
        # Never rescue messages that match explicit off-topic patterns (e.g. stocks,
        # recipes, essays, travel) or medical restrictions.
        if (
            prediction.intent is not IntentLabel.MEDICAL_RESTRICTED
            and not _matches_any(_OFF_TOPIC_PATTERNS, lowered)
            and (
                prediction.intent is IntentLabel.OUT_OF_CONTEXT
                or prediction.confidence < 0.55
            )
        ):
            if any(_has_whole_word(lowered, sig) for sig in _EXPLICIT_ORDER_SIGNALS):
                return IntentLabel.PURCHASE_AND_ORDER_INFO, max(
                    prediction.confidence, 0.78
                )
            for domain_intent, keywords in _DOMAIN_INTENT_KEYWORDS:
                if any(_has_whole_word(lowered, kw) for kw in keywords):
                    return domain_intent, max(prediction.confidence, 0.72)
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

        normalized_query = normalize_indonesian_chat(request.message)
        history_dicts = [
            {"role": turn.role.value, "content": turn.content}
            for turn in request.conversation_history
        ]

        intent: IntentLabel | None = None
        confidence: float | None = None
        if self.intent_predictor is not None:
            intent, confidence = self.intent_predictor(normalized_query)

        # Allow genuine follow-up questions referencing terms from the prior
        # assistant turn (e.g., "gunanya fosfor apa?").
        if (
            intent is IntentLabel.OUT_OF_CONTEXT
            and _is_contextual_followup(normalized_query, history_dicts)
        ):
            intent, confidence = _infer_provisional_intent(normalized_query)

        guardrail_decision = evaluate_input(
            normalized_query,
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
        search_query = guardrail_decision.normalized_text
        if history_dicts and len(search_query.split()) <= 6 and "susu" not in search_query.lower():
            search_query = f"{search_query} susu kambing"
        search_results = self.vector_store.search(
            search_query,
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


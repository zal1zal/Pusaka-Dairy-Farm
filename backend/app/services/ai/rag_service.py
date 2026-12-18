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
    check_output,
    evaluate_input,
)
from app.services.ai.llm_client import LLMClient, LLMClientError
from app.services.ai.vector_store import SearchResult, VectorStore
from app.services.ai.website_knowledge import website_documents

IntentPredictor = Callable[[str], tuple[IntentLabel | None, float | None]]

_DOMAIN_INTENT_KEYWORDS: list[tuple[IntentLabel, tuple[str, ...]]] = [
    (
        IntentLabel.PURCHASE_AND_ORDER_INFO,
        (
            "beli",
            "pesan",
            "pemesanan",
            "order",
            "checkout",
            "shopee",
            "tokopedia",
            "bayar",
            "kirim",
            "ongkir",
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
        (
            "produk",
            "rasa",
            "katalog",
            "stok",
            "kemasan",
            "paket",
            "varian",
            "ukuran",
            "harga",
            "botol",
            "250",
            "500",
            "200",
            "pcs",
            "hewan",
        ),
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
    return snippet


_SLANG_TYPO_MAP: dict[str, str] = {
    "ongkirnya": "ongkir",
    "pemesanan": "pesan",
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
    "caar": "cara",
    "car": "cara",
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
        squeezed = re.sub(r"(.)\1+", r"\1", low)
        if low in _SLANG_TYPO_MAP:
            normalized_parts.append(_SLANG_TYPO_MAP[low])
            continue
        if squeezed in _SLANG_TYPO_MAP:
            normalized_parts.append(_SLANG_TYPO_MAP[squeezed])
            continue
        # Strip colloquial possessive suffixes "-ny" / "-nya" on known stems
        for candidate in (low, squeezed):
            if len(candidate) >= 5 and (candidate.endswith("nya") or candidate.endswith("ny")):
                stem = candidate[:-3] if candidate.endswith("nya") else candidate[:-2]
                if stem in _SLANG_TYPO_MAP:
                    normalized_parts.append(_SLANG_TYPO_MAP[stem])
                    break
                if stem in _FUZZY_DOMAIN_VOCAB:
                    normalized_parts.append(stem)
                    break
        else:
            # Fuzzy match 1-character typos for domain terms (len >= 5 to avoid false positives)
            if len(low) >= 5 and low not in _FUZZY_DOMAIN_VOCAB:
                matches = difflib.get_close_matches(low, _FUZZY_DOMAIN_VOCAB, n=1, cutoff=0.8)
                if matches:
                    normalized_parts.append(matches[0])
                    continue
            normalized_parts.append(token)
        continue
    return "".join(normalized_parts)


class RAGService:
    """Coordinates guardrails, intent routing, vector retrieval, and LLM generation."""

    def __init__(
        self,
        vector_store: VectorStore | None = None,
        llm_client: LLMClient | None = None,
        intent_predictor: IntentPredictor | None = None,
        fallback_on_llm_error: bool = True,
        top_k: int = 3,
        documents: Callable[[IntentLabel], list[dict[str, str]]] | None = None,
    ) -> None:
        self.vector_store = vector_store or VectorStore()
        self.llm_client = llm_client or LLMClient()
        self.intent_predictor = intent_predictor
        self.documents = documents or (lambda intent: website_documents(intent, None))
        self.fallback_on_llm_error = fallback_on_llm_error
        self.top_k = top_k

    def answer(
        self,
        request: ChatRequest,
        request_id: str | None = None,
    ) -> ChatResponse:
        """Process a customer consultation message and return a structured ChatResponse."""
        started = time.perf_counter()
        req_id = request_id or f"chat-{uuid4().hex[:12]}"

        normalized_query = normalize_indonesian_chat(request.message)

        intent: IntentLabel | None = None
        confidence: float | None = None
        if self.intent_predictor is not None:
            intent, confidence = self.intent_predictor(normalized_query)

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
            intent, confidence = _infer_provisional_intent(guardrail_decision.normalized_text)

        self.vector_store.add_documents(self.documents(intent))
        search_query = guardrail_decision.normalized_text
        if "ongkir" in search_query.lower() or "pengiriman" in search_query.lower():
            search_query += " pengiriman ongkir"
        elif intent == IntentLabel.PURCHASE_AND_ORDER_INFO:
            search_query += " cara beli marketplace"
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
        # Browser-supplied assistant messages are not authoritative. Pass only
        # the previous topics, never the raw contents of prior turns.
        history_payload = []
        for turn in request.conversation_history:
            if turn.role.value == "user" and evaluate_input(turn.content).allowed:
                topic, _ = _infer_provisional_intent(turn.content)
                history_payload.append({"role": "user", "content": topic.value})
        system_prompt, user_prompt = build_rag_prompt(
            user_message=guardrail_decision.normalized_text,
            context_chunks=context_chunks,
            intent=intent,
            conversation_history=history_payload,
        )

        # Never delegate prices or purchase destinations to a generative model.
        generation = None
        if search_results and intent is not IntentLabel.PRODUCT_PACKAGE_RECOMMENDATION:
            try:
                generation = self.llm_client.generate(system_prompt, user_prompt)
                if check_output(generation.text).reason_code == "unverified_contact":
                    generation = None
            except LLMClientError:
                if not self.fallback_on_llm_error:
                    raise

        fallback_used = generation is None
        if generation is None:
            model_version = "kb-extractive-fallback"
            draft_reply = _build_extractive_fallback(search_results)
            action = GuardrailAction.FALLBACK
            search_results = search_results[:1]
        else:
            draft_reply = generation.text
            model_version = generation.model_version
            action = GuardrailAction.ALLOWED

        output_decision = check_output(draft_reply)
        if not output_decision.allowed:
            draft_reply = output_decision.message or FALLBACK_MESSAGE
            action = output_decision.action
            search_results = []

        citations = [
            Citation(
                chunk_id=item.chunk_id,
                source_title=item.source_title,
                relevance_score=item.relevance_score,
            )
            for item in search_results
            if check_output(item.source_title).allowed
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

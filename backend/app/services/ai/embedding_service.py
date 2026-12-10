"""Lightweight text embedding service for RAG.

Uses the Gemini Embedding API when GEMINI_API_KEY is configured, and falls back
to a deterministic local hashed n-gram vector (zero heavy ML runtime) so unit
tests, offline development, and 512 MB Render instances always remain functional.
"""

from collections import Counter
import hashlib
import math
import os
import re

import httpx
import numpy as np

DEFAULT_EMBEDDING_MODEL = "text-embedding-004"
LOCAL_EMBEDDING_DIM = 512
_TOKEN_RE = re.compile(r"[a-z0-9]+", re.IGNORECASE)
_STOPWORDS = frozenset(
    {
        "yang",
        "di",
        "ke",
        "dari",
        "dan",
        "atau",
        "untuk",
        "ini",
        "itu",
        "dengan",
        "pada",
        "adalah",
        "bisa",
        "ada",
        "ya",
        "nya",
        "juga",
        "tidak",
    }
)


def _normalize(vector: np.ndarray) -> list[float]:
    norm = float(np.linalg.norm(vector))
    if norm <= 1e-12:
        return [0.0] * len(vector)
    return (vector / norm).astype(np.float32).tolist()


def local_hash_embedding(text: str, dim: int = LOCAL_EMBEDDING_DIM) -> list[float]:
    """Compute a deterministic L2-normalized unigram + bigram hashed vector."""
    raw_tokens = _TOKEN_RE.findall(text.lower())
    tokens = [tok for tok in raw_tokens if tok not in _STOPWORDS and len(tok) > 1]
    if not tokens:
        tokens = raw_tokens
    if not tokens:
        return [0.0] * dim

    features: list[str] = list(tokens)
    features.extend(f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1))

    vec = np.zeros(dim, dtype=np.float32)
    for feat, count in Counter(features).items():
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "little") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign * (1.0 + math.log1p(count))

    return _normalize(vec)


class EmbeddingService:
    """Generates normalized text embeddings via Gemini API or local fallback."""

    def __init__(
        self,
        api_key: str | None = None,
        model_name: str | None = None,
        timeout_seconds: float = 10.0,
    ) -> None:
        self.api_key = (api_key or os.getenv("GEMINI_API_KEY") or "").strip()
        self.model_name = (
            model_name
            or os.getenv("EMBEDDING_MODEL_NAME")
            or DEFAULT_EMBEDDING_MODEL
        ).strip()
        self.timeout_seconds = timeout_seconds

    @property
    def uses_remote_api(self) -> bool:
        return bool(self.api_key)

    def embed_text(self, text: str) -> list[float]:
        """Embed a single text string into a normalized float vector."""
        cleaned = (text or "").strip()
        if not cleaned:
            return [0.0] * LOCAL_EMBEDDING_DIM

        if not self.api_key:
            return local_hash_embedding(cleaned)

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_name}:embedContent"
        )
        payload = {
            "model": f"models/{self.model_name}",
            "content": {"parts": [{"text": cleaned}]},
        }
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(
                    url,
                    params={"key": self.api_key},
                    json=payload,
                )
                response.raise_for_status()
                values = response.json().get("embedding", {}).get("values")
                if isinstance(values, list) and values:
                    return _normalize(np.asarray(values, dtype=np.float32))
        except (httpx.HTTPError, ValueError, KeyError):
            # Fall back to deterministic local embedding when offline or rate-limited.
            return local_hash_embedding(cleaned)

        return local_hash_embedding(cleaned)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of texts sequentially."""
        return [self.embed_text(item) for item in texts]


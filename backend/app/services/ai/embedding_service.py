"""Faizal's local hashed unigram/bigram embeddings, without external requests."""

import hashlib
import math
import re
from collections import Counter

import numpy as np

_STOPWORDS = set(
    "yang di ke dari dan atau untuk ini itu dengan pada adalah bisa ada ya nya juga tidak".split()
)


class EmbeddingService:
    def embed_text(self, text: str) -> list[float]:
        tokens = [
            word
            for word in re.findall(r"[a-z0-9]+", text.lower())
            if len(word) > 1 and word not in _STOPWORDS
        ]
        features = tokens + [f"{a}_{b}" for a, b in zip(tokens, tokens[1:])]
        vector = np.zeros(512, dtype=np.float32)
        for feature, count in Counter(features).items():
            digest = hashlib.blake2b(feature.encode(), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "little") % len(vector)
            sign = 1 if digest[4] & 1 == 0 else -1
            vector[index] += sign * (1 + math.log1p(count))
        return (vector / (float(np.linalg.norm(vector)) or 1)).tolist()

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_text(text) for text in texts]
